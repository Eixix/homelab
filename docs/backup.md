# Sicherung und Wiederherstellung

Der Timer `homelab-backup.timer` startet `backup.sh` für den Compose-Stack in `/home/github/homelab`. Das verschlüsselte Archiv enthält Konfiguration, Daten, Dokumentation, Secrets und die Datenbankexporte von Paperless, Shlink und Immich. Home-Assistant-Verlauf, Laufzeitdateien und Zugriffsprotokolle sind ausgeschlossen. Der wöchentliche S3-Abgleich von `/storage_array` läuft separat.

## Konfiguration

Die Dateien `/etc/homelab-backup.env` und `/etc/homelab-backup.passphrase` benötigen Modus 600. Der ausführende Benutzer braucht AWS-Zugang und Zugriff auf Docker, GPG und die Projektdateien. Der optionale n8n-Webhook meldet Erfolg und Fehler.

```bash
S3_BUCKET=s3://docker-compose-backup
S3_PREFIX=homelab
AWS_STORAGE_CLASS=DEEP_ARCHIVE
GPG_PASSPHRASE_FILE=/etc/homelab-backup.passphrase
N8N_WEBHOOK=https://n8n.home/webhook/REPLACE_ME
```

## Zeitplan und Kontrolle

Der folgende Zeitplan ist ein Beispiel für eine Neueinrichtung. Den bestehenden Timer vor Änderungen prüfen.

```bash
sudo bash -euxo pipefail <<'EOF'
cat >/etc/systemd/system/homelab-backup.service <<'SERVICE'
[Unit]
Description=Homelab encrypted Docker/app backup
Wants=docker.service
After=docker.service network-online.target

[Service]
Type=oneshot
ExecStart=/home/github/homelab/backup.sh
SERVICE

cat >/etc/systemd/system/homelab-backup.timer <<'TIMER'
[Unit]
Description=Run Homelab encrypted Docker/app backup weekly

[Timer]
OnCalendar=Sun *-*-* 23:00:00
Persistent=true
RandomizedDelaySec=10m

[Install]
WantedBy=timers.target
TIMER

systemctl daemon-reload
systemctl enable --now homelab-backup.timer
systemctl list-timers homelab-backup.timer --no-pager
EOF
```

```bash
sudo systemctl status homelab-backup.timer
sudo systemctl status homelab-backup.service
sudo journalctl -u homelab-backup.service -n 120 --no-pager
```

## Wiederherstellung testen

Wähle ein isoliertes Testsystem. Bei Deep Archive zuerst das Objekt wiederherstellen und die Bereitstellung abwarten. Die Prüfsumme stammt aus den S3-Metadaten.

```bash
aws s3api restore-object \
  --bucket REPLACE_BUCKET_NAME \
  --key homelab/REPLACE_BACKUP_ID.tar.gz.gpg \
  --restore-request '{"Days":7,"GlacierJobParameters":{"Tier":"Standard"}}'
```

```bash
sudo bash -euxo pipefail <<'EOF'
BACKUP_ID=REPLACE_BACKUP_ID
S3_URI=s3://REPLACE_BUCKET_NAME/homelab/${BACKUP_ID}.tar.gz.gpg
PASSPHRASE_FILE=/etc/homelab-backup.passphrase
WORK=/tmp/homelab-restore-drill-${BACKUP_ID}

test ! -e "$WORK" || exit 1
install -d -m 700 "$WORK"

aws s3 cp "$S3_URI" "$WORK/${BACKUP_ID}.tar.gz.gpg"
aws s3api head-object \
  --bucket REPLACE_BUCKET_NAME \
  --key "homelab/${BACKUP_ID}.tar.gz.gpg" \
  --query 'Metadata.sha256' \
  --output text >"$WORK/expected.sha256"

gpg --batch --yes --pinentry-mode loopback \
  --passphrase-file "$PASSPHRASE_FILE" \
  --decrypt "$WORK/${BACKUP_ID}.tar.gz.gpg" \
  >"$WORK/${BACKUP_ID}.tar.gz"

printf '%s  %s\n' "$(cat "$WORK/expected.sha256")" "$WORK/${BACKUP_ID}.tar.gz" \
  | sha256sum --check -

install -d "$WORK/extracted"
tar --extract --gzip --file "$WORK/${BACKUP_ID}.tar.gz" --directory "$WORK/extracted"

test -s "$WORK/extracted/.env"
test -s "$WORK/extracted/compose.yaml"
test -s "$WORK/extracted/database/paperless.sql"
test -s "$WORK/extracted/database/shlink.sql"
test -s "$WORK/extracted/database/immich.dump"

docker compose \
  --project-directory "$WORK/extracted" \
  --env-file "$WORK/extracted/.env" \
  --profile external \
  config --quiet

tar --list --gzip --file "$WORK/${BACKUP_ID}.tar.gz" | sort | sed -n '1,80p'
EOF
```

## Vollständige Wiederherstellung

In einem leeren Projektverzeichnis die Datenbankexporte mit MariaDB und pg_restore einspielen. Externe Daten aus dem separaten Speicherbackup ergänzen. Den Stack mit `docker compose --env-file .env --profile external up -d` starten und die Anwendungen einzeln prüfen.
