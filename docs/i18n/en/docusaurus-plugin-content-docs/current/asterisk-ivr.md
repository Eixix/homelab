# Asterisk phone menus

## Line 53

Press 1 for Annika, 2 for Tobias or 0 to repeat. The protected menu requires a PIN and offers kitchen light control and [status reports](containers/asterisk-status.md). Forwarding uses fixed destinations and times out after 25 seconds.

## Line 54

Enter the four-digit booking number followed by #. Press 1 to request changes, 3 to confirm by email or 0 to exit. Call again and press 2 to hear the note after confirmation. The administrator code opens booking management. Deploying Asterisk resets the booking confirmation.

## Operation

Both registrations use the same credentials and separate contacts, `ivr` and `ivr-54`. Asterisk retries a rejected registration up to five times at ten-minute intervals. Check both with `docker exec asterisk asterisk -rx 'pjsip show registrations'`. Test each line separately.

Use the deployment secret `ENV_FILE` for SIP settings, fixed destinations, PINs and Mailjet credentials. Check the [environment template](https://github.com/Eixix/homelab/blob/main/.env.example). Set `ASTERISK_54_SIP_USER` and `ASTERISK_54_BOOKING_NUMBER` together. Set `ASTERISK_54_MAIL_TO` to a comma-separated recipient list. Vaultwarden can override SMTP settings through its admin interface.

The [doorbell bridge](containers/doorbell-sip.md) uses local ARI and the primary Vodafone account. The status service reads a fixed set of container and backup states through its private socket.
