# -*- coding: utf-8 -*-
"""
Texts in English (the keys) and German.

    from wopcam.i18n import T
    T('Delete block %d?') % 3

The language comes from [WOP_CAM] LANGUAGE (else [SETUP_SHEET] LANGUAGE, else en).
Add a language: copy DE, translate the values, register it in LANGUAGES.
Unknown texts stay English. WOP's own messages stay English.
"""
LANG = 'en'

DE = {
    # job / list
    'NEW': 'NEU', 'OPEN': 'ÖFFNEN', 'SAVE': 'SPEICHERN', 'SAVE AS': 'UNTER …',
    '+ BLOCK': '+ BLOCK', 'COPY': 'KOPIE', 'DELETE': 'LÖSCHEN', 'ON / OFF': 'EIN / AUS',
    'CONTOURS': 'KONTUREN', 'TOOLS': 'WERKZEUGE', 'UNDO': 'RÜCKG.',
    'PLAN': 'PLANEN', 'GENERATE && LOAD': 'ERZEUGEN && LADEN', 'GENERATE': 'ERZEUGEN',
    'new job': 'neuer Job', 'SETUP / STOCK': 'SETUP / ROHTEIL', 'Setup / stock': 'Setup / Rohteil',
    'off': 'aus', 'NO CONTOUR': 'KEINE KONTUR', 'Block %d: %s': 'Block %d: %s',
    'CONTOUR: %s': 'KONTUR: %s', 'NO CONTOUR CHOSEN': 'KEINE KONTUR GEWÄHLT',
    'YES': 'JA', 'NO': 'NEIN', 'OK': 'OK', 'CANCEL': 'ABBR.', 'CLOSE': 'SCHLIESSEN', 'APPLY': 'ÜBERNEHMEN',
    'Open job': 'Job öffnen', 'Save job': 'Job speichern', 'Name (without extension):': 'Name (ohne Endung):',
    'part': 'teil', '%s exists. Overwrite?': '%s gibt es schon. Überschreiben?',
    'Job': 'Job', 'Save changes?': 'Änderungen speichern?',
    'Delete block': 'Block löschen', 'Delete block %d?': 'Block %d löschen?',
    'The job has no blocks.': 'Der Job hat keine Blöcke.',
    # status / messages
    'Not planned yet - press PLAN': 'Noch nicht geplant – PLANEN drücken',
    'PLANNING ...': 'RECHNET …', 'CHECKING COLLISIONS ...': 'PRÜFT KOLLISIONEN …',
    'PLAN CURRENT': 'PLAN AKTUELL', '%d COLLISION(S)': '%d KOLLISION(EN)', 'NO COLLISION': 'KEINE KOLLISION',
    'PLAN OUT OF DATE - PRESS PLAN': 'PLAN VERALTET – PLANEN DRÜCKEN',
    'ERROR': 'FEHLER', 'COLLISION': 'KOLLISION', 'Collision': 'Kollision',
    'Power block %d: approx. %s kW': 'Leistung Block %d: ca. %s kW',
    'Planning failed:': 'Planen fehlgeschlagen:',
    'The check reports %d collision(s).\nGenerate G-code anyway?':
        'Die Prüfung meldet %d Kollision(en).\nTrotzdem G-Code erzeugen?',
    'Postprocessor': 'Postprozessor', 'The postprocessor reports:': 'Der Postprozessor meldet:',
    'Accept the remedies?': 'Abhilfen übernehmen?', 'no safe remedy': 'keine sichere Abhilfe',
    "WARNING: program incomplete - blocks with open problems are missing.\nThe G-code says 'INCOMPLETE'.":
        "ACHTUNG: Programm unvollständig – Blöcke mit offenen Problemen fehlen.\nIm G-Code steht 'INCOMPLETE'.",
    'Generating failed: %s': 'Erzeugen fehlgeschlagen: %s',
    'WRITTEN: %s': 'GESCHRIEBEN: %s', 'LOADED: %s': 'GELADEN: %s',
    'A program is running - written, but not loaded.': 'Programm läuft – geschrieben, aber nicht geladen.',
    'Written, but not loaded (%s):': 'Geschrieben, aber nicht geladen (%s):',
    'WOP could not be loaded (is it in %s? see README):': 'WOP konnte nicht geladen werden (liegt es in %s? siehe README):',
    # contours
    'Contours': 'Konturen', 'Contour': 'Kontur', 'Contour %d': 'Kontur %d',
    'RENAME': 'UMBENENNEN', '+ LINE': '+ GERADE', '+ ARC': '+ BOGEN', 'DELETE ROW': 'ZEILE LÖSCHEN',
    'Start': 'Start', 'Line': 'Gerade', 'Arc': 'Bogen', 'C': 'F',
    'Element': 'Element', 'Corner': 'Ecke', 'Corner mm': 'Ecke mm', 'Arc R': 'Bogen R', 'Direction': 'Richtung',
    'Row 1 = start point (front, highest Z), then towards the chuck. Ø and Z absolute, '
    'corner R (fillet) or %s (chamfer) at the end point of a line.':
        'Zeile 1 = Startpunkt (vorne, größtes Z), dann Richtung Futter. Ø und Z absolut, '
        'Ecke R (Radius) oder %s (Fase) am Endpunkt einer Geraden.',
    'EDITING: %s': 'BEARBEITET: %s', 'used by block %s': 'benutzt von Block %s',
    'not used by any block': 'von keinem Block benutzt', 'empty': 'leer', 'no contour': 'keine Kontur',
    'This contour comes from WOP\'s sketch editor or a DXF - it can only be changed in WOP.':
        'Diese Kontur kommt aus WOPs Sketch-Editor oder einer DXF – nur in WOP selbst änderbar.',
    'Rename contour': 'Kontur umbenennen', 'Name:': 'Name:', 'Delete contour': 'Kontur löschen',
    'Used by block %s.\nDelete the contour? (The blocks stay, without contour.)':
        'Benutzt von Block %s.\nKontur löschen? (Die Blöcke bleiben, ohne Kontur.)',
    'Row %d: %s': 'Zeile %d: %s', 'Row %s: %s': 'Zeile %s: %s',
    'The contour has an error (marked red).': 'Die Kontur hat einen Fehler (rot markiert).',
    'at least a start point and one element': 'mindestens Startpunkt und ein Element',
    'length 0 - same point as the row before': 'Länge 0 – gleicher Punkt wie die Zeile davor',
    'arc without radius': 'Bogen ohne Radius',
    # tools
    'Tools': 'Werkzeuge', 'Tools in this job': 'Werkzeuge in diesem Job', 'Name': 'Name', 'Type': 'Typ',
    'Nose R': 'Schneiden-R', 'Offset': 'Korrektur', 'READ FROM LINUXCNC': 'AUS LINUXCNC ÜBERNEHMEN',
    'Toolboxes (WOP)': 'Werkzeugkästen (WOP)', 'USE TOOLBOX': 'KASTEN ÜBERNEHMEN', 'default': 'Standard',
    '%d tools': '%d Werkzeuge', '- no toolboxes -': '– keine Werkzeugkästen –',
    'by number (TOOL_TYPES)': 'nach Nummernkreis (TOOL_TYPES)',
    'by words in the tool comment': 'nach Wörtern im Werkzeugkommentar',
    'Source is the LinuxCNC tool table (read only, offsets stay in LinuxCNC). '
    'Type %s, nose radius = D/2, holder = WOP standard shape.':
        'Quelle ist die LinuxCNC-Werkzeugtabelle (nur gelesen, Offsets bleiben in LinuxCNC). '
        'Typ %s, Schneidenradius = D/2, Halter = WOP-Standardform.',
    'Cannot read the tool table: %s': 'Werkzeugtabelle nicht lesbar: %s',
    'Use this toolbox?': 'Werkzeugkasten übernehmen?',
    'Blocks without tool afterwards: %s': 'Blöcke ohne Werkzeug danach: %s',
    'Blocks with a new T number: %s': 'Blöcke mit neuer T-Nummer: %s',
    'tool table not found: %s': 'Werkzeugtabelle nicht gefunden: %s',
    'line %d: no tool number - skipped': 'Zeile %d: keine T-Nummer – übersprungen',
    'line %d: %s - skipped': 'Zeile %d: %s – übersprungen',
    'WARNING %s: D below 0.1 mm for %s - table still in inch? Check the nose radii!':
        'ACHTUNG %s: D unter 0,1 mm bei %s – Tabelle noch in Zoll? Schneidenradien prüfen!',
    'T%d: blade width is not in the LinuxCNC table - WOP default %s mm':
        'T%d: Stechbreite steht nicht in der LinuxCNC-Tabelle – WOP-Standard %s mm',
    'T%d (%s): no diameter - not a drill, skipped': 'T%d (%s): kein Durchmesser – kein Bohrer, übersprungen',
    'T%d (%s): not a lathe tool number in TOOL_TYPES - skipped':
        'T%d (%s): Nummer in keinem TOOL_TYPES-Bereich – übersprungen',
    'T%d: skipped (%s)': 'T%d: übersprungen (%s)',
    'Holder shapes are WOP standard shapes (collision check is rough).':
        'Halterformen sind WOP-Standardformen (Kollisionsprüfung nur grob).',
    'not in the LinuxCNC tool table: %s': 'fehlt in der LinuxCNC-Werkzeugtabelle: %s',
    '%d tools read from %s (read only).': '%d Werkzeuge aus %s übernommen (nur gelesen).',
    # block types
    'Facing': 'Plandrehen', 'Turning / boring': 'Längs / Ausdrehen', 'Contour turning': 'Kontur drehen',
    'Grooving / parting': 'Einstechen / Abstechen', 'Drilling': 'Bohren', 'Threading': 'Gewinde',
    'Machine function': 'Maschinenfunktion', 'Custom path': 'Freier Pfad',
    # form fields
    'Title': 'Titel', 'Tool': 'Werkzeug', 'Strategy': 'Strategie', 'Side': 'Seite',
    'Cutting direction': 'Schnittrichtung', 'Spindle direction': 'Drehrichtung', 'Spindle mode': 'Spindel',
    'Speed / Vc': 'Drehzahl / Vc', 'Speed limit': 'Drehzahlgrenze', 'Feed': 'Vorschub',
    'Depth of cut': 'Zustellung', 'Finish allowance': 'Schlichtaufmaß', 'Finishing pass': 'Schlichtschnitt',
    'Finishing feed': 'Vorschub Schlichten', 'Finishing speed / Vc': 'Drehzahl/Vc Schlichten',
    'Cutter compensation': 'Schneidenradiuskorr.', 'Plunge feed': 'Vorschub Eintauchen',
    'Plunge depth of cut': 'Zustellung Eintauchen', 'Min. clearance angle': 'Freiwinkel min.',
    'Coolant': 'Kühlung', 'Material': 'Werkstoff', 'Stock outside': 'Rohteil außen', 'Stock inside': 'Rohteil innen',
    'Stick-out': 'Ausspannlänge', 'Stock length': 'Rohteillänge', 'Stock front Z': 'Rohteil vorn Z',
    'Safe position X': 'Sicherheit X', 'Safe position Z': 'Sicherheit Z', 'Clearance': 'Abstand',
    'Tool change X': 'Wkz-Wechsel X', 'Tool change Z': 'Wkz-Wechsel Z', 'Machine': 'Maschine',
    'Work offset': 'Nullpunkt', 'X values': 'X-Angaben', 'Depth (absolute Z)': 'Tiefe (Z absolut)',
    'Peck depth': 'Spantiefe', 'Dwell': 'Verweilzeit', 'Drill mode': 'Bohrart', 'Pitch': 'Steigung',
    'Thread (e.g. M30x1.5)': 'Gewinde (z. B. M30x1.5)', 'Start Z': 'Start Z', 'End Z': 'Ende Z',
    'Target': 'Ziel', 'Taper (angle)': 'Kegel (Winkel)', 'Overtravel past centre': 'Überlauf über Mitte',
    'Target Z': 'Ziel Z', 'Bar stock (unlimited)': 'Stange (endlos)', 'Workholding': 'Spannmittel',
    'Jaw point': 'Backenpunkt', 'Gripped inside': 'Innen gespannt',
    # WOP form headings
    'Part': 'Werkstück', 'Project settings': 'Projekt', 'Safe distances': 'Sicherheitsabstände',
    'Thread': 'Gewinde', 'Passes (G76 J, K, R, Q, H)': 'Schnitte (G76 J, K, R, Q, H)',
    'Run-in and run-out (G76 L, E)': 'Ein- und Auslauf (G76 L, E)',
    # WOP choice labels
    'flood': 'Flut', 'mist': 'Nebel', 'none': 'keine', 'centre out': 'von der Mitte nach außen',
    'outside in': 'von außen zur Mitte', 'clockwise': 'rechts (M3)', 'counter-clockwise': 'links (M4)',
    'drilling': 'Bohren', 'peck drilling': 'Spanbrechen', 'peck drilling, full retract': 'Entspanen (ganz raus)',
    'dwell': 'Verweilen', 'optional stop': 'Wahlweiser Halt (M1)', 'program stop': 'Programmhalt (M0)',
    'spindle stop': 'Spindel aus', 'chamfer': 'Fase', 'fillet': 'Radius',
    'css': 'konst. Schnittgeschw. (G96)', 'rpm': 'U/min', '% of blade width': '% der Stechbreite', 'mm': 'mm',
    'along X': 'plan (X)', 'along Z': 'längs (Z)',
    'chip breaking (small retract)': 'Spanbrechen (kurz zurück)', 'full retract': 'ganz zurück',
    'inside': 'innen', 'outside': 'außen', 'Layers': 'Lagen', 'Pockets last': 'Taschen zuletzt',
    'Standard': 'Standard', 'entry': 'Einlauf', 'entry and exit': 'Ein- und Auslauf', 'exit': 'Auslauf',
    'diameter': 'Durchmesser', 'radius': 'Radius',
    # setup sheet
    'finish F': 'Schlichten F', 'plunge F': 'Eintauchen F', '(not defined)': '(nicht definiert)',
    'Gear': 'Gang', 'No current plan - picture, speeds and check are missing.':
        'Kein aktueller Plan – Bild, Drehzahlen und Prüfung fehlen.',
    'Collision check: nothing found.': 'Kollisionsprüfung: nichts gefunden.',
    '%s min (estimate), path %s m': '%s min (Schätzung), Weg %s m', 'bar stock': 'Stange',
    'Stock &amp; setup': 'Rohteil &amp; Aufspannung', 'Stock': 'Rohteil', 'length': 'Länge',
    'Z0 = front face (stock front at Z %s)': 'Z0 = Planfläche vorne (Rohteil vorn bei Z %s)',
    'Safe position': 'Sicherheit', 'clearance': 'Abstand', 'Run time': 'Laufzeit', 'Picture': 'Bild',
    'Nose radius': 'Schneidenradius', 'Blocks': 'Blöcke', 'Operations': 'Arbeitsplan', 'Block': 'Block',
    'Spindle': 'Spindel', 'Feed mm/rev': 'Vorschub mm/U', 'Note': 'Hinweis', 'Messages': 'Meldungen',
}

LANGUAGES = {'de': DE}


def set_language(code):
    global LANG
    LANG = (code or 'en').lower()[:2]


def T(text):
    tab = LANGUAGES.get(LANG)
    if not tab:
        return text
    return tab.get(text, text)


def decimal(text):
    """Decimal comma for German."""
    return text.replace('.', ',') if LANG == 'de' else text
