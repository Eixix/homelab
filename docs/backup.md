# Backups

The production backup script backs up the repository-managed state under `/home/github/homelab`, including Compose files, `config/`, `data/`, `docs/`, `secrets/`, `.env`, and the backup script itself. It makes logical dumps of the Paperless, Shlink, and Immich databases instead of archiving live database files. [`backup.sh`](https://github.com/Eixix/homelab/blob/main/backup.sh)

`/storage_array` is intentionally not part of this script. Keep its existing S3 sync job as the separate backup path for Immich photos, media, libraries, and Paperless consumption.

Home Assistant recorder history files (`home-assistant_v2.db*`), runtime locks, and logs are excluded because they change continuously while Home Assistant is running. Home Assistant config, `.storage`, auth state, and YAML files remain in the archive.

Traefik access logs and their rotated copies are excluded from the archive. Traefik configuration and certificate state are still included.

## Production Setup

Create `/etc/homelab-backup.env` with mode `600`:

```bash
S3_BUCKET=s3://docker-compose-backup
S3_PREFIX=homelab
AWS_STORAGE_CLASS=DEEP_ARCHIVE
GPG_PASSPHRASE_FILE=/etc/homelab-backup.passphrase
N8N_WEBHOOK=https://n8n.home/webhook/REPLACE_ME
```

Store the GPG passphrase in `/etc/homelab-backup.passphrase` with mode `600`. AWS credentials remain configured for the account that runs the job. `N8N_WEBHOOK` is optional; when set, `backup.sh` posts success and failure notifications itself.

The host needs `aws`, `docker`, `gpg`, `sha256sum`, and `tar`. Database dump clients do not need to be installed on the host because `backup.sh` runs `mariadb-dump` and `pg_dump` inside the running database containers. The Compose `.env` file is not shell-sourced; values such as `STEP_CA_INIT_NAME=Homelab Internal CA` can stay in Compose dotenv format.

Example setup:

```bash
sudo bash -euxo pipefail <<'EOF'
install -m 600 -o root -g root /dev/null /etc/homelab-backup.env
cat >/etc/homelab-backup.env <<'ENV'
S3_BUCKET=s3://REPLACE_ME
S3_PREFIX=homelab
AWS_STORAGE_CLASS=DEEP_ARCHIVE
GPG_PASSPHRASE_FILE=/etc/homelab-backup.passphrase
# Optional:
# N8N_WEBHOOK=https://n8n.home/webhook/REPLACE_ME
ENV

install -m 600 -o root -g root /dev/null /etc/homelab-backup.passphrase
openssl rand -base64 48 >/etc/homelab-backup.passphrase
EOF
```

Update the existing host backup job to call:

```bash
/home/github/homelab/backup.sh
```

Run the job as a user that can read `/home/github/homelab`, `/etc/homelab-backup.env`, and `/etc/homelab-backup.passphrase`, and can access Docker plus AWS credentials. Root is the simplest fit for the current production layout because `/home/github` is not world-readable.

## Periodic Schedule

Use a systemd timer for the repo-managed homelab backup. This keeps the Docker/app backup independent from the separate `/storage_array` S3 sync and gives a clear status surface with `systemctl`.

Example weekly Sunday 23:00 setup:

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

Manual status checks:

```bash
sudo systemctl status homelab-backup.timer
sudo systemctl status homelab-backup.service
sudo journalctl -u homelab-backup.service -n 120 --no-pager
```

## Storage and Retention

The weekly storage-array job handles only the `/storage_array` S3 sync. Docker/app backups run through `homelab-backup.timer`; do not schedule the same backup through cron as well.

Use an S3 lifecycle policy for retention. Deep Archive is unsuitable for frequent restore drills, so periodically restore an archive into a temporary location and verify the encrypted archive checksum recorded in its S3 object metadata.

## Restore Drill

Run this drill without touching the live `/home/github/homelab` directory. The goal is to prove that the latest encrypted archive can be retrieved, decrypted, unpacked, and understood before an emergency restore is needed.

If the object was stored with Deep Archive, restore it in S3 first and wait until AWS reports that the temporary restored copy is available:

```bash
aws s3api restore-object \
  --bucket REPLACE_BUCKET_NAME \
  --key homelab/REPLACE_BACKUP_ID.tar.gz.gpg \
  --restore-request '{"Days":7,"GlacierJobParameters":{"Tier":"Standard"}}'
```

Then run the local verification on a machine with AWS credentials, Docker, `gpg`, `sha256sum`, and `tar`:

```bash
sudo bash -euxo pipefail <<'EOF'
BACKUP_ID=REPLACE_BACKUP_ID
S3_URI=s3://REPLACE_BUCKET_NAME/homelab/${BACKUP_ID}.tar.gz.gpg
PASSPHRASE_FILE=/etc/homelab-backup.passphrase
WORK=/tmp/homelab-restore-drill-${BACKUP_ID}

rm -rf "$WORK"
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

That drill proves the archive is readable and internally coherent. It does not prove application-level restore behavior.

## Full Restore Outline

Use this only during a real restore or a planned restore rehearsal on an isolated host:

1. Restore and decrypt the archive into an empty homelab directory.
2. Restore the database dumps with `mariadb` for Paperless/Shlink and `pg_restore` for Immich.
3. Restore or recreate external assets intentionally excluded from this archive, especially `/storage_array`.
4. Start the stack with `docker compose --env-file .env --profile external up -d`.
5. Smoke-test each restored application before directing traffic to it.
