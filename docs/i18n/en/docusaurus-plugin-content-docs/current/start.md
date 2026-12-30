# Overview

Open [Homepage](https://homepage.home) on the home network or over VPN to find internal applications.

- [Doorbell and talkback](containers/go2rtc.md) and [phone menus](asterisk-ivr.md)
- [Backup and restore](backup.md) and [emergency access](digital-legacy.md)
- [Networking](network-isolation.md), [access logs](traefik-access-logs.md) and [public services](anti-bot.md)

## Deploy changes

Run `docker compose --env-file .env --profile external config --quiet` from the repository root. Start **Deploy Homelab** manually and select the affected services. The runner connects over WireGuard and SSH. Production settings come from the GitHub secret `ENV_FILE`.

For SSH timeouts, check the route, WireGuard handshake and server log. The working configuration sets `MTU = 1420` in `[Interface]`. Automatic MTU selection can vary between runners.
