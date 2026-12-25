---
name: token-verbrauch
description: Zählt den Token-Verbrauch aus den lokalen Claude-Code-Transkripten zusammen und rechnet den Schattenpreis aus (was dieselbe Nutzung über die API gekostet hätte), je Modell, Tag, Monat oder Projekt. Auslöser „Token-Verbrauch“, „wie viel verbrauche ich im Abo“, „Schattenpreis“, „lohnt sich lokale KI / API statt Abo“, „ROI lokale KI“.
---

# Token-Verbrauch und Schattenpreis

Ein Abo rechnet nicht in Tokens ab, sondern in Zeitfenstern mit Wochengrenze. Für Vergleiche
(Abo, API, lokales Modell) braucht man trotzdem eine Zahl in Tokens und Euro. Claude Code
speichert jede Sitzung lokal als JSONL unter `~/.claude/projects/`, jede Modellantwort mit
ihren Token-Zahlen. Dieser Skill zählt sie zusammen und bewertet sie mit den API-Listenpreisen.

## Ablauf

`<SKILL>` ist der Ordner, in dem diese Datei liegt. Voraussetzung: Python 3.8 oder neuer, keine Zusatzpakete.

1. Skript ausführen, Zeitraum und Gruppierung nach der Frage wählen:
   ```bash
   python <SKILL>/scripts/token_verbrauch.py --tage 30            # je Modell
   python <SKILL>/scripts/token_verbrauch.py --tage 30 --nach tag
   python <SKILL>/scripts/token_verbrauch.py --alles --nach monat
   python <SKILL>/scripts/token_verbrauch.py --tage 30 --nach projekt
   ```
2. Ergebnis erklären: Summe, Anteil je Modell, Betrag je aktivem Tag, Hochrechnung auf 30 Tage.
3. Bei einer ROI-Frage gegenrechnen: Schattenpreis im Monat vs. Abo-Preis vs. Kosten eines
   lokalen Betriebs (Hardware über die Nutzungsdauer, Strom). Annahmen offen nennen.

## Was die Zahlen bedeuten

- **Cache-Read dominiert fast immer.** Bei langen Sitzungen liest jede Antwort den ganzen
  bisherigen Verlauf aus dem Cache. Das ist billig je Token (0,05–0,1 × Input), aber die Menge ist riesig.
  Ein lokales Modell müsste genau diesen Kontext ebenfalls verarbeiten.
- **Schattenpreis ≠ bezahlt.** Im Abo zahlt man ihn nicht. Er zeigt, was dieselbe Nutzung über
  die API gekostet hätte, und ist damit die faire Vergleichsgröße.
- **Nur dieser Rechner.** Sitzungen auf anderen Geräten oder in der Web-App fehlen. Mehrere
  Ordner lassen sich mit `--pfad` dazunehmen.
- Preise stehen in `scripts/preise.json` mit Stand-Datum. Vor einer Entscheidung auf der Preisseite von
  Anthropic nachsehen und die Datei nachziehen. Modelle ohne Preis werden als „ohne Preis“ ausgewiesen.
  Ausgaben mit „Preisstand 2026-11-30“ rechnen Opus 5.6 mit dem Preis von Opus 5 und liegen dafür rund 70 % zu hoch.

## Grenzen

- Das Skript zählt jede Antwort einmal (Transkripte schreiben eine Antwort oft in mehrere Zeilen,
  ohne Entdoppeln wäre die Summe etwa doppelt so hoch).
- **Claude Cowork / Claude-App:** Gesichert ist nur Claude Code (Terminal, Desktop-Code-Tab, IDE).
  Ob und wo Cowork seine Sitzungen mit Token-Zahlen lokal ablegt, ist nicht geprüft. Läuft der
  Skill in Cowork, braucht er Lesezugriff auf `~/.claude/projects`.
- Liest nur, schreibt nichts, schickt nichts ins Netz.
