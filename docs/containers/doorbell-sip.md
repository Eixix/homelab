# SIP-Bridge

Der Dienst `doorbell-events` empfängt neue Klingelereignisse der konfigurierten Kamera direkt über den Protect-WebSocket. Er nutzt denselben Unix-Socket wie der [Webhook](doorbell-webhook.md). Die Bridge akzeptiert höchstens einen Ruf pro zwei Minuten, unabhängig vom Eingang. Nach 3,5 Sekunden ruft sie Tobias über den Vodafone-Endpunkt an. Die Hauptregistrierung für die 53 muss aktiv sein.

Die Bridge liest den Ton von [go2rtc](go2rtc.md) und startet für die Übertragung zur Türklingel eine eigene Protect-Sitzung. Asterisk steuert das Gespräch über die lokale ARI-Schnittstelle. Der Rückkanal kann mit einem gleichzeitig offenen Mikrofon der Station oder der App konkurrieren.

## Prüfung

```sh
docker exec asterisk asterisk -rx 'ari show apps'
docker exec asterisk asterisk -rx 'pjsip show registrations'
docker compose --env-file .env --profile doorbell logs --since 10m doorbell-events doorbell-sip
```

`doorbellbridge` muss unter den ARI-Anwendungen stehen. Bei einem angenommenen Webhook erscheint eine neue Sitzung. Wenn der Anruf ausbleibt, prüfe die Hauptregistrierung und das fest konfigurierte Rufziel. Behandle Protokolle mit Rufnummern und URLs vertraulich.
