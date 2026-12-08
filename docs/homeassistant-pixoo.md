# Wohnzimmer-Pixoo

Die Pixoo-Anbindung wurde am 25.11.2026 nach einem Geräte-Firmwareupdate auf eine gemeinsame HASS-Warteschlange umgestellt. Zuvor startete das Gerät bei parallelen Zugriffen wiederholt neu. Die ursprüngliche Konfiguration war syntaktisch gültig; HTTP-Erfolgscodes allein belegten aber keine sichtbare Ausgabe. Nach der Umstellung hat der Nutzer die Uhr-/Wetterseite auf dem Display bestätigt.

Die bereits installierte Integration ist `divoom_pixoo` 1.24.0. Zugangsdaten bleiben außerhalb des öffentlichen Repositorys. Compose/rsync installiert diese YAML-Dateien nicht automatisch in HASS.

## Zugriff und Seitenwechsel

**Beide internen Zugriffsquellen bleiben abgeschaltet:**

- In den Integrationsoptionen steht `pages_data: []`. Der native Seitentimer läuft damit nicht.
- Für den Konfigurationseintrag ist `pref_disable_polling: true` gesetzt. Damit entfällt das regelmäßige Licht-Polling.

Strom-/Helligkeitsänderungen, Seitenwechsel und Meldungen laufen ausschließlich über `script.pixoo_display_controller` mit `mode: queued`. Ein Dienstaufruf wird abgewartet, bevor der nächste beginnt. Nach dem Einschalten bzw. Helligkeitswechsel und nach einer normalen Bildübertragung gibt es zusätzlich zwei Sekunden Pause. Eine Zustandsabfrage bei nicht verfügbarem Licht erfolgt ebenfalls innerhalb dieser Warteschlange.

`pixoo_serial_rotation` fordert alle 30 Sekunden einen Seitenwechsel an. Es führt selbst keinen Gerätezugriff aus. Die normale Auswahl ergibt sich aus dem aktuellen 30-Sekunden-Zeitfenster und der Liste aktivierter Seiten. Optionale Seiten werden vor der Auswahl nach Verfügbarkeit gefiltert. Ein manueller `page_index` erlaubt einen gezielten Test der aktuell verfügbaren Seiten; `-1` verwendet die automatische Auswahl.

`pages.yaml` dokumentiert die Seitenvorlagen. Die live verwendete Kopie steht in `scripts.yaml` unter `pixoo_display_controller.sequence` in der Variablen `display_pages`; Änderungen an Seiten in beiden Dateien nachziehen. Die `duration`-Angaben der Vorlagen steuern nicht mehr den Takt: Den bestimmt ausschließlich die HASS-Automation mit 30 Sekunden.

Manuelle Aufrufe von Pixoo-Diensten, manuelle Änderungen der Pixoo-Lichtentität oder gleichzeitige Steuerung durch die Divoom-App umgehen diese Warteschlange. Andere Automationen deshalb über die unten beschriebenen Skripte anbinden. Die bestehende circadiane Lichtautomation wurde geprüft: Ihre Lichtliste enthält das Pixoo nicht.

## Anzeigen

Die Herstellerlayouts und Aktionen stammen aus der [Dokumentation der Integration, Version 1.24.0](https://github.com/gickowtf/pixoo-homeassistant/tree/1.24.0).

- Fertige Divoom-Wetteruhr **Weather ONE**, Clock-ID `182`, statt der selbst gezeichneten Wetteruhr. Die Uhr und deren Wetterdaten werden vom Gerät/Divoom verwaltet.
- Eigene farbige **POWER UP!**-Energieseite mit vier gelben, grünen, blauen und pinken Kacheln und Pixelmotiven für Sonne, Akku, Haus und Netz. Leistungen sind **kW**, Speicherstand ist Prozent. Bei Einspeisung steht `RAUS` statt `NETZ`; die Netzleistung wird als Betrag gezeigt. Nur bei numerischen Messwerten aktiv.
- Divoom **Cloud-/Hot-Rotation**, über `page_type: clock`, `id: 57`, statt der eigenen Playlist in Kanal 1. Dazu die fertige Uhr **Plush tiger and rainbow-64**, Clock-ID `934`. Die passende Cloud-/Hot-ID ist im [Integrationsprojekt bestätigt](https://github.com/gickowtf/pixoo-homeassistant/issues/164).
- Herstellerseite `progress_bar`: Hausakku, laufende Waschmaschine/Spüler/Backofen, Autoakku und Reichweite ausschließlich beim Laden (MG-Ladestatus `Charging` oder lokale Wattpilot-Ladeleistung über 100 W). Die Hintergrundfarben sind Grün, Pink, Blau, Orange und Violett mit kräftig kontrastierenden Balken. Nicht verfügbare Fortschritte werden ausgelassen.
- Farbiger Abfuhrhinweis mit Pixel-Mülltonne, wenn der nächste Termin innerhalb von 24 Stunden liegt.

## Strom und Anwesenheit

Bei eingeschaltetem Display gelten normalerweise **100 % Helligkeit**. Während `switch.wohnzimmer_filmeabend` eingeschaltet ist, wird es über dieselbe Warteschlange auf **10 %** gedimmt. Änderungen des Filmeabend-Schalters lösen die Leistungsprüfung direkt aus.

Bei sicher erkannter Abwesenheit beider Bewohner bleibt das Pixoo aus. Nachts (`sun.sun` unter dem Horizont) darf es nur leuchten, wenn mindestens eines dieser Lichter an ist:

- `light.licht_wohnzimmer`
- `light.licht_wohnzimmer_ambient`
- `light.hangeleuchte_esszimmer`
- `light.deckenlicht_kuche`

Tobias und Annika verwenden ausschließlich ihre aktuellen **UniFi-WLAN-Handytracker**. Veraltete Zuordnungen wurden ersetzt und Annikas aktueller S24-Tracker aktiviert. GPS ist nicht erforderlich. Beide Personen wurden anschließend live als `home` erkannt. Die Abwesenheitserkennung unterliegt der UniFi-Abmeldeverzögerung; bei einer neuen zufälligen WLAN-Adresse kann eine neue Tracker-Zuordnung nötig sein.

`unknown`/`unavailable` gilt als ungeklärte Anwesenheit. Erst wenn beide Personen einen gültigen anderen Zustand als `home` haben, wird Abwesenheit angenommen. `zone.home = 0` wird dafür nicht verwendet.

Die Leistungsregel fordert bei HASS-Start, relevanten Licht-/Personen-/Sonnenänderungen und alle fünf Minuten eine Prüfung über die gemeinsame Warteschlange an. Seitenwechsel prüfen dieselben Bedingungen. Unveränderter Einschaltzustand bzw. unveränderte Helligkeit lösen keine weiteren Lichtbefehle aus. Manuelles Ausschalten kann bei der nächsten Regelprüfung wieder aufgehoben werden.

## Benachrichtigungen

Andere Automationen rufen das öffentliche Skript auf:

```yaml
action: script.pixoo_benachrichtigung
data:
  title: HAUS
  message: Die Waesche ist fertig!
```

Das Skript delegiert in die gemeinsame Display-Warteschlange. Eine Meldung bleibt 18 Sekunden auf einer blau/violett/gelben Seite mit Pixelglocke stehen, anschließend folgt eine normale Seite. Währenddessen beginnen keine anderen von uns eingerichteten Pixoo-Zugriffe. Ausgeschaltetes Display, Abwesenheit und die Nachtregel werden respektiert. Maximale Warteschlangenlänge: zehn Aufträge.

`pixoo_forward_notifications` spiegelt bestehende Aufrufe von `notify.mobile_app_*`, `notify.send_message` und `persistent_notification.create`. Titel/Nachricht mit `update`, `firmware`, `aktualisier` oder `neue version` werden verworfen. Zusätzlich werden „Lüften lohnt sich …“ und reguläre Lüfter-/Lüftungsstatusmeldungen anhand ihres Titels bzw. Nachrichtenanfangs aus der Pixoo-Spiegelung ausgeschlossen. Die ursprünglichen Handybenachrichtigungen bleiben erhalten. Die zweisekündige Sperre unterdrückt doppelte Zustellungen an mehrere Handys; verschiedene Meldungen im selben Zeitfenster können ebenfalls entfallen. Lange Texte werden auf die 64×64-Anzeige gekürzt. Handybenachrichtigungen bleiben erhalten.

`pixoo_appliance_finished` meldet den Wechsel `run` → `finished` für Spüler und Backofen. Die vorhandene Waschmaschinenmeldung wird gespiegelt.

## Pflege und Rücknahme

Vier Automationen und zwei Skripte tragen das Präfix `Pixoo:`. Nach Änderungen in HASS auch die YAML-Dateien nachziehen. Bei erneuten Neustarts die Integration deaktivieren und zunächst ohne Gerätezugriffe beobachten. Nicht gleichzeitig native Seitenrotation oder Polling wieder aktivieren.

Die ignorierten lokalen Backups unter `backups/pixoo-before-2026-11-25/` enthalten frühere Pixoo-Optionen und Personenzuordnungen. `serial-migration/` enthält das vorherige Benachrichtigungsskript. Diese Dateien sind nicht Bestandteil des öffentlichen Repositorys.

## Verifikation

- Live-HASS-Konfigurationsprüfung und lokale Compose-Validierung erfolgreich.
- Uhr-/Wetterseite wurde vom Nutzer sichtbar bestätigt.
- Alle eigenen Geräteaktionen sind auf das gemeinsame Controller-Skript beschränkt; automatische Lichtabfragen und nativer Seitentimer sind abgeschaltet.
- Die Nacht-/Anwesenheitsbedingung wurde zuvor mit sieben Beispielszenarien geprüft; der Benachrichtigungsfilter mit normaler Meldung und Update-/Steuerungsmeldungen.
- WLAN-Anwesenheit beider Personen wurde live bestätigt. Physisches Verlassen des Hauses wurde nicht simuliert.
- Die frühere erfolgreiche API-Annahme von Seiten vor der Crashdiagnose ist ausdrücklich kein Nachweis einer sichtbaren Anzeige oder langfristiger Stabilität.

Die farbigen eigenen Seiten wurden lokal mit den Pixel-Schriftdefinitionen der Integration bei 64×64 Pixeln geprüft. Die Energieseite enthält keine schwarzen Hintergrundpixel. Beim vorangegangenen Stabilitätstest liefen mehrere automatische Seitenwechsel und eingereihte Meldungen ohne neue Controllerfehler; UniFi meldete während der 90-sekündigen Beobachtung keinen neuen WLAN-Abbruch. Das ist ein kurzer Funktionstest, kein Langzeitnachweis.

Nach dem Designwechsel wurden die native Wetteruhr und die farbige Energieseite ueber den Controller ohne Ausfuehrungsfehler gesendet. Die automatische Rotation ist aktiv; die Lichtentitaet meldet Helligkeit 255/255. UniFi zeigte weiterhin keinen neuen Abmeldezeitpunkt.

Am 26.11.2026 wurde die Wetteruhr auf Clock-ID 182 umgestellt und die Autoseite auf aktives Laden beschränkt. Lüftungs-/Lüfterstatusmeldungen werden aus der Pixoo-Spiegelung herausgefiltert. Lade-/Leerlaufbedingungen und sechs Benachrichtigungsbeispiele wurden auf der Live-Instanz geprüft. Bei der Übernahme war das Auto nicht am Laden und die Autoseite korrekt deaktiviert; Wetteruhr-Aufruf und Konfigurationsprüfung liefen ohne Fehler durch.
