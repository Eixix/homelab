# Wohnzimmer-Filmeabend

Am 26.11.2026 live eingerichtet. Der KNX-Schalter `switch.wohnzimmer_filmeabend` steuert das Wohnzimmer und schaltet zusätzlich die Flurverlängerung aus; Esszimmer und Küche werden von der neuen Regel nicht geschaltet. Die YAML-Dateien unter `apps/homeassistant/filmeabend/` dokumentieren die Live-Konfiguration. Compose/rsync installiert sie nicht automatisch in HASS.

## Einschalten

Die Automation `Wohnzimmer: Filmeabend ueber KNX` speichert zunächst den bisherigen Zustand der beiden Wohnzimmerleuchten, der Flurverlängerung und der Bewegungsmeldersperre in `input_text.wohnzimmer_filmeabend_lichtzustand`. Erst danach:

- Bewegungsmelder sperren.
- `light.licht_wohnzimmer` und `light.deckenlicht_flurverlangerung` ausschalten.
- `light.licht_wohnzimmer_ambient` auf 10 % dimmen und seine bisherige Farbe beibehalten. War es vorher aus, wird die bereits gewählte Zufalls-Abendfarbe aus `input_number.ambient_evening_hue` verwendet. Eine pauschale warme Farbe wird nicht mehr gesetzt; geringe KNX-Rundungsabweichungen sind normal.
- Das Pixoo über dessen eigene serielle Warteschlange auf 10 % setzen, sofern die bestehenden Anwesenheits-/Nachtbedingungen das Display erlauben.

Die Circadian-Automation filtert während des Filmeabends beide Wohnzimmerleuchten und die Flurverlängerung aus ihren Zielen. Die übrigen Räume bleiben in der Kurve. Auch die normale Ambient-Abendfarbe darf den Filmzustand nicht überschreiben: Die Einschalt-/KNX-Szenenautomation prüft die Sperre vor und nach ihrer viersekündigen Wartezeit. Die tägliche Abendfarbwahl läuft weiter, ihr Lichtbefehl wird während des Filmeabends jedoch ausgelassen.

## Ausschalten

Die Automation stellt vorherige Ein-/Aus-Zustände, Helligkeit, Hauptlicht-Farbtemperatur, Ambient-RGBW-Farbe, Flurverlängerungshelligkeit und Bewegungsmeldersperre wieder her. Eine bereits vorher aktive Bewegungsmeldersperre bleibt aktiv; sie wird nicht pauschal aufgehoben.

Erst nach erfolgreicher Wiederherstellung wird der gespeicherte Zustand geleert. Dieses Ereignis stößt die normale Circadian-Regelung wieder an. Wieder eingeschaltete Leuchten folgen damit der zum Ende des Films aktuellen Kurve. Das Pixoo kehrt bei zulässigem Einschaltzustand auf 100 % zurück; bei Abwesenheit bzw. nachts ohne Raumlicht bleibt es aus.

Der Snapshot ist ein persistenter Texthelfer ohne konfigurierten Initialwert. Er übersteht HASS-Neustarts. Bei HASS-Start und wieder verfügbaren Leuchten bzw. Sperrstatus gleicht die Automation den aktuellen KNX-Schalterzustand ab. Solange der Schalter unbekannt ist, bleibt ein vorhandener Snapshot erhalten. Die Wiederherstellungssperre verhindert, dass normale Lichtautomationen dazwischenfunken. Ist ein notwendiger vorheriger Zustand beim Start unbekannt, wird kein unvollständiger Snapshot erstellt.

## KNX-Adressen

| Entität | Schreiben | Status |
| --- | --- | --- |
| `switch.wohnzimmer_filmeabend` | `4/0/1` | `4/0/2` |
| `switch.wohnzimmer_bewegungsmelder_decke_wohnzimmer` | `1/0/2` | `1/0/3` |
| `binary_sensor.bewegungsmelder_decke_wohnzimmer` | – | `1/7/5` |

Die Bewegungsmeldersperre war bereits korrekt als eigener KNX-Schalter eingebunden (`invert: false`). Es wurde keine zweite Sperrentität angelegt. Der Bewegungssensor selbst ist eine separate Binärsensor-Entität.

## Entfernte Fernseheinrichtung

Auf ausdrücklichen Wunsch wurden sowohl die alte Automation `Fernsehen` (ID `1774457818525`) als auch die Szene `scene.fernsehen` (ID `1774457299350`) entfernt. Die alte Szene hatte auch Esszimmer und Küche einbezogen.

Originalkonfigurationen, Szene und Zustände vor den Tests liegen ausschließlich im ignorierten lokalen Verzeichnis `backups/filmeabend-before-2026-11-26/`. Zugangsdaten gehören nicht in dieses öffentliche Repository.

## Dateien und Prüfung

- `apps/homeassistant/filmeabend/automations.yaml`: Filmeabend, angepasste Circadian-Automation sowie beide betroffenen Ambient-Automationen.
- `apps/homeassistant/filmeabend/helper.yaml`: Felder für die Erstellung des persistenten Texthelfers über die HASS-Helferverwaltung/API; kein direktes `configuration.yaml`-Include.
- `apps/homeassistant/pixoo/`: weiterhin einzige Warteschlange für alle von uns verwalteten Pixoo-Zugriffe; der Filmeabend-Schalter ist zusätzlicher Auslöser und setzt den Helligkeits-Sollwert auf 10 statt 100 %.

Die Ausnahmen wurden für Filmeabend an/aus und laufende Wiederherstellung im Live-Template-Renderer geprüft. Der Snapshot bleibt mit Licht- und Sperrzustand deutlich unter der 255-Zeichen-Grenze des Texthelfers. Ein echter Ein-/Aus-Test bestätigte Lichtumschaltung, anhaltende Ambient-Dimmung, Ausschluss aus Circadian sowie Wiederherstellung von Licht- und Sperrzuständen. Das Hardwareverhalten toleriert dabei übliche KNX-Farbrundung. Ein Neustart des gesamten HASS zur Prüfung wurde nicht durchgeführt.

Der abschließende kombinierte Live-Test bestätigte zusätzlich Pixoo-Helligkeit 10 % bei eingeschaltetem Filmeabend und 100 % nach dessen Ende. Alle geprüften Filmeabend-Ausführungsspuren endeten ohne Fehler. Abschließend ist der Filmeabend-Schalter aus, der Snapshot leer und die zuvor bereits aktive Bewegungsmeldersperre wieder aktiv. Die alte Fernsehszene und -Automation sind nicht mehr als HASS-Entitäten vorhanden. HASS-Konfigurationsprüfung und Compose-Validierung waren erfolgreich.

Die anschließende Anpassung erhält die bisherige Ambientfarbe bei 10 % und schaltet zusätzlich die Flurverlängerung aus. Auch deren Zustand und Helligkeit werden gespeichert und wiederhergestellt; währenddessen wird sie von Circadian ausgenommen. Der erneute Ein-/Aus-Test bestätigte Farbtonerhalt (ca. 1,65 Grad KNX-Rundung beim Dimmen), ausgeschaltete Flurverlängerung und Wiederherstellung. Die Flur-Bewegungsautomation schaltet nur die Area `flur`; die Flurverlängerung gehört zur Area `wohnzimmer` und wird davon nicht eingeschaltet.
