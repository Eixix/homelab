# SIP bridge

The doorbell-events service receives new ring events for the configured camera via the Protect WebSocket. It uses the same Unix socket as the [webhook](doorbell-webhook.md). Both inputs share a two-minute cooldown. After 3.5 seconds it calls Tobias through Vodafone. The primary line ending in 53 must be registered.

The bridge reads audio from [go2rtc](go2rtc.md) and opens a separate Protect talkback session. Asterisk controls the call through local ARI. A microphone active on the station or in the app can compete for the speaker.

## Verification

```sh
docker exec asterisk asterisk -rx 'ari show apps'
docker exec asterisk asterisk -rx 'pjsip show registrations'
docker compose --env-file .env --profile doorbell logs --since 10m doorbell-events doorbell-sip
```

Check for `doorbellbridge` in the ARI applications and a new session in the bridge log. If the call fails, verify the primary registration and the configured destination. Keep phone numbers and URLs in logs private.
