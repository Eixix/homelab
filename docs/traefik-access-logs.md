# Traefik-Zugriffsprotokolle

Alloy liest die JSON-Protokolle von Traefik. Loki speichert sie 30 Tage. In Grafana unter https://logs.home lassen sich Router, Host, Status und Zugriffstyp prüfen. Die InkyPi-Ansicht zeigt den öffentlichen Verkehr. Query-Parameter, Cookies und Authentifizierungsheader bleiben außerhalb der Protokolle.

```dotenv
GRAFANA_HOST=logs.home
GRAFANA_ADMIN_USER=admin
GRAFANA_ADMIN_PASSWORD=replace-with-a-long-random-password
```

```sh
install -d -m 0750 data/traefik/logs
install -d -m 0750 -o "$(id -u)" -g "$(id -g)" \
  data/monitoring/alloy data/monitoring/grafana data/monitoring/loki
docker compose --env-file .env --profile external config --quiet
docker compose --env-file .env up -d loki alloy grafana reverse-proxy
```

```sh
sudo chown -R github:github \
  /home/github/homelab/data/monitoring/alloy \
  /home/github/homelab/data/monitoring/grafana \
  /home/github/homelab/data/monitoring/loki
```

```sh
sudo ln -sfn /home/github/homelab/config/logrotate/traefik-access \
  /etc/logrotate.d/homelab-traefik-access
sudo logrotate --debug /etc/logrotate.d/homelab-traefik-access
```

```text
https://logs.home/d/traefik-inkypi/inkypi-public-traffic?orgId=1&from=now-24h&to=now&kiosk&theme=light&refresh=30m
```

```logql
{job="traefik-access", country_code="DE"} | json
```

```logql
{job="traefik-access"} | json | ClientHost="203.0.113.10"
```

```logql
{job="traefik-access"} | json | RequestHost="example.net" | DownstreamStatus >= 400
```

```logql
{job="traefik-access"} | json | request_CF_Ray="cloudflare-ray-id"
```
