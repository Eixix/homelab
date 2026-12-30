# Doorbell webhook

The webhook is optional. The [event listener](doorbell-sip.md) receives rings directly. Select **Doorbell Ring** for the G4 Doorbell Pro PoE in Protect Alarm Manager. Configure a GET webhook at `https://doorbell.home/doorbell/ring` with the `X-Token` header from `DOORBELL_WEBHOOK_TOKEN`.

Traefik accepts requests from the home network. The gateway forwards them to the [SIP bridge](doorbell-sip.md) over a Unix socket.

## Troubleshooting

| Observation | Check |
| --- | --- |
| No event in Protect | Check the device, trigger and schedule. |
| Event without a Traefik request | Check DNS and trust in the internal CA on the Protect console. |
| HTTP 403 | Check the header and token. A request without credentials should return 403. |
| HTTP 503 | Check the gateway and the socket to the SIP bridge. |
| HTTP 204 | The bridge accepted the event or suppressed a duplicate. Check its session logs. |

The manual deploy selects `go2rtc asterisk doorbell-sip doorbell-webhook doorbell-events`. Configuration comes from `ENV_FILE`. Deploying Asterisk resets the booking confirmation for line 54.
