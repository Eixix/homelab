# Öffentliche Dienste und Bot-Schutz

Traefik prüft die Cloudflare-Quellnetze vor der Auswertung von `CF-Connecting-IP`. Die Liste in den Middlewares und beiden Entrypoints muss mit den [Cloudflare-Netzen](https://www.cloudflare.com/ips/) übereinstimmen.

## Routen

- Anubis schützt Zahlungsseite, Flaggenquiz, MTG Oracle, Geburtstag und Turnier. Das Turnier hat eine eigene WebSocket-Route für `/app/`.
- Fair Money nutzt den direkten Router zu `fair-money-web` mit Sicherheitsheadern und Browserlimit. Die Einladungsschlüssel bleiben im URL-Fragment.
- Shlink verwendet das Browserlimit. Immich, KitchenOwl, Vaultwarden und die Alexa-Routen verwenden das API-Limit.
- Für Immich-Anmeldungen und den Banking-Rückruf gelten eigene Limits. Pizza prüft die zugelassenen Netze.

## Prüfung

Browserzugriff, Anmeldung, Upload, Kurzlinks und Rückrufe einzeln prüfen. Bei unerwarteten 403 oder 429 die [Zugriffsprotokolle](traefik-access-logs.md) nach Router und Status filtern.
