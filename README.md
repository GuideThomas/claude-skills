# Skills für Claude Code

| Plugin | Wozu |
|---|---|
| [motion](#motion--erklärvideos-aus-code) | Erklärvideos und Motion Graphics aus reinem JavaScript |
| [token-verbrauch](#token-verbrauch--was-kostet-meine-nutzung-eigentlich) | Token-Verbrauch und Schattenpreis aus den eigenen Claude-Code-Sitzungen |

## motion — Erklärvideos aus Code

Claude baut damit Motion-Graphics- und Erklärvideos aus reinem JavaScript: als MP4 und als
interaktive HTML-Seite, optional mit 3D (Three.js), künstlicher Stimme (ElevenLabs) und
wortgenauen Untertiteln. Kein Videogenerator, kein Abo, außer für die Stimme.

### Installation

In Claude Code (Desktop-App oder Terminal) nacheinander eingeben:

```
/plugin marketplace add GuideThomas/claude-skills
/plugin install motion@claude-skills
```

Danach Claude Code einmal neu starten. Beim ersten Video prüft Claude, ob die nötigen
Python-Pakete und der Browser für den Export da sind, und installiert sie nach Rückfrage
(einmalig, rund 200 MB). Voraussetzung ist Python 3.10 oder neuer.

Oder einfach Claude den Link zu diesem Repo geben und sagen: „Installiere mir das Plugin motion
von hier.“

### Benutzung

```
/motion:motion Erklärvideo, wie eine Wärmepumpe funktioniert, 30 Sekunden, 16:9
```

Oder ohne Befehl: „Mach mir ein Erklärvideo über …“. Claude fragt fehlende Eckpunkte ab
(Format, Stimme, Untertitel, 3D), zeigt ein Storyboard und liefert dann `video.mp4` und eine
eigenständige HTML-Seite. Die Videos landen unter `motion-videos/<kurzname>/` im Ordner, in
dem die Sitzung läuft.

### Updates

```
/plugin marketplace update claude-skills
```

### Stimme (optional)

Ohne Stimme gibt es Texteinblendungen und Töne. Für eine Sprecherstimme:

- **ElevenLabs-Connector in Claude** (Einstellungen → Connectors), dann kümmert sich Claude um alles, oder
- **eigener ElevenLabs-API-Schlüssel** als Umgebungsvariable `ELEVENLABS_API_KEY`. Den Schlüssel
  nie in den Chat kopieren.

Die Stimme kostet ElevenLabs-Credits (etwa 1 Credit je Zeichen). Claude nennt den Preis, bevor erzeugt wird.

### Getestet

Unter Windows 11: Anlegen, Storyboard, MP4-Export, 3D. macOS und Linux sollten genauso laufen,
sind aber ungeprüft.

Three.js 0.185.1 liegt unverändert bei (MIT-Lizenz, `engine/three/LICENSE`).

## token-verbrauch — was kostet meine Nutzung eigentlich?

Ein Claude-Abo rechnet nicht in Tokens ab, sondern in Zeitfenstern. Wer Abo, API und lokale KI
vergleichen will, braucht trotzdem eine Zahl. Claude Code speichert jede Sitzung lokal mit den
Token-Zahlen jeder Antwort. Dieses Plugin zählt sie zusammen und rechnet den **Schattenpreis**
aus: was dieselbe Nutzung über die API gekostet hätte, je Modell, Tag, Monat oder Projekt.

### Installation

```
/plugin marketplace add GuideThomas/claude-skills
/plugin install token-verbrauch@claude-skills
```

Danach Claude Code einmal neu starten. Voraussetzung ist Python 3.8 oder neuer, ohne Zusatzpakete.

### Benutzung

```
/token-verbrauch:token-verbrauch letzte 30 Tage je Modell
```

Oder ohne Befehl: „Wie viel habe ich diesen Monat an Tokens verbraucht?“, „Was hätte das über die
API gekostet?“, „Lohnt sich lokale KI für mich?“.

### Was man wissen sollte

- **Cache-Lesen ist fast immer der größte Posten.** In langen Sitzungen liest jede Antwort den ganzen
  bisherigen Verlauf erneut. Ein lokales Modell müsste diesen Kontext genauso verarbeiten.
- Gezählt wird nur, was auf diesem Rechner in Claude Code lief (Terminal, Desktop-App, IDE). Ob Claude
  Cowork seine Sitzungen ebenso lokal ablegt, ist ungeprüft.
- Die Preise stehen mit Stand-Datum in `scripts/preise.json` und lassen sich dort nachziehen.
- Liest nur, schreibt nichts, schickt nichts ins Netz.
