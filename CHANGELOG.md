# Änderungsprotokoll

Alle Versionen von LD-Machine-Viewer, die neueste oben. Die Versionsnummer folgt dem Schema
`MAJOR.MINOR.PATCH`:

- MAJOR: Umstellungen, bei denen man selbst etwas tun muss (z. B. Einstellungen anpassen)
- MINOR: neue Funktionen
- PATCH: Fehlerbehebungen

Die laufende Version steht in der Oberfläche oben neben dem Namen und im Tab Konfiguration.
Dort ist auch dieses Protokoll zu sehen.

## [1.39.2] – 2026-12-14

### Behoben
- **Artikel:** Lohnfertigungsteile stehen nicht mehr in der Artikelliste. Die Regel: Jede
  vierstellige Nummer (z. B. 6496) ist Lohnfertigung und steht nur noch im Reiter Lohnfertigung,
  alles darüber (z. B. 21055) ist ein Artikel. Auch der Excel-Export der Artikel lässt die
  vierstelligen Nummern aus. Ein Klick auf die Position im Lohnauftrag öffnet weiterhin ihr
  Artikel-Fenster mit Laufzeiten und Notiz.

## [1.39.1] – 2026-12-04

### Behoben
- **Lohnfertigung:** Läuft das Programm der Spannung 2 einer Palette (z. B. `26-6502-02-01` für
  die Palette 6502–6511), stehen jetzt alle Losteile der Palette auf „Läuft“ mit Maschine und
  Fortschritt des Programms, genau wie in der Live-Ansicht (z. B. „DMU 70 · 46 %“). Bisher galten
  sie schon während des Laufs als fertig. Der Fortschritt der Position zählt Spannung 2 anteilig
  mit (Sp. 1 gelaufen und Programm bei 46 % = 73 %); fertig sind sie erst, wenn das Programm
  durchgelaufen ist. Auch die Palette oben zeigt „läuft auf DMU 70 · 46 %“. Eine von Hand gesetzte
  Markierung „Sp. 2 gelaufen“ bleibt gelaufen.

## [1.39.0] – 2026-12-04

### Neu
- **Lohnfertigung:** Statt des Hakens „nur angefangene Positionen“ gibt es über der
  Positionstabelle ein Auswahlfeld „Anzeigen“ mit „alle Positionen“, „nur angefangene“,
  „nur nicht angefangene“ und „nur fertige“, jeweils mit der Anzahl in Klammern.
  „Angefangen“ heißt: schon gelaufen (Sp. 1 oder Sp. 2), aber noch nicht fertig.
- **Lohnfertigung:** Paletten der Spannung 2 lassen sich bearbeiten. Ein Klick auf eine Palette
  in der Liste „Paletten (Spannung 2)“ trägt ihre Positionen in die Felder ein; dort Losteile
  tauschen, dazunehmen oder herausnehmen und „Palette speichern“ (oder Enter), „Abbrechen“ (oder
  Esc) lässt sie wie sie war. Liegt eine eingetragene Position schon auf einer anderen Palette,
  fragt die Seite nach und holt sie von dort herüber; bleibt dort weniger als 2 Positionen, wird
  die andere Palette aufgelöst. Zwei Losteile zwischen zwei vollen Paletten tauschen: erst in der
  einen Palette das Losteil der anderen eintragen, dann in der anderen das frei gewordene.

## [1.38.1] – 2026-12-03

### Geändert
- **Lohnfertigung:** Die Kachel „Teile fertig“ oben im Lohnauftrag ist aufgeteilt in
  „Sp. 1 fertig“ und „Sp. 2 fertig“, jeweils mit „… von … Losteilen fertig“. So ist auf einen
  Blick zu sehen, wie viele Losteile des Auftrags in welcher Spannung fertig sind.

## [1.38.0] – 2026-12-02

### Neu
- **Lohnfertigung (neue Seite):** Ein Lohnauftrag sammelt die NLC-Positionen von … bis, z. B.
  Auftrag 6012 von Hinteregger mit den Positionen 6496 bis 6538. Lohnprogramme heißen wie die
  eigenen, nur mit der vierstelligen NLC-Position (`26-6496-01-01`). Jedes Programm, dessen Nummer
  im Bereich liegt, zählt automatisch zum Lohnauftrag, auch wenn es erst später läuft.
  - Anlegen mit Auftragsnummer, Kunde, Bezeichnung, Bereich und Bemerkung; später bearbeiten,
    abschließen oder löschen. Löschen entfernt nur die Klammer, die Positionen bleiben.
  - Die Bereiche zweier Lohnaufträge dürfen sich nicht überschneiden.
  - Liste: je Lohnauftrag gelaufene Positionen, Laufzeit, Stopps, fertige Teile, Zeitraum,
    Maschinen und ob gerade eine Position läuft.
  - Klick auf einen Lohnauftrag: Summen oben, darunter eine Zeile je Position mit Laufzeit, Anteil,
    Stopps, fertigen Teilen, Ø je Teil, Läufen und letztem Lauf. Wahlweise nur gelaufene
    Positionen, sortiert nach Position, Laufzeit oder letztem Lauf. Klick auf eine Position öffnet
    das Artikel-Fenster.
  - **Spannung 1 und 2:** Jede Position hat zwei Spannungen, jede zählt 50 % zum Fortschritt.
    Spannung 1 zählt automatisch, sobald ein Programm `…-01-…` der Position lief. Spannung 2 läuft
    als Mehrfachspannung (mehrere NLC-Positionen auf einer Palette, ein Programm) und wird je
    Position von Hand abgehakt: per Schalter in der Spalte „Sp. 2“ oder für mehrere Positionen über
    die Felder im Block „Spannung 2 · Mehrfachspannung“ → „Sp. 2 gelaufen“ (auch „zurücknehmen“).
    Lief doch ein Programm `…-02-…` mit der Nummer der Position, zählt Spannung 2 automatisch.
    Spalten Sp. 1, Sp. 2 und Fortschritt je Position, Status „Sp. 1 gelaufen“ bzw. „fertig“, Kachel
    und Listenspalte „Fortschritt“.
  - **Paletten der Mehrfachspannung:** Das Programm der Spannung 2 trägt die Nummer einer Position
    (`26-6496-02-01` für 6496, 6497, 6499 …). Im Block „Spannung 2 · Mehrfachspannung“ bis zu
    **10 Einzelpositionen** eintragen, Lücken erlaubt, und „Als Palette“ klicken (oder Enter).
    Nach 4 Ziffern springt die Eingabe ins nächste Feld; mehrere Nummern aus Excel einfügen verteilt
    sie auf die Felder. Dann wird die Laufzeit des Programms gleichmäßig auf die Positionen der
    Palette verteilt (bei 4 Positionen je ¼), jede bekommt die fertigen Teile der Palette, Ø je
    Teil = Spannung 1 + Anteil am Palettendurchgang, und Spannung 2 zählt für alle automatisch,
    sobald das Programm lief. Die Summe des Lohnauftrags bleibt gleich. Paletten stehen als Chips
    im Block (z. B. „6496–6497, 6499“ mit Laufzeit, Anteil je Position, Durchgängen; ✕ löst sie
    auf), dazu die Spalte „Palette“. Keine Position auf zwei Paletten.
  - **Kalkulation:** Beim Anlegen oder Bearbeiten die kalkulierten Stunden eintragen (z. B. 80 oder
    12,5; leer = ohne). Der Lohnauftrag zeigt dann zwei Balken: **Zeit verbraucht** (Laufzeit von
    den kalkulierten Stunden, über 100 % rot verlängert) und **Auftrag gelaufen** (Fortschritt aus
    Spannung 1 und 2). Dazu die Hochrechnung bei gleichem Tempo, die Ø-Zeit je fertige Position
    kalkuliert und gelaufen, und das Urteil „über Kalkulation“, „im Plan“ (±5 %) oder
    „unter Kalkulation“. Die Liste der Lohnaufträge hat dafür die Spalte Kalkulation mit Balken.
  - Datenbank-Schema 22 (Tabellen `contract_orders`, `contract_pallets`, `contract_pallet_positions` und
    `contract_setup_marks`).

## [1.37.0] – 2026-10-21

### Neu
- **Palette von Hand setzen (Probebetrieb):** In der Ablaufliste des Palettenprogramms auf die
  Palette klicken, die gerade läuft, und bestätigen. Die Live-Karte zählt dann ab dieser Palette
  weiter: Marker, Restzeit und „bis ca.“ stimmen wieder. Für den Einstieg mitten in der Tabelle,
  z. B. bei Palette 7 von pal1sp.p (DMU 70, 15.10.), wo die Live-Karte Palette 1 zeigte.
  - Läuft gerade ein Programm dieser Palette, gilt sie ab dessen Beginn. Während des
    Palettenwechsels oder im Halt beginnt sie mit dem nächsten Start ihres Programms.
  - Die Paletten davor gelten als fertig. Die von Hand gesetzte Palette wird nicht gemessen.
  - Im Fuß steht „Palette von Hand gesetzt um 10:12 Uhr“, bis ein neuer Durchgang beginnt.
  - Gilt auch nach einem Neustart der App (Ereignis `pallet_set` in der Datenbank).

### Entfernt
- Die Aufzeichnung `pallet_line` aus 1.36.1 (Satz der Steuerung beim Palettenwechsel). Ergebnis der
  Diagnose vom 21.10.: Der Satz ist der des Makros `Palett.H` (fast immer 6) und nie die Zeile der
  Tabelle. Bei pal1sp5-7.p kamen Palette 5, 6 und 7 alle mit Satz 6. Die Steuerung verrät also nicht,
  bei welcher Palette eingestiegen wurde. Der Mitschnitt hat beim Palettenwechsel wieder keine Zeile
  je Satz.

## [1.36.2] – 2026-10-16

### Geändert
- **Poti-Stellung auf der Live-Karte:** grün schon ab **95 %** (bisher ab 100 %), gelb nur noch unter
  95 %. Die blassen Zonen im Hintergrund des Balkens sind mit verschoben. Die Farbe richtet sich nach
  der angezeigten, gerundeten Zahl.

## [1.36.1] – 2026-10-16

### Geändert
- **Diagnose Palettenprogramm:** Beim Palettenwechsel (und wenn die Steuerung die Palettentabelle
  selbst abarbeitet) wird der Satz der Steuerung aufgezeichnet, zusammen mit dem Inhalt dieser
  Zeile der Tabelle: als Ereignis `pallet_line` (in `ereignisse.csv` der Diagnose-Datei) und im
  Log, z. B. „Satz 18 → Zeile 18: PAL 7“. Damit lässt sich prüfen, ob die Steuerung so die Palette
  verrät, bei der jemand eingestiegen ist. Hintergrund: DMU 70, 15.10., Einstieg bei Palette 7 von
  pal1sp.p, die Live-Karte zeigte Palette 1. An der Oberfläche ändert sich nichts.
- Der Mitschnitt in der Diagnose-Datei hat während eines Palettenwechsels bei jedem neuen Satz eine
  Zeile.

## [1.36.0] – 2026-10-16

### Neu
- **Pausengrenze je Maschine:** Konfiguration → Bearbeiten → „Pausengrenze der Produktionszeit in
  Minuten“. Läuft so lange kein Programm, beginnt die Produktionszeit auf der Live-Karte von vorn.
  Standard **2 min** (bisher fest 15 min). Datenbank-Schema 21; vorhandene Maschinen bekommen 2 min.
- **Stopps und Pausen hervorgehoben:** Im Statusbalken stehen unter der Produktionszeit „davon
  Stopps 12 min“ rot und „Pausen 1 h 06 min“ orange, jeweils nur, wenn es welche gab. Der Tooltip
  nennt die reine Laufzeit.

### Geändert
- Der **Zeitstreifen** unten im Statusbalken entfällt.
- Die **Programmzeit** im Programmfeld („Programm seit 02:44 Uhr · 4 h 49 min“) entfällt. Palette und
  Produktionszeit zeigen dieselbe Zeit. Der Hinweis „↻ per Satzvorlauf fortgesetzt“ bleibt.
- Fehlen mitten in einem Lauf nur Daten (keine Verbindung, App aus) und läuft danach derselbe Lauf
  weiter, beginnt die Produktionszeit nicht von vorn – auch wenn die Lücke länger als die
  Pausengrenze war.

## [1.35.0] – 2026-10-15

### Neu
- **Artikel-Fenster:** Ein Klick auf eine Zeile oder die Artikelnummer in der Artikelliste öffnet ein
  Fenster mit den Reitern **Laufzeiten**, **Rohling** und **Preise**. „Stückliste“ steht schon grau
  in der Leiste und kommt später.
  - Kopf: Auftragsname (alle Versionen), Notiz, Bild des Bauteils, Status mit laufender Maschine und
    Restlaufzeit, „Änderungen“, Abschließen, CSV Läufe und Löschen. Abschließen, CSV und Löschen
    gelten für den ganzen Auftrag und sind bei Versionen so beschriftet.
  - **Laufzeiten** ist das bisherige Auftragsdetail: Kacheln, Aufspannungen mit Programmen, Ø-Zeit,
    Planzeiten, Bilder je Aufspannung, Laufzeit je Tag, Programmdurchläufe, Löschen.
  - **Bei einer Version** (z. B. 21053V1) nur ihre eigenen Aufspannungen. Die gemeinsame Spannung 1
    und die Vorrichtung der Grundversion stehen darunter, deutlich als „gemeinsam mit V2“ markiert:
    Planzeit, Ø zurücksetzen, Löschen und Bild wirken dort auf alle Versionen. Läufe dieser
    Aufspannungen tragen „gemeinsam“.
  - Direktlink `artikel.html?article=21053V1&tab=preise`; die Live-Karte verlinkt auf den Artikel.
- Artikelliste: neue Spalten **Status** („▶ Läuft“ mit Maschine, sonst offen/abgeschlossen) und
  **Letzte Aktivität** (Datum und Uhrzeit des letzten Laufs).
- **CAM-Doku importieren** steht jetzt in der Artikelliste neben „+ Artikel anlegen“. Nach dem Import
  öffnet sich das Fenster des ersten importierten Artikels.

### Geändert
- **Der Tab „Aufträge“ entfällt.** Alte Lesezeichen (`auftraege.html?order=21053`) führen zum Artikel.
  Gibt es zu einer Nummer keinen eigenen Artikel (gemeinsame Vorstufe der Versionen), zeigt die
  Artikelliste alle Artikel dieser Nummer.
- Der Art-Umschalter heißt **Alle | Bauteile | Felgen**. Der Excel-Export „Nur Bauteile (ohne
  Felgen)“ heißt jetzt `bauteile_<Datum>.xlsx`.
- Den Stift ✎ und den Dialog „Artikel bearbeiten“ gibt es nicht mehr: Rohling und Preise stehen im
  Fenster, die Notiz in seinem Kopf. Material, Rohling, EK und VK lassen sich weiter direkt in der
  Zelle ändern.

## [1.34.0] – 2026-10-15

### Neu
- **Planung: Ansicht „Zeilen | Spalten“.** „Zeilen“ (Standard) zeigt je Meilenstein eine Zeile mit den
  Karten nebeneinander über die ganze Breite, ohne Querscrollen. „Spalten“ ist die bisherige
  Ansicht. Jeder Browser merkt sich die Wahl.
- **„✓ Erledigt“ statt Fertig-Spalte:** Auf jeder Karte und im Dialog nimmt „✓ Erledigt“ die Aufgabe
  vom Board. Erledigte Aufgaben stehen in einer eigenen Liste unter dem Board, „Wieder öffnen“ holt
  sie in die erste Spalte zurück. Eine verknüpfte Änderung gilt weiter als umgesetzt bzw. offen.
  Aufgaben, die schon in „Fertig“ lagen, sind erledigt.
- **Umgesetzte Änderungen** als eigene Liste unter „Offene Änderungen“, die neueste zuerst mit Datum
  der Umsetzung, zuklappbar.
- **Änderung an einer Spannung:** Eine Änderung kann für alle Spannungen gelten (wie bisher) oder
  für eine, z. B. „Aufspannung 2“. Der Alarm auf der Live-Karte kommt dann nur, wenn ein Programm
  genau dieser Spannung angewählt ist oder läuft. Die Karte zeigt „Änderung A03 · Sp. 2“. Die
  gemeinsame Spannung der Grundversion steht bei einer Version nicht zur Wahl, Vorrichtungen
  (08/09) auch nicht. Datenbank-Schema 20; vorhandene Änderungen gelten für alle Spannungen.
- **Änderungsliste als Reiter** im Dialog einer Aufgabe: „Aufgabe | Änderungsliste (2 offen)“.
  Strg+V für Bilder funktioniert dort genauso.
- **Bilder groß beim Drüberfahren** auch auf den Karten im Board und bei den Bildern einer Änderung,
  wie schon in der Artikelliste.

### Geändert
- **Leere Meilensteine sind ausgeblendet.** Unter dem Board steht, welche. Beim Ziehen einer Karte
  erscheinen sie als Ablageziel.
- Konfiguration → Planung: Der frühere „Fertig“-Meilenstein heißt dort „✓ Erledigt (nicht im Board)“.

## [1.33.0] – 2026-10-15

### Neu
- **Auswertung: Jahresansicht.** Laufzeit je Monat als Balken, je Maschine, das Jahr ist wählbar.
  Über jedem Balken steht die Auslastung des Monats (Laufzeit ÷ Einschaltzeit). Der Tooltip nennt
  dazu Einschaltzeit, Auslastung Kalenderzeit und Gestoppt/Fehler. Alle Maschinen haben dieselbe
  Skala. Die Werte gibt es auch als Tabelle („Monatswerte als Tabelle“).
- **Auslastung als Ringe:** Die Kennzahlenkarte je Maschine zeigt Auslastung und Auslastung
  Kalenderzeit zusätzlich als zwei Ringe mit der Prozentzahl in der Mitte.

### Geändert
- **Programme einklappbar:** Der Abschnitt „Programme“ ist zugeklappt und lässt sich mit einem Klick
  aufklappen. Der Browser merkt sich die Wahl.

## [1.32.0] – 2026-10-15

### Geändert
- **Live-Karte: die Zeiten sind klar beschriftet.**
  - Im Programmfeld steht jetzt **immer**, solange ein Lauf aktiv ist, die Programmzeit, z. B.
    „Programm seit 06:10 Uhr · 1 h 25 min, davon 5 min Stopp“. Bisher erschien sie erst nach dem
    ersten Stopp und hieß „Lauf“, obwohl die Stopps mitzählen.
  - **Satzvorlauf:** Setzt ein Satzvorlauf einen früheren Lauf fort, steht darunter
    „↻ per Satzvorlauf fortgesetzt seit 06:05 Uhr · 25 min“. Die Zeit zwischen Laufende und
    Satzvorlauf ist kein Stopp. Sie heißt „unterbrochen“, ebenso Zeit ohne Verbindung.
  - Liegt ein Beginn nicht am selben Tag, steht der Wochentag bzw. das Datum dabei
    („Programm seit Mo 22:10 Uhr“). Das gilt auch für den Palettenmarker.
  - Balken, Programmfeld und Palettenmarker heißen einheitlich „… seit <Uhrzeit> · <Dauer>“, z. B.
    „▶ Palette 8 seit 16:49 Uhr · 23 min · 1 von 4“.
  - Jede Zeit hat einen Tooltip mit einem Satz Erklärung (Produktionszeit, Programmzeit,
    Palettenzeit, Prognose).

## [1.31.1] – 2026-10-14

### Behoben
- **Maschine stand, die Live-Ansicht zeigte „Läuft“.** Die DMU 70 hielt am 14.10. um 08:45 mit
  „PNEUMATIKDRUCK UNTERSCHRITTEN“ an. Die Steuerung meldete aber weiter „gestartet“, deshalb lief die
  Laufzeit weiter.
  - Jetzt achtet die App im Programmlauf auf die Satznummer. Bleibt der Satz stehen und erscheint
    eine neue Meldung der Steuerung, gilt die Maschine nach einer Minute als „Gestoppt“. Ohne
    Meldung gilt sie erst nach 10 min als gestoppt, denn ein langer Satz dauerte bisher bis zu 7 min
    (Planen auf der DMU 70).
  - Die Zeit zählt rückwirkend ab dem letzten Satzwechsel als Stopp, in der Auswertung, im Lauf
    und bei der Einsatzzeit des Werkzeugs. Sobald sich der Satz wieder ändert, gilt „Läuft“.
  - Die Live-Karte zeigt beim Programmstatus „gestartet, Satz steht seit …“. In den Ereignissen
    steht dazu der Eintrag `stall` mit Satz und Meldung.
  - Bei Handbetrieb und MDI greift die Regel nicht.

## [1.31.0] – 2026-10-12

### Neu
- **Auftragsname in der Planung.**
  - Der Aufgaben-Dialog hat neben der Nummer das Feld „Auftragsname“. Bei einer bekannten Nummer
    steht der Name schon drin, bei einer neuen Nummer trägt man ihn gleich mit ein.
  - Der Name ist die Bezeichnung des Auftrags. Er erscheint auf den Karten im Board, im Tab
    Aufträge, in der Artikelliste und auf der Live-Karte und gilt für alle Versionen.
  - Auch „Artikel anlegen“ im Tab Artikel und die erste Änderung zu einer neuen Nummer fragen nach
    dem Auftragsnamen.
- **Meilenstein beim Anlegen einer Änderung:** Man wählt, in welche Spalte des Boards die Aufgabe der
  Änderung kommt (Standard: die erste). In „Fertig“ gilt die Änderung gleich als umgesetzt.
- Der Änderungsdialog zeigt den Auftragsnamen in der Überschrift.

## [1.30.0] – 2026-10-12

### Neu
- **Tab „Planung“: Board mit Aufgaben je Meilenstein.**
  - Spalten Offen, Design, CAD, CAM, Fräsen und Fertig. Spalten und Bearbeiter sind unter
    Konfiguration → Planung pflegbar.
  - Eine Aufgabe hat Titel, Artikel, Bearbeiter, Priorität, Termin und Notiz. Überfällige Aufgaben
    sind rot markiert.
  - Eine neue Auftragsnummer (oder Version) an einer Aufgabe oder Änderung legt den Auftrag samt
    Artikel an. Laufen später seine Programme, buchen sie auf diesen Auftrag. Der Dialog zeigt beim
    Eintippen, ob die Nummer neu ist.
  - Karten zieht man in eine andere Spalte oder an eine andere Stelle, oben steht das Wichtigste. Am
    Tablet geht das über „Bearbeiten“.
  - Filter nach Bearbeiter, Suche und „nur überfällig“.
  - **Automatisch nach „Fräsen“:** Startet an einer Maschine ein Programm eines Auftrags, rücken seine
    Aufgaben aus den Spalten davor in die Spalte „Fräsen“. Aufgaben der Grundversion rücken bei jeder
    Version mit, Aufgaben einer Version nur bei dieser. Aufgaben in späteren Spalten und in „Fertig“
    bleiben, wo sie sind. Welche Spalte das ist, stellt man unter Konfiguration → Planung ein
    („Als Programmlauf“), dort lässt es sich auch abschalten.
- **Änderungsliste je Artikel: A01, A02 …**
  - Mit Text, Bearbeiter und Bildern. 21053V1 hat eine eigene Liste neben 21053.
  - Öffnen aus der Planung, über die neue Spalte „Änderung“ in der Artikelliste, über den Knopf
    „+ Änderung“ im Auftrag (bei Versionen je Version) oder über den Alarm.
  - Bilder per Datei, Foto (Handy/Tablet), Strg+V oder „Aus Zwischenablage“. Strg+V fügt in die
    zuletzt angeklickte Änderung ein, sonst in die neue Änderung, die sie beim Anlegen mitnimmt.
  - Eine neue Änderung legt auf dem Board eine Aufgabe an. Ist die Karte in „Fertig“, gilt die
    Änderung als umgesetzt, wird sie herausgezogen, ist sie wieder offen.
- **Alarm in der Live-Ansicht**, wenn ein Programm eines Artikels mit offener Änderung angewählt ist
  oder läuft, mit Link zur Änderung.

### Geändert
- **Excel-Export der Artikel mit Haken je Zeile** statt der Auswahl „Nur Artikel / Artikel und
  Felgen / Nur Felgen“.
  - Jede Zeile der Artikelliste hat links ein Kästchen, die Kopfzeile eines für alle angezeigten.
  - Mit Haken exportiert der Knopf genau die angehakten Artikel. Ohne Haken exportiert er alles, was
    die Liste gerade zeigt, mit Status-, Art-Filter und Suche.
  - Die Haken bleiben beim Filtern erhalten. „Auswahl aufheben“ entfernt sie.

## [1.28.0] – 2026-10-12

### Neu
- **Altprogramme ohne Jahr werden als Auftrag erkannt.** Ältere Programme heißen noch
  `AUFTRAGSPANNUNG` ohne Trennzeichen, z. B. `1323801.h` = Auftrag 13238, Spannung 01. Bisher
  zählten sie zu keinem Auftrag.
  - Sie legen jetzt den Auftrag an und buchen ihre Zeiten darauf, wie ein neues Programm. Umbenennen
    ist nicht nötig. `1323801` und `26-13238-01-02` gehören zum selben Auftrag.
  - Erkannt werden nur genau sieben Ziffern mit einer gültigen Artikelgruppe vorne (08 Coverrohre
    bis 23 Anbauteile). So legt nicht jedes siebenstellige Programm einen Auftrag an.
  - Schon erfasste Läufe solcher Programme ordnet die App beim nächsten Start ihrem Auftrag zu.

## [1.27.1] – 2026-10-12

### Behoben
- **Produktionszeit im Statusbalken blieb bei gut 24 h stehen.** Die DMU 70 lief von Samstag 00:10
  bis Montag 07:17 am Stück (55 h). Die Live-Ansicht zeigte trotzdem nur rund 24 h, und der Beginn
  „in Produktion seit …“ wanderte mit.
  - Ursache: Für den Balken wurden nur die Zustände der letzten 24 h gelesen.
  - Jetzt liest die App weiter zurück, bis die Pause vor dem Beginn belegt ist, höchstens 60 Tage.
    Danach liest sie nur noch ab kurz vor dem Beginn, das bleibt sparsam.
  - Die erfassten Läufe und Zeiten waren nicht betroffen, nur die Anzeige.
- „in Produktion seit“ nennt bei einem Beginn vor mehr als sechs Tagen das Datum statt des Wochentags.

## [1.27.0] – 2026-10-10

### Neu
- **Artikel: Spalten „Maschine“ und „Stundensatz“.**
  - **Maschine:** wo die Programme des Artikels liefen, die mit der meisten Laufzeit zuerst. Ist ein
    Programm noch nicht gelaufen, gilt die Maschine aus der Tebis-Doku („laut Tebis-Doku“).
  - **Stundensatz:** der Satz, mit dem „Fräsen“ rechnet, bei mehreren Maschinen nach Laufzeit
    gewichtet. „≈“ heißt Durchschnitt aller Stundensätze, „fehlt“ führt zur Konfiguration.
  - Die Suche findet Artikel auch über den Maschinennamen. Im Excel-Export gibt es die Spalte
    „Maschine“ in der Gruppe „Fertigung“.
- **Excel-Export mit oder ohne Felgen:** Nach „Excel-Export“ fragt ein Fenster: Nur Artikel,
  Artikel und Felgen oder Nur Felgen, jeweils mit der Zahl der Zeilen. Die Auswahl steht auch im
  Blatt „Erläuterung“.

## [1.26.0] – 2026-10-10

### Neu
- **Ø-Zeit zurücksetzen** (Auftrag → Programmzeile → „zurücksetzen“ neben der Ø-Zeit), z. B. nach dem
  Einfahren mit Abbrüchen und Neustarts.
  - Die bisherigen Läufe bleiben mit ihren Zeiten stehen. Sie zählen aber nicht mehr in die Ø-Zeit
    (Auftrag, Auswertung je Programm), die Restlaufzeit-Prognose und die Artikelkosten.
  - Bis zum nächsten fertigen Lauf gilt die CAM-Planzeit.
  - Die Zeile zeigt „neu ab …“. Mit „aufheben“ zählen wieder alle Läufe.
- **Artikelbild aus der Spannung:** Jeder Artikel zeigt das Bild seiner letzten Spannung, so hat
  jede Version ihr eigenes. Ohne Bild gilt die übernommene Spannung 1, sonst das Auftragsbild. Das
  gilt auch für den Excel-Export.

### Geändert
- **Datenbank-Schema 18** mit der neuen Tabelle `program_resets`. Sie wird beim Start automatisch
  angelegt.

## [1.25.0] – 2026-10-10

### Geändert
- **Versionen bauen auf der gemeinsamen Spannung 1 auf.** Beispiel 21054: Spannung 1 ist für alle
  gleich (Grundversion), Spannung 2 unterscheidet V1, V2 und V3.
  - **Artikel:** Nur die Endartikel V1, V2, V3 stehen in der Liste. Die Grundversion fällt weg,
    wenn sie nur aus der Vorstufe besteht.
  - **Laufzeit je Teil und Fräsen** jeder Version enthalten die Spannung 1 der Grundversion, mit dem
    Hinweis „inkl. Sp. 1“.
  - **Aufträge:** Die Grundversion heißt dort „gemeinsame Vorstufe der Versionen“ und hat keine
    fertigen Teile mehr; bisher zählten bei 21054 z. B. 17 Vorstufen als fertig. Ø-Zeit und Planzeit
    je Teil der Versionen enthalten die übernommene Spannung.
  - Hat die Grundversion eine eigene letzte Spannung (z. B. 02), bleibt sie ein eigener Artikel.

### Neu
- **Excel-Export neu: übersichtlicher, mit Bild und Formeln.**
  - **Aufbau:**
    - Bild des Artikels in jeder Zeile
    - farbige Spaltengruppen, größere Schrift und Zeilen
    - Bild und Artikel bleiben beim Scrollen stehen
    - Querformat beim Drucken
  - **Formeln wie in der Artikelliste:** Material (Auswahl), Form, Maße, Laufzeit je Teil,
    Stundensatz, EK und VK sind Eingaben (gelb).
    - Volumen, Gewicht, Materialpreis, Fräsen, Herstellkosten und Marge rechnen nach.
    - Dichte und Preis je kg kommen aus dem Blatt „Materialien“.
    - Alles auf dem Stand des Exports.
  - Neues Blatt „Erläuterung“ mit den Formeln in Worten.
- **Bild groß beim Drüberfahren** (Tab Artikel): Das Vorschaubild öffnet rechts daneben eine große
  Ansicht. Sie bleibt immer im sichtbaren Bereich und lädt das große Bild erst beim ersten Hovern.

## [1.24.0] – 2026-10-10

### Neu
- **Tab „Artikel“:** Je Auftrag und Version gibt es einen Artikel (21053, 21053V1, 21053V2 …), je
  Felge einen.
  - Die Artikel entstehen automatisch aus den erfassten Programmen und Planzeiten.
  - Umgekehrt legt „+ Artikel anlegen“ (z. B. `21060V1`) den Auftrag mit an.
  - **Spalten:**
    - Bild, Artikel, Bezeichnung
    - Material, Rohling (Maße mit Gewicht), Preis je kg, Materialpreis
    - Laufzeit je Teil, Preis Fräsen, Herstellkosten
    - EK, VK, Marge
    - Stück produziert, Gesamtlaufzeit, letzte Produktion
  - **Rohling:** Material aus einer Liste und Maße, als Block L × B × H oder Rund Ø × L in mm.
    - Gewicht = Volumen × Dichte des Materials, Materialpreis = Gewicht × Preis je kg.
  - **Preis Fräsen:** Laufzeit je Teil (alle Aufspannungen, ohne Vorrichtung) × Stundensatz der
    Maschine.
    - Lief ein Programm auf mehreren Maschinen, wird der Stundensatz nach Laufzeit gewichtet.
    - Hat ein Programm noch keine Ø-Zeit, gilt die CAM-Planzeit. Der Wert ist dann mit „≈“ markiert.
  - **Herstellkosten** = Material + Fräsen, **Marge** = VK − Herstellkosten.
    - EK, VK und eine Notiz trägst du im Dialog „Bearbeiten“ ein.
  - **Excel-Export** als echte .xlsx-Datei:
    - Kopfzeile fixiert, mit Filter
    - €-, Zeit- und Datumsformate
    - Summenzeile
    - zweites Blatt mit der Materialliste
  - **Alle Spalten ohne Scrollbalken:** Die Seite nutzt die volle Bildschirmbreite. Die
    Bezeichnung steht unter der Artikelnummer, Maße und Marge in % stehen zweizeilig.
  - **Direkt in der Zelle bearbeiten wie in Excel:**
    - Material öffnet eine Auswahl. Rohling öffnet ein kleines Fenster mit Form und Maßen, das
      Volumen und Materialpreis beim Tippen mitrechnet. EK und VK sind Eingabefelder.
    - Enter oder Verlassen speichert, Esc verwirft, Tab springt zur nächsten Zelle der Zeile.
    - Die Notiz und alles auf einmal gibt es weiter über ✎.
  - Unter 1280 px Breite (Tablet, Handy) wird jede Zeile eine Karte, ebenfalls ohne Scrollbalken.
- **Stundensatz je Maschine** (Konfiguration → Maschinen → Bearbeiten).
- **Spaltenköpfe kräftiger:** In allen Tabellen der App sind die Spaltenbezeichnungen jetzt fett,
  dunkler und leicht hinterlegt.
- **Materialliste mit Dichte (g/cm³) und Preis je kg** (Konfiguration → Artikel).

### Behoben
- Ein ausgeblendeter Hinweisbalken erschien als leerer Streifen, z. B. im Tab Aufträge.

### Geändert
- **Neue Bibliothek `openpyxl`** für den Excel-Export. Docker-Image und portable Version bringen sie mit.
- **Datenbank-Schema 17:** neue Tabellen `articles` und `materials` sowie die Spalte
  `machines.hourly_rate`. Alles wird beim Start automatisch angelegt.

## [1.23.0] – 2026-10-10

### Neu
- **Produktionszeit im grünen Balken (Live):** Der Balken zeigt, seit wann die Maschine produziert.
  - NC-Stopps, Palettenwechsel und kurzes „Bereit“ zwischen zwei Programmen setzen ihn nicht mehr
    zurück. Erst 15 min ohne Programmlauf beginnen von vorn.
  - Ein Zeitstreifen unten im Balken zeigt den Verlauf seit Beginn: hell = Lauf, gelb = Stopp,
    Lücke = Pause. Ein Tooltip nennt Lauf, Stopps und Pausen.
  - Im Stopp oder in einer kurzen Pause bleibt die Produktionszeit stehen, darunter steht
    „Gestoppt seit 2 min“.
- **Palettenliste: bis wann je Palette.**
  - Laufende Palette: „seit 16:49 · bis ca. 18:05 Uhr“, offene Paletten: „bis ca. 19:30 Uhr“.
  - Fehlt davor die Zeit eines Auftragsprogramms, steht „bis frühestens“.
  - Fertige Paletten zeigen ihren Zeitraum, z. B. „16:49–17:12 Uhr“.
- **Konfiguration mit Untertabs:** Maschinen, Werkzeuge, Artikel, System, Versionen. Alte Links wie
  „v1.23.0“ oben oder „Hersteller verwalten“ führen zum passenden Reiter.
- **Fehlersammler** (Konfiguration → Maschinen): je Maschine alle Meldungen der Steuerung mit Datum
  und Uhrzeit, neueste zuerst.
  - Zeitraum 7 Tage bis 1 Jahr, dazu eine Suche.
  - Darüber stehen die häufigsten Meldungen mit Anzahl. Ein Klick filtert die Liste.
- **Frist bis „abgeschlossen“ einstellbar** (Konfiguration → Artikel): Nach wie vielen Tagen ohne
  Programmlauf Aufträge und Felgen abgeschlossen werden.
  - Standard bleibt 7 Tage, 0 = nie automatisch.
  - Die neue Frist gilt sofort.

### Geändert
- **Fertige Teile statt fertiger Läufe:** Gezählt werden die fertigen Läufe des letzten Programms
  der letzten Aufspannung. Erst dort ist ein Teil fertig. Bisher wurden die fertigen Läufe aller
  Aufspannungen addiert.
  - Vorrichtungsbau zählt nicht. Bei Versionen zählt jede Version für sich, der Auftrag ist die Summe.
  - Gilt für die Liste („Fertige Teile“), die Kachel im Auftrag und die Köpfe der Versionen. Bei
    Felgen heißt es „Fertige Felgen“.
  - Die Karten der Aufspannungen zeigen weiter ihre fertigen Läufe.

## [1.22.0] – 2026-10-10

Grundlage ist die Diagnose vom 10.10., eine Woche Vollbetrieb an beiden Maschinen.

### Geändert
- **Weniger Last für die Steuerungen.** Bisher gingen bei jeder Abfrage (alle 2 s) sechs Lesebefehle
  an die Maschine, jetzt sind es im Mittel rund ein Drittel weniger.
  - Programmstatus, Betriebsart und Programm mit Satznummer werden weiter jedes Mal gelesen. Das
    Werkzeug in der Spindel wird bei laufendem Programm ebenfalls jedes Mal gelesen.
  - Seltener gelesen werden der Override (alle 6 s, im Leerlauf alle 30 s), die Meldungen der
    Steuerung (alle 10 s) und das Werkzeug, wenn kein Programm läuft (alle 20 s).
  - Ändern sich Status, Betriebsart oder Programm, liest die App sofort alles.
  - **Leerlauf:** Ist die Maschine seit 5 min bereit und nichts ändert sich, fragt die App nur noch
    alle 5 s. Ein Start fällt dann höchstens 5 s später auf.
- **Timeout 10 s statt 5 s:** Die DMU 70 antwortete beim Laden großer Programme mehrmals am Tag erst
  nach über 5 s. Jedes Mal baute die App die Verbindung neu auf, was zusätzliche Last bedeutet.

### Behoben
- **Kurzer Verbindungsabbruch beim Start:** Startete ein Programm genau in einer solchen Lücke
  (höchstens 30 s), galt der Start bisher als nicht beobachtet. Der Lauf fehlte dann in der Ø-Zeit
  und der Prognose.
  - Beispiel: DMU 70, 9.10. 16:19, ein Lauf von 6,5 h mit `26-21048-02-01`.
- **Fehlstart bei sehr großen Programmen war „fertig“:** Bei Programmen, die zu groß zum Einlesen
  sind (über 20 MB, Satzanzahl unbekannt), zählt jetzt ein Lauf, der nicht über Satz 100 hinauskam,
  als unterbrochen.
  - Beispiel: `26-21048-02-01` (25,9 MB) am 8.10. zweimal 18 s „fertig“.
- **Satzvorlauf aus dem Ordner der Palettentabelle:** Ein Satzvorlauf setzt den Lauf jetzt auch fort,
  wenn das Programm aus einem anderen Ordner gestartet wird (gleicher Name).
  - Beispiel: DMU 70, 8.10.: bis Satz 50.364 aus 21048, nach 8 min ab Satz 50.367 über die
    Palettentabelle von 21051. Bisher entstanden daraus zwei Läufe.

## [1.21.1] – 2026-10-08

### Geändert
- **Bild auf der Live-Karte so groß wie das Maschinenbild:** 200 × 150 px statt 84 px, am Handy
  96 × 72 px wie das Maschinenbild dort.
  - Gilt für das Bild der Aufspannung und für das Auftragsbild, falls die Aufspannung keins hat.
  - Der Text des Programmfelds steht oben links daneben.
  - Damit das Bild scharf bleibt, wählt der Browser die passende Größe: Normale Bildschirme laden
    weiter das Vorschaubild. Bildschirme mit hoher Pixeldichte (z. B. Tablet) laden das große Bild.

## [1.21.0] – 2026-10-08

### Neu
- **Bild je Aufspannung** (Tab „Aufträge“), z. B. ein Foto der Spannsituation.
  - Jede Karte einer Aufspannung hat oben einen Bildbereich. Die Buttons sind dieselben wie beim
    Auftragsbild, am Handy mit „Foto aufnehmen“.
  - Gilt für Felgen je Spannung und bei Versionen je Aufspannung der Version, auch für die
    Vorrichtung.
  - **Strg+V:** Bildbereich der Aufspannung anklicken, er wird blau umrandet, dann Strg+V. Ohne
    diesen Klick setzt Strg+V wie bisher das Auftragsbild.
  - Löschen der Aufspannung oder des Auftrags löscht auch ihre Bilder.
- **Live-Karte:** Läuft ein Programm einer Aufspannung mit Bild, zeigt die Karte deren Bild statt
  des Auftragsbilds. Ohne Bild der Aufspannung bleibt es beim Auftragsbild.

### Geändert
- Das Bild auf der Live-Karte ist größer: 84 statt 64 px, am Handy 64 statt 52 px. Es steht jetzt
  neben dem ganzen Text des Programmfelds.
- **Datenbank-Schema 16** mit der neuen Tabelle `setup_images`. Sie wird beim Start automatisch
  angelegt.

## [1.20.0] – 2026-10-07

### Neu
- **Programm, Aufspannung oder ganzen Auftrag löschen** (Tab „Aufträge“), z. B. nach dem Import
  einer falsch benannten CAM-Doku oder für Testprogramme.
  - **Programm:** „Löschen“ am Ende jeder Programmzeile. Gelöscht werden alle Läufe des Programms
    in diesem Auftrag, gleich aus welchem Ordner, und seine Planzeit.
  - **Aufspannung:** „Aufspannung löschen“ (bei Felgen „Spannung löschen“) im Kopf der Karte, mit
    allen Programmen. Bei Versionen nur die Aufspannung dieser Version.
  - **Auftrag:** „Auftrag löschen“ bzw. „Felge löschen“ neben „Abschließen“. Gelöscht werden
    Läufe, Planzeiten, Bezeichnung und Bild.
  - Vor dem Löschen fragt die App nach und nennt, was gelöscht wird. Rückgängig machen geht nicht.
  - Wie beim einzelnen Lauf bleibt die Laufzeit der Maschine in der Auswertung erhalten. Jeder
    gelöschte Lauf steht als Ereignis `run_deleted` in der Datenbank.
  - Solange ein Lauf noch nicht beendet ist, steht statt des Knopfs „läuft“.
  - Läuft ein Programm später wieder oder ist es noch angewählt, wird es neu erfasst. Ein
    gelöschter Auftrag entsteht dann neu, ohne die gelöschten Daten.

## [1.19.0] – 2026-10-07

### Neu
- **CAM-Planzeiten aus der Tebis-Doku:** Im Tab „Aufträge“ liest „CAM-Doku importieren“ die
  PDF-Doku einer Aufspannung, auch mehrere Dateien auf einmal.
  - Auftrag bzw. Felge wird angelegt, falls es sie noch nicht gibt, und je Programm wird die
    Planzeit aus dem Programmablauf gespeichert.
  - Ist die Bezeichnung leer, kommt sie aus dem Namen der CAD-Datei, z. B. „Abdeckung rechts 1 cvo“.
  - Eine Meldung nennt die übernommenen Programme mit Zeit, Spannung und Maschine, danach öffnet
    sich der Auftrag.
- **Planzeit von Hand:**
  - Neue Spalte „Plan (CAM)“ mit „ändern“ (`4,5` oder `4:30`, leer = entfernen).
  - Für Programme ohne Zeile gibt es ein eigenes Feld, z. B. für eine Version ohne Doku.
- **Plan neben Ist im Auftrag:**
  - Programme mit Planzeit stehen schon vor dem ersten Lauf in ihrer Aufspannung.
  - Aufspannung, Version und die Kachel „Ø Bearbeitungszeit je Teil“ zeigen die Summe der
    Planzeiten.
- **Restlaufzeit beim ersten Lauf:** Die Live-Karte rechnet mit der Planzeit („Prognose aus der
  CAM-Planzeit“) statt der groben Schätzung aus der Satznummer.
- **Palettenliste:** Programme ohne frühere Läufe bekommen ihre Planzeit statt „ohne Zeit“. Der Fuß
  nennt sie („Zeit aus der CAM-Planung“), aus „fertig frühestens“ wird eine feste Uhrzeit.
- **Diagnose-Datei:** enthält jetzt `planzeiten.csv`.

### Geändert
- **Testanläufe zählen nicht mehr als übliche Laufzeit, wenn eine Planzeit bekannt ist.** Läufe unter
  25 % der Planzeit fließen nicht in Restlaufzeit und Palettenliste ein.
  - Beispiel: Bei `21-21053v2-02-01` stand ein Lauf mit 27 s als fertig, die Planzeit ist 2 h 21 min.
  - Die Ø-Zeiten im Auftrag zählen weiter alle fertigen Läufe. Einen Fehlstart entfernt man dort
    mit „Löschen“.
- **Neue Bibliothek `pypdf`:** Docker-Image und portable Version bringen sie mit.
- **Datenbank-Schema 15** mit der neuen Tabelle `program_plans`. Sie wird beim Start automatisch
  angelegt.

## [1.18.1] – 2026-10-07

### Behoben
- **Programm doppelt im Auftrag:** `26-21051-02-01.h` lief auch als Kopie aus dem Ordner von 21053
  und stand deshalb zweimal unter Aufspannung 2. Grundlage ist die Diagnose vom 7.10.
  - Ein Programm ist jetzt sein Name, nicht sein Ordner: Beide Speicherorte ergeben eine Zeile mit
    allen Läufen und einer gemeinsamen Ø-Zeit je Teil, dazu „· 2 Ordner“ mit den Pfaden im Tooltip.
  - Ebenso in der Auswertung je Programm.
  - Die Restlaufzeit der Kopie nutzt jetzt die Läufe des Originals. Bisher gab es dort nur die grobe
    Schätzung aus der Satznummer, obwohl schon vollständige Läufe da waren.

## [1.18.0] – 2026-10-07

### Geändert
- **Das Jahr im Programmnamen zählt nicht mehr:** `21-21053v1-02-01`, `25-21053-…` und
  `26-21053-01-01` gehören alle zum Auftrag 21053.
  - Beispiel: Ein Programm `21-21053v1-02-01` landete bisher als eigener Auftrag „21053 (2021)“.
    Jetzt steht es im Auftrag 21053 im Block „Version V1“.
  - Der Schlüssel eines Auftrags ist nur noch die Nummer (`21053` statt `26-21053`), Links und
    CSV-Dateien heißen entsprechend.
  - Das Jahr steht nicht mehr in Liste, Auftrag und Live-Karte („Auftrag 21053 V1 · Aufspannung 2 …“).
  - Beim Update werden Aufträge mit gleicher Nummer aus verschiedenen Jahren einmalig
    zusammengeführt. Bezeichnung und Bild bleiben erhalten, vorhandene Bilder funktionieren weiter.

## [1.17.0] – 2026-10-07

### Geändert
- **Versionen gehören zum Grundauftrag:** `26-21053V1-01-01`, `-V2-` … stehen jetzt im Auftrag
  21053 statt als eigene Aufträge.
  - Laufzeit, Stopps und Läufe des Auftrags zählen über alle Versionen.
  - Im Detail hat jede Version einen eigenen Block mit ihren Aufspannungen und ihrer
    Ø Bearbeitungszeit je Teil, denn eine Version ist eine andere Ausführung des Teils.
  - In der Liste steht die Version hinter der Nummer, z. B. „21053 · 2026 · V1, V2“. Die Suche
    findet den Auftrag auch über „21053V1“.
  - Die Live-Karte zeigt „Auftrag 21053 V1 (2026) · …“. Der CSV-Export hat eine Spalte „Version“.
  - Beim Update werden die bisherigen Versionsaufträge einmalig in den Grundauftrag übernommen.
    Bezeichnung und Bild des Grundauftrags bleiben; fehlen sie, kommen sie von der Version.

## [1.16.0] – 2026-10-07

### Neu
- **Felgen** werden erkannt und wie Aufträge erfasst, ohne die Programme umzubenennen.
  - Schema `BBDDBBZZ-SS[ Zusatz]`, z. B. `10101018-01 tasche` = einteilig, Design 999, 10 × 18″,
    Spannung 1, Zusatz „tasche“. Breite unter 20 in ganzen Zoll, ab 20 in Zehntel (85 = 8,5″).
  - Je Felge ein Eintrag im Tab „Aufträge“, mit Filter „Alle / Aufträge / Felgen“.
  - Die Programme einer Spannung (`-01`, `-01 tasche`, `-01 einarm`) stehen einzeln und ergeben
    zusammen die Ø Bearbeitungszeit je Felge.
  - Die Live-Karte zeigt z. B. „Felge 999 · einteilig · 10 × 18″ · Spannung 1 · tasche“.
  - Die Design-Namen sind unter Konfiguration → **Felgen-Designs** pflegbar, mit 10 = 999 bis
    90 = Sonder als Start.
- **Werkzeugauswertung sortieren** über die Spaltenköpfe direkt über der Liste jeder Maschine:
  nach T-Nummer, meisten Aufrufen oder meister Laufzeit.
  - Der Pfeil zeigt die aktive Sortierung. Die Umschalter oben in der Filterleiste entfallen dafür.
- **Laufzeit gesamt** je Werkzeug: Einsatzzeit seit Beginn der Erfassung, als eigene Spalte neben den
  Aufrufen, dazu die Kachel „Meiste Laufzeit“ und eine Spalte im CSV-Export.
  - Anders als die Standzeit beginnt sie beim Zurücksetzen nicht neu.
- **Aufträge schließen sich automatisch**, wenn 7 Tage lang kein Programm des Auftrags lief.
  - Im Detail steht dann „(automatisch, 7 Tage ohne Programmlauf)“.
  - Läuft der Auftrag wieder an oder wird er von Hand geöffnet, ist er wieder offen. Nach dem
    Öffnen von Hand beginnen die 7 Tage neu.

### Geändert
- Im Auftrag entfällt die Kachel „Durchlaufzeit“.
- Das voraussichtliche Ende im Auftrag („läuft gerade“) nennt wie auf der Live-Seite „morgen“ bzw.
  den Wochentag, wenn es nicht mehr heute ist.

## [1.15.1] – 2026-10-07

### Behoben
Grundlage ist die Diagnose-Datei vom 7.10.: Palettenprogramm pal2sp.p an der DMU 70 über Nacht.
Die Restzeit blieb die ganze Nacht eine Schätzung („mind.“, „fertig frühestens“).

- **Fehlstart als „fertig“ gezählt:** Um 17:31 lief 26-21051-02-01 nur bis Satz 34 von 514.998,
  dann kam der Neueinstieg. Die iTNC meldete direkt „inaktiv“, und der 14-s-Lauf zählte als fertig.
  - Kommt ein Programm nicht über seine ersten Sätze hinaus, ist der Lauf jetzt „unterbrochen“.
- **Neueinstieg per Satzvorlauf wurde ein Teillauf:** Der unterbrochene Lauf von 16:49 (bis Satz
  66.865) wurde bei Satz 66.851 nicht fortgesetzt. Dazwischen lagen die Vorrichtung und der
  Fehlstart.
  - Die App merkt sich jetzt die letzten 10 beendeten Läufe und setzt den passenden fort.
  - Palette 8 wird damit ein vollständiger Lauf und für Palette 9 die Grundlage der Prognose. Bisher
    gab es dort nur die grobe Schätzung aus der Satznummer.
  - In der Ablaufliste läuft Palette 8 seit dem ersten Start. Gemessen wird sie dann nicht, denn der
    Teil vor dem Neueinstieg fehlt in der Messung. Es gilt die Laufzeit des fertigen Laufs.
- **P-Ende ohne Zeit machte alles zur Mindestzeit:** P-Ende war noch nie gelaufen. Deshalb hieß es
  die ganze Nacht „mind.“ und „fertig frühestens“.
  - Fehlt nur die Zeit von Hilfsprogrammen ohne Auftragsnummer (Drehen, P-Ende), steht jetzt
    „ca.“ mit fester Uhrzeit. Der Fuß nennt sie weiter.
- Das echte Format der Palettentabelle (mit `#STRUCTBEGIN`-Kopf) ist jetzt als Test hinterlegt.

## [1.15.0] – 2026-10-06

### Neu
- **Marker für die laufende Palette:** Im Programmfeld der Live-Karte steht z. B.
  „▶ Palette 8 · seit 16:49 Uhr (23 min) · 1 von 4“. In der Ablaufliste steht bei der laufenden
  Palette zusätzlich „seit …“.
- **Programm zum ersten Mal auf der Palette:** Statt „mind. 47 s“ je Palette gilt die Prognose des
  laufenden Laufs (bisherige Laufzeit plus Rest) auch für die weiteren Paletten mit diesem Programm.
  Der Fuß der Liste nennt das („geschätzt aus dem laufenden Lauf“).
- Liegt das voraussichtliche Ende nicht mehr heute, steht „morgen“ bzw. der Wochentag davor, auch
  bei der Restlaufzeit des Programms.

### Behoben
- **Nach einem Neustart der App** (z. B. Update) mitten im Palettenprogramm war keine Palette
  markiert. Beobachtet an der DMU 70 mit pal2sp.p um 17:05.
  - Ursache: Die Palettentabelle war in dem Moment noch nicht neu eingelesen. Das laufende Programm
    galt danach als schon zugeordnet.
  - Außerdem bestimmt die App die Stelle jetzt aus den Läufen in der Datenbank, statt bei der ersten
    passenden Zeile anzufangen. Palette und Beginn stimmen damit auch nach einem Neustart.

## [1.14.0] – 2026-10-06

### Neu
- **Eilgang-Poti** als Balken auf der Live-Karte, unter dem Vorschub. Skala und Farben wie bei
  Vorschub und Spindel. Die Zeile „Eilgang (FMAX)“ bei den Angaben darunter entfällt dafür.
- **Auftragsbild aus der Zwischenablage:** Bild kopieren (z. B. Screenshot) und im geöffneten
  Auftrag Strg+V drücken.
  - Ist schon ein Bild da, fragt die App vor dem Ersetzen.
  - Am PC unter `localhost` gibt es dafür zusätzlich den Button „Aus Zwischenablage“.
- **Ablaufliste beim Palettenprogramm (.P):** Die Live-Karte zeigt, welche Programme die
  Palettentabelle nacheinander abarbeitet.
  - Eine Zeile je Palette mit Programmen und erwarteter Zeit, fertige mit ✓, die laufende mit ▶.
    Gesperrte Paletten sind durchgestrichen.
  - Darüber die Restzeit und das voraussichtliche Ende, darunter die Gesamtzeit.
  - Die Zeiten kommen aus früheren Läufen. Sobald ein Programm in diesem Palettenprogramm fertig ist,
    gilt die gemessene Zeit, dann mit Palettenwechsel.
  - Die Diagnose-Datei enthält die Palettentabellen jetzt unter `paletten/`.
  - Beim Update liest die App die Palettentabellen einmal neu ein.

## [1.13.0] – 2026-10-06

### Neu
- **Vorrichtung:** Spannung 08 und 09 sind Vorrichtungsbau, z. B. `26-21048-08-01`.
  - Im Auftrag stehen sie als eigene Karte „Vorrichtung (Spannung 08)“.
  - Ihre Zeit zählt zur Laufzeit des Auftrags („davon Vorrichtung …“), aber nicht mehr zur
    Ø-Bearbeitungszeit je Teil.
  - Beispiel 26-21048 vom 06.10.: 952,7 statt 966,2 min je Teil.

### Behoben
Grundlage ist die Diagnose-Datei vom 06.10.

- **Zu große Programme** (z. B. 26-21048-02-01 mit 57,8 MB an der DMU 105) und Makros wie
  `PLC:\PLC\Palett.H` wurden jede Minute neu versucht, jedes Mal mit eigener Verbindung zur
  Steuerung.
  - Jetzt prüft die App ein zu großes Programm nur einmal je Lauf auf Änderungen.
  - `PLC:\`-Makros liest sie gar nicht mehr, dafür bräuchte sie PLC-Rechte.
- **Log-Dateien** reichten nur rund 15 Stunden zurück.
  - Ursache: Die LSV2-Bibliothek schrieb bei jeder Abfrage der Fehlermeldungen zwei Zeilen
    („NO_NEXT_ERROR“), rund 75.000 Zeilen am Tag.
  - Jetzt stehen von ihr nur noch echte Fehler im Log. Die Diagnose-Datei enthält damit wieder
    mehrere Tage.
  - Auch „Werkzeugtabelle gelesen“ steht nur noch beim ersten Lesen und bei geänderten Namen im Log.

## [1.12.0] – 2026-10-06

### Neu
- **Lauf löschen** im Auftrag (Programmdurchläufe → „Löschen“), z. B. für einen Fehllauf oder ein
  Nachprogramm.
  - Der Lauf zählt danach nicht mehr zum Auftrag, zu den Ø-Stückzeiten und zur
    Restlaufzeit-Prognose.
  - Die Laufzeit der Maschine in der Auswertung bleibt erhalten.
  - Nur beendete Läufe, mit Rückfrage. Das Löschen wird als Ereignis protokolliert.

### Behoben
- Die Liste „Programmdurchläufe“ klappte beim automatischen Aktualisieren alle 20 s wieder zu.
- Ein neuer Auftrag, dessen erster Lauf noch lief, zeigte in der Auftragsliste bei „Fertige Läufe“
  „null“ statt 0.

## [1.11.1] – 2026-10-05

### Behoben
Grundlage ist die Diagnose-Datei aus dem Feldtest an DMU 70 und DMU 105.

- **Handbetrieb und MDI** erzeugen keine Läufe mehr.
  - MDI-Sätze und Makros im Handbetrieb wurden als kurze Läufe des angewählten Programms gebucht
    und seit 1.11.0 sogar als „fertig“. Allein an der DMU 105 waren das am 5.10. über 50 Läufe von
    2–11 s.
  - Sie verfälschten Ø-Zeit je Teil, Restlaufzeit und die Zahl der fertigen Läufe.
- **Programmende:** Fertig ist ein Lauf, der bis zuletzt im Programmlauf lief und dann „inaktiv“
  meldet. Die 5-%-Regel aus 1.11.0 entfällt, denn sie hat gestoppte und dann abgebrochene Läufe
  kurz vor dem Ende als fertig gezählt.
- **Satzvorlauf nach einer Störung:** Startet das Programm dort wieder, wo sein letzter Lauf
  endete, läuft dieser Lauf weiter.
  - Beispiel DMU 105: Störung „WZW Klappe“ bei Satz 91.049, danach zwei Satzvorläufe. Bisher
    ergab das drei Läufe, jetzt einen.
  - Ein anderer Start mitten im Programm gilt als Teillauf und zählt nicht in die Ø-Stückzeiten.
- **Palettentabellen** (`.P`) bekommen nie einen eigenen Lauf, auch wenn sie nur einen
  Palettenwechsel ausführen.
- **Einmalige Bereinigung** beim ersten Start nach dem Update. Für die schon erfassten Läufe gelten
  dieselben Regeln:
  - Läufe im Handbetrieb, unter MDI und von Palettentabellen werden verworfen. Die Zeit bleibt
    als Maschinenzeit erhalten.
  - Programmenden mit „inaktiv“ werden zu „fertig“, gestoppte und dann abgebrochene Läufe zu
    „unterbrochen“.
  - Fertige Läufe, die per Satzvorlauf mitten im Programm begannen, werden zu Teilläufen.
  - Das Log zeigt, wie viele Läufe geändert wurden.

## [1.11.0] – 2026-10-05

### Neu
- **Diagnose-Datei** für Fehlermeldungen: Konfiguration → Diagnose → „Diagnose-Datei herunterladen“.
  - Inhalt der ZIP-Datei:
    - Logs
    - Version und Einstellungen
    - Live-Status
    - ein **Mitschnitt** jeder Änderung der Steuerungsdaten seit dem Start der App
    - Läufe mit Programmstatus am Laufende
    - Zustandsabschnitte, Ereignisse und gelesene Programmdateien des Zeitraums
  - Zeitraum 1, 7 oder 30 Tage, auf Wunsch mit der ganzen Datenbank.
  - Die Datei enthält Maschinenadressen und Programmnamen, aber keine Passwörter.

### Behoben
- Läufe, die bis zum Programmende liefen, standen als „unterbrochen“ in den Programmläufen.
  - **Ursache:** Die Steuerung meldet nach dem Programmende gleich „inaktiv“ statt „beendet“
    (z. B. ohne M30).
  - **Jetzt:** Das zählt als fertig, wenn das Programm bis zuletzt lief oder zuletzt in seinen
    letzten 5 % Sätzen stand.
  - Ein Abbruch über NC-Stopp mitten im Programm bleibt „unterbrochen“.
  - Schon erfasste Läufe bleiben unverändert.

## [1.10.4] – 2026-10-05

### Behoben
- Palettentabellen (`.P`) als Hauptprogramm, z. B. `pal1sp.p` an der DMU 70: Die App las sie wie
  ein Klartext-Programm. Die Live-Karte zeigte deshalb „ruft auf: – (kein CALL PGM erkannt)“.
  - Jetzt liest die App die Programme aus der Spalte `NAME`, auch volle Pfade mit Leerzeichen
    (`TNC:\Programme\21 Motor\…\26-21053-01-01.h`). Zusätzlich erkennt sie jeden Dateinamen auf
    `.H`/`.I` in der Tabelle.
  - Damit ist eindeutig, was die Palettentabelle selbst aufruft (Auftragsprogramm, `DREH.H`,
    Palettenwechsel). Unterprogramme des Auftragsprogramms bleiben in dessen Lauf, auch wenn
    seine Datei nicht lesbar ist.
  - Schon gelesene Palettentabellen werden nach dem Update einmal neu eingelesen.
- Verbindungstest: „Hauptprogramm lesen“ meldet eine Palettentabelle ohne Satzanzahl nicht mehr
  als Fehler.

## [1.10.3] – 2026-10-05

### Behoben
- Palettenbetrieb: Der Auftragslauf lief über Reinigung und Palettenwechsel hinweg weiter, wenn die
  App die Aufrufe im Hauptprogramm nicht kannte.
  - **Ursachen:** Die Datei war nicht lesbar, enthielt keine erkennbare `CALL PGM`-Zeile, oder
    das Lesen ist einmal fehlgeschlagen. Ein zweiter Versuch kam erst beim nächsten Lauf, und der
    begann so nie.
  - **Jetzt:** Die App prüft zusätzlich die Datei des **Auftragsprogramms**. Ein Programm, das das
    Auftragsprogramm nicht selbst aufruft (z. B. `DREH.H`), beendet den Auftragslauf. Das gilt auch,
    wenn gar keine Datei lesbar ist. Ausnahme: Makros auf `PLC:`.
  - Nicht lesbare Programmdateien werden jede Minute erneut gelesen. Nach einer abgebrochenen
    Übertragung liest die App die Datei ganz neu, statt nur auf Änderungen zu prüfen.
  - Erkannt werden zusätzlich `SEL CYCLE` und Programmnamen in Anführungszeichen.
- Live-Karte: Unter dem Programm steht beim Palettenbetrieb, welche Programme das Hauptprogramm
  laut Datei aufruft, oder warum die Datei nicht gelesen werden konnte.

## [1.10.2] – 2026-10-05

### Behoben
- Palettenprogramme mit Zwischenprogramm, z. B. einer Reinigung zwischen den Auftragsprogrammen:
  - **Fehler:** Die Reinigung wurde dem Auftragsprogramm davor zugerechnet. Lief danach
    dasselbe Auftragsprogramm noch einmal, wurden beide Teile samt Reinigung zu einem einzigen Lauf.
  - **Jetzt:** Die App liest aus der Datei des Palettenprogramms, welche Programme es selbst
    aufruft (`CALL PGM`, `SEL PGM`, Zyklus 12).
    - Ruft das Palettenprogramm ein Programm ohne Auftragsnummer auf, endet der Lauf des
      Auftragsprogramms, und die Reinigung zählt zu keinem Auftrag.
    - Unterprogramme, die nur das Auftragsprogramm aufruft, bleiben in dessen Lauf.
- Verbindungstest: Neuer Schritt „Hauptprogramm lesen“, wenn das Hauptprogramm gerade ein
  anderes Programm aufruft, mit der Liste „ruft auf: …“.
- Datenbank-Schema 10: Schon gelesene Programmdateien werden nach dem Update einmal neu
  eingelesen.

## [1.10.1] – 2026-10-05

### Behoben
- Palettenprogramme auf der Automation: Ruft ein Oberprogramm ohne Auftragsnummer die
  Auftragsprogramme per `CALL PGM` auf, zählt jetzt das aufgerufene Programm.
  - Bisher wurden Lauf, Laufzeit und Werkzeugaufrufe dem Palettenprogramm zugeordnet, und beim
    eigentlichen Auftrag kam nichts an.
  - Lauf, Auftrag, Restlaufzeit und Werkzeugaufrufe gehören jetzt zum aufgerufenen
    Auftragsprogramm. Die Live-Karte zeigt „aufgerufen von …“.
  - Ruft das Auftragsprogramm selbst Unterprogramme auf, bleibt es beim Auftragsprogramm.
  - Kehrt die Steuerung ins Palettenprogramm zurück, ist der Lauf des aufgerufenen Programms
    „fertig“. Damit gibt es auch für diese Programme eine Restlaufzeit und eine Ø-Zeit je Teil.
  - Die Zeit im Palettenprogramm selbst (z. B. Palettenwechsel) bleibt Laufzeit der Maschine,
    zählt aber zu keinem Lauf und keinem Auftrag.
- Schon abgeschlossene Läufe der Palettenprogramme bleiben, wie sie sind. Sie werden nicht
  nachträglich auf die Aufträge umgebucht.

## [1.10.0] – 2026-10-02

### Geändert
- Neuer Name: **LD-Machine-Viewer** (bisher „LD Maschinenlaufzeit“). Geändert ist der Anzeigename:
  - Kopfzeile, Name auf dem Handy-Startbildschirm, Konsolenfenster
  - Desktop-Verknüpfung, Windows-Aufgabe für den Autostart
- Gleich bleiben Docker-Image, Unraid-Vorlage, appdata-Ordner, ZIP-Name und alle Daten.
- Portable Version: `autostart-einrichten.cmd` entfernt die alte Aufgabe und Firewall-Regel
  „LD Maschinenlaufzeit“ automatisch. `verknuepfung-erstellen.cmd` ersetzt die alte Verknüpfung.

## [1.9.0] – 2026-10-02

### Neu
- Aufrufzähler in der Werkzeugauswertung: In jeder Zeile steht, wie oft das Werkzeug in die
  Spindel gewechselt wurde, z. B. „212× aufgerufen“.
  - Gezählt wird jeder Wechsel auf das Werkzeug, im Programm wie im Handbetrieb, je Maschine
    getrennt und seit Beginn der Erfassung. Zurücksetzen ändert daran nichts.
  - Sortierung „Meiste Aufrufe“: zeigt oben die Werkzeuge, die am häufigsten gebraucht werden.
  - Neue Kachel „Meist aufgerufen“ und Spalte „Aufrufe“ im CSV-Export (letzte Spalte).
- Werkzeugplätze je Maschine (Konfiguration → Bearbeiten, z. B. 30 oder 60): Die Werkzeugauswertung
  markiert so viele meistgebrauchte Werkzeuge mit „Top 30 · Platz 3“. Bei „Meiste Aufrufe“ zeigt
  eine Linie, wo das Magazin endet.
- Auftragsversionen: Programme wie `26-21053V1-01-01` und `26-21053V2-01-01` werden als eigene
  Aufträge `21053V1` und `21053V2` erkannt. Bisher wurden sie keinem Auftrag zugeordnet.
  Schon erfasste Läufe solcher Programme werden beim Update nachträglich zugeordnet.
- Live-Karte: Poti-Stellung für Vorschub und Spindel als zwei Balken mit Prozentzahl.
  - Skala 0–150 %, ein Strich markiert 100 %.
  - Farbe je Stellung: unter 50 % rot, unter 100 % gelb, 100–120 % grün, über 120 % orange.
  - Der Eilgang (FMAX) steht weiter als Kennzahl.
  - Die bisher gespeicherten Werkzeugwechsel werden beim Update einmalig nachgetragen, die Zahlen
    starten also nicht bei 0.

## [1.8.1] – 2026-10-02

### Behoben
- Auftragsbild am Android-Handy: Es ließ sich nur ein Bild aus der Galerie wählen, die Kamera
  ging nicht auf. Am Handy gibt es jetzt zwei Buttons: „Foto aufnehmen“ öffnet direkt die
  Kamera, „Aus Galerie“ die Fotoauswahl. Am PC bleibt es bei „Bild hinzufügen“.

## [1.8.0] – 2026-10-02

### Neu
- Ein Bild je Auftrag (fertiges Bauteil):
  - Im Auftragsdetail „Bild hinzufügen“, „Bild ersetzen“ und „Bild entfernen“. Am Handy bietet
    der Browser Kamera oder Galerie an.
  - Der Browser verkleinert das Foto vor dem Hochladen auf höchstens 1280 px (ca. 150–250 KB)
    und erzeugt ein Vorschaubild mit 256 px (ca. 10–20 KB).
  - Handyfotos erscheinen richtig herum. Die Kameradaten (EXIF, auch GPS) werden entfernt.
  - Das Vorschaubild steht in der Auftragsliste und klein auf der Live-Karte, solange der Auftrag
    an der Maschine angewählt ist.
  - Die Bilder liegen als Dateien im Datenordner unter `images/orders/`, nicht in der Datenbank.
    600 Aufträge mit Bild brauchen etwa 100–150 MB. Zur Sicherung den ganzen Datenordner sichern.

### Geändert
- Maschinenbilder nutzen dieselbe Verkleinerung. Handyfotos werden dabei ausdrücklich nach der
  Ausrichtung der Kamera gedreht.

## [1.7.0] – 2026-09-28

### Geändert
- Live-Ansicht überarbeitet:
  - Größere Maschinenkarten mit großem Maschinenbild (bzw. Kürzel ohne Bild).
  - Der Zustand steht als großer farbiger Balken mit Symbol neben dem Bild, zum Beispiel
    „▶ Läuft · 1 min seit 15:42 Uhr“.
  - Darunter aufgeräumt: Programm mit Auftrag und Laufdauer, Fortschritt und Restlaufzeit,
    Kennzahlen, Tagesverlauf.
  - Auf dem Handy steht das Bild klein neben dem Namen, der Statusbalken geht über die volle Breite.

### Behoben
- Bei stehender Maschine (z. B. „Bereit“) stand auf der Live-Karte das Wort „null“.

## [1.6.3] – 2026-09-28

### Neu
- Technischer Schreibschutz für alle Verbindungen zur Steuerung. Jeder Befehl wird vor dem Senden
  gegen eine Liste reiner Lesebefehle geprüft. Alles andere wird blockiert, bevor es den Rechner
  verlässt, zum Beispiel Dateien senden, löschen, umbenennen oder kopieren, Ordner anlegen,
  Maschinenparameter oder PLC schreiben, Tasten senden, die Tastatur sperren oder die Steuerung
  zurücksetzen. Lässt sich der Schutz nicht einrichten, baut die App keine Verbindung auf.
  Die App war schon vorher rein lesend; der Schutz sichert das zusätzlich technisch ab.

## [1.6.2] – 2026-09-28

### Neu
- Werkzeugdaten beim Anlegen und Bearbeiten: Hersteller, Artikelnummer, Durchmesser und Radius (mm).
  Sie stehen in der Werkzeugliste, lassen sich suchen und sind im CSV-Export enthalten.
- Herstellerliste im Tab Konfiguration („Werkzeughersteller“: hinzufügen, umbenennen, entfernen).
  Im Werkzeug-Dialog wählst du den Hersteller per Dropdown aus der Liste.
- Einstellbare Vorwarnzeit je Werkzeug („Vorwarnung bei“, z. B. 80 h bei 100 h Maximallaufzeit).
  Der Balken zeigt die Stelle mit einem Strich. Neue Werkzeuge bekommen 100 h mit Vorwarnung bei
  80 h.

### Geändert
- Datenbank-Schema 7. Das Update läuft beim Start automatisch. Werkzeuge ohne eingetragene
  Vorwarnzeit warnen wie bisher bei 90 % der Maximallaufzeit.

## [1.6.0] – 2026-09-28

### Neu
- Eigenes App-Symbol im Browser-Tab, bei Lesezeichen und oben neben dem Namen.
- Die Oberfläche lässt sich auf Handy und Tablet mit dem App-Symbol auf den Startbildschirm legen.
- Symbol im Unraid-Reiter DOCKER (über die Vorlage oder das Feld „Icon URL“).
- Portable Version: `verknuepfung-erstellen.cmd` legt die Verknüpfung „LD Maschinenlaufzeit“ mit
  Symbol auf dem Desktop und im Startmenü an. Ein Klick öffnet die Oberfläche und startet die App
  vorher, falls sie nicht läuft.

### Geändert
- `start.cmd` öffnet nur den Browser, wenn die App schon läuft (z. B. über den Autostart). Das
  Konsolenfenster bleibt dann nicht mehr mit einer Meldung stehen.

## [1.5.0] – 2026-09-28

### Neu
- Jedes neu angelegte Werkzeug bekommt automatisch eine Maximallaufzeit von 100 h. Das gilt für
  automatisch angelegte Werkzeuge und beim Anlegen von Hand (Feld mit 100 vorbelegt). Das Limit
  lässt sich je Werkzeug unter Bearbeiten ändern oder leeren. Bereits angelegte Werkzeuge behalten
  ihr bisheriges Limit.

## [1.4.0] – 2026-09-28

### Neu
- Werkzeugnamen aus der Werkzeugtabelle `TOOL.T` der Steuerung (Spalte NAME). Die App liest die
  Tabelle nur lesend nach dem Start und prüft dann alle 10 Minuten, ob sie sich geändert hat.
  Taucht ein Werkzeug ohne bekannten Namen auf, prüft sie schon nach einer Minute.
- Die Live-Karte zeigt den Werkzeugnamen.
- Der Verbindungstest hat einen neuen Schritt „Werkzeugtabelle lesen“.

### Geändert
- Die Simulation verhält sich wie die echte Steuerung: Die Spindelabfrage liefert nur die Nummer,
  die Namen kommen aus einer simulierten Werkzeugtabelle.

## [1.3.1] – 2026-09-28

### Geändert
- Werkzeugnummern gehen bis T1000 (bisher T600).
- Der Werkzeugname wird nur noch angezeigt, wenn es einen gibt. Die Steuerung liefert über die
  Abfrage „Werkzeug in der Spindel“ nur die Nummer, keinen Namen. Die Namen in der Simulation sind
  erfunden, eigene Bezeichnungen gehören in die Notiz.

## [1.3.0] – 2026-09-28

### Neu
- Tab „Werkzeugauswertung“. Er zeigt die Einsatzzeit je Werkzeug (T1–T600), getrennt je Maschine.
  Gezählt wird die Zeit, in der ein Programm läuft und das Werkzeug in der Spindel ist. Ein Werkzeug
  wird automatisch angelegt, sobald es zum ersten Mal in der Spindel auftaucht. Man kann es auch von
  Hand anlegen, um das Limit schon vorher einzutragen.
- Maximallaufzeit je Werkzeug in Stunden. Der Balken zeigt, wie viel davon verbraucht ist. Ab 90 %
  erscheint eine Vorwarnung, ab 100 % die Meldung „Über Limit“ in Rot, auch als Zahl am Reiter und
  auf der Live-Karte, solange das Werkzeug in der Spindel ist.
- Knopf „Zurücksetzen“ für ein neu eingespanntes Werkzeug. Die Einsatzzeit beginnt wieder bei 0,
  der alte Stand bleibt als Standzeit in der Historie (mit Ø Standzeit).
- Die Live-Karte zeigt beim Werkzeug die bisherige Einsatzzeit.
- CSV-Export der Werkzeugliste.

### Geändert
- Datenbank-Schema 6 (neue Tabellen für Werkzeuge). Das Update läuft beim Start automatisch.
- Die Simulation nutzt mehr Werkzeuge aus dem Bereich 1–600.

## [1.2.0] – 2026-09-28

### Neu
- Versionsnummer für den Softwarestand. Sie steht auf jeder Seite oben neben dem Namen, im Tab
  Konfiguration zusammen mit der Build-Kennung (Datum und Commit) und diesem Änderungsprotokoll.
- Jede Version gibt es als eigenes Docker-Image (z. B. `ghcr.io/bademeister89/ld-maschinenlaufzeit:1.2.0`).
  Damit lässt sich auf Unraid eine Version festhalten oder zu einer älteren zurückkehren.

### Behoben
- Nach einem Update zeigte der Browser teils noch alte Seiten aus seinem Zwischenspeicher. Zum
  Beispiel fehlte in der Auswertung der Reiter „Aufträge“. Seiten und Skripte werden jetzt bei
  jedem Aufruf auf Änderungen geprüft.

## [1.1.0] – 2026-09-28

### Neu
- Tab „Aufträge“. Programme nach dem Schema `JJ-AUFTRAG-AUFSPANNUNG-PROGRAMM`
  (z. B. `26-21055-01-01`) werden automatisch einem Auftrag zugeordnet. Ein neuer Auftrag wird
  angelegt, sobald sein erstes Programm an einer Maschine auftaucht.
- Auftragsdetail mit Aufspannungen und Programmen, Ø Bearbeitungszeit je Teil, Laufzeit je Tag,
  allen Läufen, CSV-Export, Bezeichnung sowie Abschließen und Wieder öffnen.
- Die Live-Karte zeigt Auftrag, Aufspannung und Programm mit Link zum Auftrag.
- Die Simulation fährt Aufträge nach dem neuen Namensschema.
- Build-Kennung im Tab Konfiguration.

### Geändert
- Datenbank-Schema 5. Vorhandene Daten werden beim ersten Start automatisch den Aufträgen zugeordnet.

## [1.0.0] – 2026-09-27

### Neu
- Erfassung von Heidenhain-Steuerungen (iTNC 530) über LSV2 mit DNC-Login (Option 18), nur lesend.
- Live-Ansicht je Maschine: Zustand, Programm, Satznummer, Laufzeit, Restlaufzeit, Werkzeug, Override.
- Auswertung: Zeiten je Zustand, Tag und Programm, Auslastung, Zeitleiste, CSV-Export.
- Tab Konfiguration: Maschinen mit IP, Name, Bild, Notiz und Reihenfolge anlegen, dazu ein
  Verbindungstest.
- Prüfadresse am Standort: Fällt die Verbindung zum Standort aus (z. B. VPN), wird die Zeit als
  „Keine Daten“ gebucht und nicht als „Offline“.
- Betrieb als portable Windows-Version oder als Docker-Container (Unraid).
