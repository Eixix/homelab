# Klingel-Webhook

Der Webhook ist optional. Der [Ereignisdienst](doorbell-sip.md) empfängt das Klingeln direkt. Wähle im Protect Alarm Manager **Doorbell Ring** für die G4 Doorbell Pro PoE. Verwende einen GET-Webhook mit der URL `https://doorbell.home/doorbell/ring` und dem Header `X-Token`. Der Wert stammt aus `DOORBELL_WEBHOOK_TOKEN`.

Traefik nimmt die Anfrage im Heimnetz entgegen. Der Gateway leitet sie über einen Unix-Socket an die [SIP-Bridge](doorbell-sip.md) weiter.

## Fehlersuche

| Beobachtung | Prüfung |
| --- | --- |
| Protect zeigt kein Ereignis | Gerät, Auslöser und Zeitplan prüfen. |
| Ereignis ohne Traefik-Zugriff | DNS und Vertrauen in die interne Zertifizierungsstelle auf der Protect-Konsole prüfen. |
| HTTP 403 | Header und Token prüfen. Ein Test ohne Token muss 403 liefern. |
| HTTP 503 | Gateway und Socket zur SIP-Bridge prüfen. |
| HTTP 204 | Die Bridge hat den Aufruf angenommen oder einen doppelten Ruf unterdrückt. Die Sitzungslogs zeigen den weiteren Ablauf. |

Der manuelle Deploy verwendet `go2rtc asterisk doorbell-sip doorbell-webhook doorbell-events`. Die Konfiguration liegt in `ENV_FILE`. Ein Asterisk-Deploy setzt den Buchungsstatus der 54 zurück.
