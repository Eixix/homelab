# Überblick

Öffne [Homepage](https://homepage.home) im Heimnetz oder per VPN. Dort findest du die internen Anwendungen. Für den Betrieb stehen hier die wichtigsten Anleitungen.

- [Klingel und Gegensprechen](containers/go2rtc.md) und [Telefonmenüs](asterisk-ivr.md)
- [Sicherung und Wiederherstellung](backup.md) und [Notfallzugang](digital-legacy.md)
- [Netzwerk](network-isolation.md), [Zugriffsprotokolle](traefik-access-logs.md) und [öffentliche Dienste](anti-bot.md)

## Änderungen ausrollen

Prüfe Compose im Projektverzeichnis mit `docker compose --env-file .env --profile external config --quiet`. Starte den Workflow **Deploy Homelab** manuell und wähle die betroffenen Dienste. Der Runner verbindet sich per WireGuard und SSH. Für die Produktionskonfiguration gilt das GitHub-Secret `ENV_FILE`.

Bei einem SSH-Timeout prüfe die Route zum Ziel, den WireGuard-Handshake und den Serverlog. Die funktionierende Konfiguration setzt `MTU = 1420` unter `[Interface]`. Die automatische Auswahl kann je nach Runner abweichen.
