# Service template

Use this pattern for an internal web application behind Traefik.

## `.env`

```env
SERVICE_HOST=service.${DOMAIN_INTERNAL}
SERVICE_EXTERNAL_HOST=service.${DOMAIN_EXTERNAL}
```

## `compose/apps/service.yaml`

```yaml
services:
  service:
    container_name: service
    image: vendor/service:latest
    restart: unless-stopped
    cap_drop: [all]
    security_opt:
      - no-new-privileges:true
    environment:
      TZ: ${TZ}
    volumes:
      - ../../data/service:/config
    networks:
      - internal_network
    labels:
      - traefik.enable=true
      - traefik.http.routers.service.rule=Host(`${SERVICE_HOST}`)
      - traefik.http.routers.service.entrypoints=websecure
      - traefik.http.routers.service.tls=true
      - traefik.http.routers.service.tls.certresolver=internalresolver
      - traefik.http.routers.service.middlewares=lan-only@file,security-headers@file
      - traefik.http.services.service.loadbalancer.server.port=8080
      - traefik.docker.network=internal_network
```

## Checklist

Keep credentials out of labels and example files. Use internal networking for databases, avoid host ports and socket mounts, and document persistent storage. Run `docker compose config --quiet`.
