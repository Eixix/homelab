# go2rtc und Haustür

go2rtc bündelt die Kamerastreams. Der Build verwendet einen [festen Commit mit UniFi-Talkback](https://github.com/AlexxIT/go2rtc/tree/d9f8b7ab499831d312135a34bd5ed6d03cd776dc/internal/unifi). Die zusätzliche Konfiguration ergänzt die vorhandene `data/go2rtc/go2rtc.yaml` beim Start. Die echte Türklingel erhält den eigenen Stream `unifi_doorbell`. Die Kamera unter `doorbell` bleibt erhalten. Für die lokale Station `VITE_GO2RTC_STREAM=unifi_doorbell` setzen.

## Gegensprechen aktivieren

In der lokalen `.env` die folgenden Werte setzen. Die Türklingel muss Opus über RTP für Talkback unterstützen. In Protect bei der Türklingel unter Einstellungen → Share Livestream die sichere RTSPS-Ausgabe mit Audio aktivieren. Für den lokalen Test reicht der RTSPS-Link. Den Alias vertraulich behandeln.

| Variable | Wert |
| --- | --- |
| GO2RTC_DOORBELL_CONFIG | /etc/go2rtc/doorbell.yaml |
| DOORBELL_PROTECT_HOST | IP des Protect-Controllers |
| DOORBELL_RTSP_ALIAS | Alias aus der RTSPS-Adresse nach dem letzten Schrägstrich, ohne Query |
| DOORBELL_CAMERA_ID | Kamera-ID aus Protect |
| UNIFI_API_KEY | Schlüssel der Protect-Integrations-API |

Als Administrator am lokalen UniFi-OS-Portal anmelden und in **Protect → Integrations** einen Schlüssel erstellen. Direktaufruf über `https://<DOORBELL_PROTECT_HOST>/protect/integrations/`. Den Schlüssel in der lokalen `.env` unter `UNIFI_API_KEY` eintragen. [Anleitung von Home Assistant](https://www.home-assistant.io/integrations/unifiprotect/#create-an-api-key)

Für WebRTC muss der Browser einen ICE-Kandidaten erreichen können. Ohne direkte Verbindung ist ein TURN-Relay erforderlich. Der Stack veröffentlicht dafür keinen LAN-Port. Die API und RTSP sind am Host nur über Loopback erreichbar. Die Station verwendet weiterhin den internen HTTPS-Zugang über Traefik. Im Chromium-Profil der Station Mikrofonzugriff für `http://127.0.0.1:4173` erlauben.

## Home Assistant Companion App

1. [WebRTC Camera](https://github.com/AlexxIT/WebRTC#configuration) über HACS installieren und Home Assistant neu starten.
2. Unter Geräte & Dienste die Integration WebRTC Camera mit dem vorhandenen Server `http://127.0.0.1:1984/` einrichten. Home Assistant läuft im Host-Netz.
3. Im Dashboard eine manuelle Karte mit dem Inhalt von [doorbell-card.yaml](../../config/homeassistant/doorbell-card.yaml) anlegen.
4. Die App über vertrauenswürdiges HTTPS öffnen, Mikrofonzugriff erlauben und mit Assist testen. In der Karte zwischen **Hören** und **Sprechen** wechseln. Danach wieder **Hören** wählen.

Station und App können gleichzeitig verbunden sein. go2rtc leitet jeweils ein Mikrofon weiter und gibt den Lautsprecher nach 300 ms Stille für das nächste frei. Zum Test beide Geräte verbinden, abwechselnd sprechen und die Wiedergabe an beiden prüfen.

## Optionaler Anruf über Asterisk

Die [SIP-Bridge](https://github.com/Fusseldieb/unifiprotect-sip-bridge) verwendet den vorhandenen RTSP-Audiostream und öffnet für den Rückweg eine eigene Protect-Sitzung. Bei einem Anruf die Mikrofone an Station und App schließen. Für parallele SIP- und WebRTC-Gespräche muss die Kamera mehrere Protect-Sitzungen unterstützen.

Zusätzlich in der lokalen `.env` setzen

- `ASTERISK_MODE=vodafone` mit registriertem Hauptanschluss. Die Bridge verwendet `ASTERISK_TOBIAS_NUMBER` und `ASTERISK_SIP_DOMAIN` wie das Telefonmenü.
- `DOORBELL_PROTECT_BASE` als HTTPS-Adresse des Controllers ohne abschließenden Schrägstrich.
- `DOORBELL_ARI_PASSWORD` und `DOORBELL_WEBHOOK_TOKEN` jeweils separat mit `openssl rand -hex 32` erzeugen. Das ARI-Passwort aktiviert die lokale API auf 127.0.0.1:8088.

Für den bereits vorhandenen Stream `real_doorbell_test` die Variable `DOORBELL_RTSP_AUDIO` auf `rtsp://<go2rtc-IP>:8554/real_doorbell_test?audio` setzen. Die Bridge läuft im Host-Netz. Wenn go2rtc den RTSP-Port nur im Docker-Netz anbietet, die aktuelle Container-IP mit `docker inspect --format '{{(index .NetworkSettings.Networks "internal_network").IPAddress}}' go2rtc` ermitteln. Nach einem Austausch des Containers die Adresse erneut prüfen.

Die Bridge verwendet das Compose-Profil `doorbell`. Der manuelle GitHub-Deploy mit `go2rtc asterisk doorbell-sip doorbell-webhook` startet die vier Dienste. Der Webhook ist nur über den internen Traefik-Router erreichbar. Der Gateway-Container kommuniziert mit der SIP-Bridge über einen Unix-Socket. Für die lokale Inbetriebnahme im Projektverzeichnis

```sh
docker compose --env-file .env --profile doorbell config --quiet
docker compose --env-file .env --profile doorbell up -d --build go2rtc asterisk doorbell-sip doorbell-webhook
```

Im Protect Alarm Manager für die Türklingel **Doorbell Ring** auswählen und einen GET-Webhook auf `https://doorbell.home/doorbell/ring` mit Header `X-Token` und dem Webhook-Token einrichten. Ein Klingeltest sollte nach 3,5 Sekunden das konfigurierte Telefon anrufen. Gespräch in beide Richtungen prüfen und auflegen.
