# ZFS-Speicher

Die Bestandsaufnahme vom Juni 2026 beschreibt einen Spiegel aus zwei Laufwerken. Aktuellen Zustand, Scrub und Snapshots vor Änderungen prüfen. Die ZED-Benachrichtigungen an n8n sind ein Einrichtungsvorschlag. Die wöchentliche S3-Synchronisierung läuft separat vom Docker-Backup.

```text
pool: storage_array
state: ONLINE
layout: mirror-0 with sda and sdb
capacity: 24%
fragmentation: 1%
last scrub: 2026-06-14, repaired 0B, 0 errors
mountpoint: /storage_array
```

```text
compression=off
atime=on
relatime=off
recordsize=128K
xattr=on
acltype=off
exec=on
setuid=on
devices=on
snapdir=hidden
```

```bash
sudo zfs set compression=lz4 storage_array
sudo zfs set atime=off storage_array
```

```bash
sudo zfs create storage_array/photos
sudo zfs create storage_array/books
sudo zfs create storage_array/documents
```

```bash
sudo zfs set devices=off storage_array
sudo zfs set setuid=off storage_array
sudo zfs set exec=off storage_array
```

```bash
sudo bash -euxo pipefail <<'EOF'
cat >/etc/zfs/zed.d/all-n8n.sh <<'SCRIPT'
#!/bin/sh
set -eu

BACKUP_ENV=/etc/homelab-backup.env
[ -r "$BACKUP_ENV" ] || exit 2

# shellcheck disable=SC1090
. "$BACKUP_ENV"
[ -n "${N8N_WEBHOOK:-}" ] || exit 2
command -v curl >/dev/null 2>&1 || exit 2

case "${ZEVENT_SUBCLASS:-}" in
  history_event|historyevent)
    exit 0
    ;;
esac

json_escape() {
  sed 's/\\/\\\\/g; s/"/\\"/g'
}

MESSAGE="ZFS ${ZEVENT_SUBCLASS:-event} on $(hostname): pool=${ZEVENT_POOL:-unknown}, eid=${ZEVENT_EID:-unknown}, time=${ZEVENT_TIME_STRING:-unknown}"
MESSAGE_JSON="$(printf '%s' "$MESSAGE" | json_escape)"

curl -fsS -X POST "$N8N_WEBHOOK" \
  -H "Content-Type: application/json" \
  -d "{\"message\":\"$MESSAGE_JSON\"}" >/dev/null
SCRIPT

chmod 755 /etc/zfs/zed.d/all-n8n.sh
systemctl restart zfs-zed.service
systemctl status zfs-zed.service --no-pager -n 20
EOF
```

```bash
sudo env \
  ZEVENT_EID=manual \
  ZEVENT_SUBCLASS=test \
  ZEVENT_POOL=storage_array \
  ZEVENT_TIME_STRING="$(date -u +%FT%TZ)" \
  /etc/zfs/zed.d/all-n8n.sh
```

```bash
zpool status storage_array
zpool list storage_array
zfs list -o name,mountpoint,used,avail,compression,compressratio,atime,recordsize,xattr,acltype storage_array
zfs list -t snapshot -o name,creation,used -s creation storage_array
systemctl status zfs-zed.service
systemctl list-timers --all | grep -Ei 'zfs|scrub|snapshot|sanoid|syncoid'
```
