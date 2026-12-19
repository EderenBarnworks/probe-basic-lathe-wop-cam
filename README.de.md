# Probe Basic Lathe – WOP-CAM-Tab

Kurzfassung auf Deutsch – ausführlich siehe [README.md](README.md).

Ein User-Tab für Probe Basic Lathe, mit dem man **Drehteile direkt an der Maschine programmiert** –
mit Touchscreen und Tastatur, ohne PC und ohne CAD/CAM. Entstanden an einer umgebauten
Gildemeister NEF 480 („Ditte“).

Rechenkern ist **[WOP – Workshop Optimised Programming](https://github.com/LooksAboutRight/Workshop-Optimised-Programming)**
von LooksAboutRight (MIT-Lizenz). WOP plant die Bahnen, prüft auf Kollisionen (Schneide *und* Halter) und
schreibt den G-Code. Der Tab ist eine Touch-Oberfläche dafür in Probe Basic. WOP ist **nicht** enthalten
und wird separat installiert. Getestet mit WOP 0.1.0.

![WOP-CAM-Tab](docs/wop_cam_de.png)

## Funktionen

- Jobs (`*.wop.json`) anlegen, öffnen, speichern – in `~/linuxcnc/nc_files/wop`.
- Arbeitsplan: Setup/Rohteil, Plandrehen, Längs/Ausdrehen, Kontur drehen, Einstechen/Abstechen, Bohren,
  Gewinde, Maschinenfunktion. Antippen eines Zahlenfelds öffnet ein Ziffernfeld, mit Tastatur direkt tippen.
- **Konturen als Tabelle** (Ø, Z, Ecke R/F, Bogen mit Radius und G2/G3) mit Live-Vorschau.
- **Werkzeuge aus der LinuxCNC-Werkzeugtabelle – nur gelesen.** Offsets bleiben in LinuxCNC.
- **PLANEN** auf Knopfdruck, dann Kollisions- und Leistungsprüfung.
- **ERZEUGEN & LADEN** schreibt `<job>.ngc` und ein Setup-Sheet `<job>.html` und lädt das Programm.
- Deutsch und Englisch über die INI.

![Konturen](docs/contours_de.png)

## Einbau in Kürze

1. WOP aus Debian-Paketen und Git (nicht in den Config-Ordner):
   `sudo apt install git python3-numpy python3-ezdxf python3-pyside6.qtsvg python3-pyside6.qtsvgwidgets`,
   `git clone https://github.com/LooksAboutRight/Workshop-Optimised-Programming.git ~/wop`
2. Maschine einmal in WOP anlegen (*File → Machines → Import → LinuxCNC ini*, Drehzahl/Leistung ergänzen,
   *Make default*). Für WOPs eigenes Fenster unter Debian 13: `python3 tools/fix_wop_sizepolicy.py ~/wop`.
3. `user_tabs/wop_cam` in den `user_tabs`-Ordner der Config kopieren.
4. Optional `[WOP_CAM]` in der INI – Beispiele in `examples/wop_cam.ini` und `examples/ditte.ini`:
   `LANGUAGE = de`, `TOOL_TYPES` (Werkzeugtyp nach Nummernkreis, sonst nach Wörtern im Kommentar),
   `GEAR_HAL_FILE` / `GEAR_PIN` / `GEAR_PAIRS` (Gang-Spalte im Setup-Sheet für Handschaltgetriebe).

## Sicherheit

Jeder Postprozessor kann eine Maschine crashen. G-Code lesen, jedes neue Programm zuerst **in der Luft**
fahren (Override niedrig, Einzelsatz). Die Kollisionsprüfung nutzt Standard-Halterformen. Der G-Code wählt
keinen Gang – passende Drehzahl zum eingelegten Gang prüfen.

Lizenz: GPL-3.0 (WOP behält seine MIT-Lizenz). Entstanden zusammen mit Claude (Anthropic).
