#!/usr/bin/env python3
"""Token-Verbrauch aus den lokalen Claude-Code-Transkripten zusammenzählen.

Claude Code legt jede Sitzung als JSONL-Datei unter ~/.claude/projects/<projekt>/ ab.
Jede Antwort des Modells trägt dort ihre Token-Zahlen (usage). Dieses Skript zählt sie
zusammen und rechnet den „Schattenpreis“ aus: was dieselben Tokens über die API gekostet
hätten. Im Abo zahlt man das nicht, aber es ist die vergleichbare Größe für die Frage
„lohnt sich lokale KI / API / ein größeres Abo?“.

Nur Standardbibliothek, Python 3.8+. Liest nur, schreibt nichts.

Beispiele:
  python token_verbrauch.py                 # letzte 30 Tage, je Modell
  python token_verbrauch.py --tage 7 --nach tag
  python token_verbrauch.py --nach monat --alles
  python token_verbrauch.py --nach projekt --tage 30
  python token_verbrauch.py --json > verbrauch.json
"""
from __future__ import annotations

import argparse
import json
import re
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

HIER = Path(__file__).resolve().parent
KATEGORIEN = ("input", "cache_write_5m", "cache_write_1h", "cache_read", "output")


def standard_pfade() -> list[Path]:
    basis = os.environ.get("CLAUDE_CONFIG_DIR")
    kandidaten = [Path(basis)] if basis else []
    kandidaten.append(Path.home() / ".claude")
    return [p / "projects" for p in kandidaten if (p / "projects").is_dir()]


def preise_laden(pfad: Path) -> dict:
    with open(pfad, encoding="utf-8") as f:
        return json.load(f)


def preis_fuer(modell: str, preise: dict) -> dict | None:
    """Preis zum Modellnamen; erlaubt ist nur ein Datumsanhang (-JJJJMMTT).

    Kein allgemeiner Präfixvergleich: claude-opus-5-6 bekäme sonst still den Preis von
    claude-opus-5. Ein unbekanntes Modell gilt als „ohne Preis“ und wird so ausgewiesen.
    """
    return preise["modelle"].get(re.sub(r"-\d{8}$", "", modell))


def tokens_aus_usage(u: dict) -> dict:
    cc = u.get("cache_creation") or {}
    w5 = cc.get("ephemeral_5m_input_tokens")
    w1 = cc.get("ephemeral_1h_input_tokens")
    gesamt_write = u.get("cache_creation_input_tokens") or 0
    if w5 is None and w1 is None:  # ältere Transkripte ohne Aufteilung: als 5-min-Cache zählen
        w5, w1 = gesamt_write, 0
    return {
        "input": u.get("input_tokens") or 0,
        "cache_write_5m": w5 or 0,
        "cache_write_1h": w1 or 0,
        "cache_read": u.get("cache_read_input_tokens") or 0,
        "output": u.get("output_tokens") or 0,
    }


def kosten(t: dict, p: dict | None, fast: bool, fast_faktor: float) -> float | None:
    if p is None:
        return None
    ab = p.get("ab_prompt")
    if ab and sum(t[k] for k in KATEGORIEN if k != "output") > ab["ueber"]:
        p = ab
    satz = {
        "input": p["input"],
        "cache_write_5m": p["input"] * 1.25,
        "cache_write_1h": p["input"] * 2.0,
        "cache_read": p["cache_read"],
        "output": p["output"],
    }
    summe = sum(t[k] * satz[k] for k in KATEGORIEN) / 1_000_000
    return summe * (fast_faktor if fast else 1.0)


def antworten_einlesen(pfade: list[Path], ab: datetime | None):
    """Liefert je Modellantwort genau einen Eintrag.

    Eine Antwort steht oft in mehreren Zeilen (eine je Inhaltsblock) mit derselben
    message.id und denselben Zahlen. Gezählt wird deshalb je (message.id, requestId) einmal,
    und zwar der letzte Stand.
    """
    gesehen: dict[tuple, dict] = {}
    dateien = 0
    for wurzel in pfade:
        for datei in wurzel.rglob("*.jsonl"):
            dateien += 1
            projekt = datei.relative_to(wurzel).parts[0]
            try:
                with open(datei, encoding="utf-8", errors="replace") as f:
                    for zeile in f:
                        if '"usage"' not in zeile:
                            continue
                        try:
                            d = json.loads(zeile)
                        except json.JSONDecodeError:
                            continue
                        m = d.get("message")
                        if not isinstance(m, dict) or not isinstance(m.get("usage"), dict):
                            continue
                        modell = m.get("model") or "unbekannt"
                        if modell.startswith("<"):  # z. B. <synthetic>: keine echte Modellantwort
                            continue
                        zeit = d.get("timestamp")
                        try:
                            ts = datetime.fromisoformat(zeit.replace("Z", "+00:00")) if zeit else None
                        except ValueError:
                            ts = None
                        if ab and (ts is None or ts < ab):
                            continue
                        schluessel = (m.get("id") or d.get("uuid"), d.get("requestId"))
                        gesehen[schluessel] = {
                            "zeit": ts,
                            "modell": modell,
                            "projekt": projekt,
                            "sitzung": d.get("sessionId") or datei.stem,
                            "fast": (m["usage"].get("speed") == "fast"),
                            "tokens": tokens_aus_usage(m["usage"]),
                        }
            except OSError as e:
                print(f"Warnung: {datei} nicht lesbar ({e})", file=sys.stderr)
    return list(gesehen.values()), dateien


def gruppe(eintrag: dict, nach: str) -> str:
    z = eintrag["zeit"]
    if nach == "tag":
        return z.astimezone().strftime("%Y-%m-%d") if z else "ohne Datum"
    if nach == "monat":
        return z.astimezone().strftime("%Y-%m") if z else "ohne Datum"
    if nach == "projekt":
        return eintrag["projekt"]
    return eintrag["modell"]


def projektnamen_kuerzen(namen: list[str]) -> tuple[dict[str, str], str]:
    """Claude Code benennt Projektordner nach dem Pfad (C--Users-name-projekt-unterordner).
    Der gemeinsame Anfang wird einmal genannt und in der Tabelle weggelassen, an einem '-' getrennt."""
    if len(namen) < 2:
        return {n: n for n in namen}, ""
    praefix = os.path.commonprefix(namen)
    if not all(n == praefix or n[len(praefix):len(praefix) + 1] in ("-", "") for n in namen):
        praefix = praefix[: praefix.rfind("-") + 1] if "-" in praefix else ""
    anzeige = {}
    for n in namen:
        rest = n[len(praefix):].lstrip("-")
        anzeige[n] = rest if rest else "(Hauptordner)"
    return anzeige, praefix.rstrip("-")


def kuerzen(text: str, laenge: int) -> str:
    """Zu lange Namen vorne kürzen: das Unterscheidende steht meist am Ende."""
    return text if len(text) <= laenge else "…" + text[-(laenge - 1):]


def mio(n: int) -> str:
    return f"{n / 1_000_000:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def usd(x: float | None) -> str:
    return "–" if x is None else f"{x:,.2f} $".replace(",", "X").replace(".", ",").replace("X", ".")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):  # Umlaute auch in der Windows-Konsole
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tage", type=int, default=30, help="Zeitraum in Tagen (Vorgabe 30)")
    ap.add_argument("--alles", action="store_true", help="ganzen Bestand auswerten")
    ap.add_argument("--nach", choices=["modell", "tag", "monat", "projekt"], default="modell")
    ap.add_argument("--pfad", action="append", type=Path, help="weiterer Transkript-Ordner (mehrfach möglich)")
    ap.add_argument("--preise", type=Path, default=HIER / "preise.json")
    ap.add_argument("--json", action="store_true", help="Ergebnis als JSON ausgeben")
    args = ap.parse_args()

    pfade = (args.pfad or []) + standard_pfade()
    if not pfade:
        print("Kein Transkript-Ordner gefunden (~/.claude/projects). Mit --pfad angeben.", file=sys.stderr)
        return 2
    preise = preise_laden(args.preise)
    ab = None if args.alles else datetime.now(timezone.utc) - timedelta(days=args.tage)
    eintraege, dateien = antworten_einlesen(pfade, ab)

    summen: dict[str, dict] = defaultdict(lambda: {**{k: 0 for k in KATEGORIEN}, "antworten": 0, "usd": 0.0, "ohne_preis": 0})
    sitzungen = set()
    tage = set()
    for e in eintraege:
        g = summen[gruppe(e, args.nach)]
        for k in KATEGORIEN:
            g[k] += e["tokens"][k]
        g["antworten"] += 1
        betrag = kosten(e["tokens"], preis_fuer(e["modell"], preise), e["fast"], preise.get("fast_faktor", 2.0))
        if betrag is None:
            g["ohne_preis"] += 1
        else:
            g["usd"] += betrag
        sitzungen.add(e["sitzung"])
        if e["zeit"]:
            tage.add(e["zeit"].astimezone().date())

    gesamt_usd = sum(g["usd"] for g in summen.values())
    zeitraum = "gesamter Bestand" if args.alles else f"letzte {args.tage} Tage"
    if args.json:
        print(json.dumps({"zeitraum": zeitraum, "preisstand": preise.get("_stand"), "dateien": dateien,
                          "sitzungen": len(sitzungen), "aktive_tage": len(tage),
                          "gruppen": summen, "schattenpreis_usd": round(gesamt_usd, 2)}, indent=2, ensure_ascii=False))
        return 0

    print(f"Claude-Code-Verbrauch, {zeitraum} — {len(eintraege)} Antworten, {len(sitzungen)} Sitzungen, "
          f"{len(tage)} aktive Tage, {dateien} Transkriptdateien")
    print(f"Preisstand {preise.get('_stand')}, Mio. Tokens, Schattenpreis = API-Listenpreis\n")
    anzeige = {name: name for name in summen}
    if args.nach == "projekt":
        anzeige, praefix = projektnamen_kuerzen(list(summen))
        if praefix:
            print(f"Projektordner unter: {praefix}\n")
    breite = min(max([len(n) for n in anzeige.values()] + [len(args.nach), 5]) + 2, 50)
    kopf = f"{args.nach:<{breite}}{'Input':>9}{'Cache-W':>10}{'Cache-R':>11}{'Output':>9}{'Schattenpreis':>15}"
    print(kopf)
    print("-" * len(kopf))
    for name, g in sorted(summen.items(), key=lambda kv: (-kv[1]["usd"], kv[0]) if args.nach in ("modell", "projekt") else kv[0]):
        cw = g["cache_write_5m"] + g["cache_write_1h"]
        hinweis = f"  ({g['ohne_preis']} ohne Preis)" if g["ohne_preis"] else ""
        print(f"{kuerzen(anzeige[name], breite - 2):<{breite}}{mio(g['input']):>9}{mio(cw):>10}"
              f"{mio(g['cache_read']):>11}{mio(g['output']):>9}{usd(g['usd']):>15}{hinweis}")
    print("-" * len(kopf))
    print(f"{'Summe':<{breite}}{'':>39}{usd(gesamt_usd):>15}")
    if tage:
        je_tag = gesamt_usd / len(tage)
        print(f"\nJe aktivem Tag {usd(je_tag)} · hochgerechnet auf 30 Tage {usd(gesamt_usd / max((args.tage if not args.alles else len(tage)), 1) * 30)}")
    print("Hinweis: Ein Abo rechnet nicht in Tokens ab (Zeitfenster plus Wochengrenze). Der Schattenpreis zeigt,"
          " was dieselbe Nutzung über die API gekostet hätte.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
