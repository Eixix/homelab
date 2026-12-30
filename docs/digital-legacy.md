# Notfallzugang

Im Heimnetz oder per VPN ist die Dokumentation unter [docs.home](https://docs.home) erreichbar. Michael und Fabian können bei technischen Fragen helfen. Der YubiKey ermöglicht den Serverzugriff.

## Zugang zum Passworttresor

1. Im eigenen Bitwarden-Konto **Einstellungen → Notfallzugriff** öffnen.
2. Zugriff anfordern und die vorgesehene Wartezeit abwarten.
3. Nach Freigabe die benötigten Zugangsdaten im Tresor nachschlagen.

## Vor Änderungen

Zuerst den [Sicherungsstatus](backup.md) prüfen. Die Produktionsdateien liegen unter `/home/github/homelab`. Die Verzeichnisse `data/`, `secrets/`, `backups/` und die Datei `.env` bleiben vertraulich. Zugangsdaten nur im Tresor weitergeben.
