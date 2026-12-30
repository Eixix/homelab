# Netzwerkisolation

Traefik verbindet das öffentliche `external_network` mit dem internen `internal_network`. Interne Anwendungen und viele Backends teilen sich das zweite Netz. Home Assistant, Asterisk, die SIP-Bridge, Beszel Agent und Cloudflare DDNS verwenden das Host-Netz. Der Klingel-Gateway reicht Anfragen über einen Unix-Socket an die SIP-Bridge weiter.

## Geplante Trennung

Für Paperless, Immich und Shlink jeweils ein eigenes Backend-Netz vorsehen. Datenbanken, Redis und Hintergrunddienste bleiben dort. Die Webanwendung benötigt zusätzlich das passende Traefik-Netz. Beim Umstellen zuerst alle Abhängigkeiten prüfen und anschließend die betroffenen Dienste einzeln testen.
