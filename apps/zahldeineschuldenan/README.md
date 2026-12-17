# Zahl deine Schulden an Tobias

A small payment link page. The URL path is the requested EUR amount:

```text
https://zahldeineschuldenantobias.betz.coffee/12,50/
```

The page offers a PayPal.Me button and an expandable QR code for scanning the
same amount-specific PayPal.Me link with a phone camera. The phone can open the
link in the PayPal app when app links are enabled, or in a browser. The page also
offers an EPC/GiroCode QR for banking apps. Amounts must
be positive, use at most two decimal places, and are limited to `999999.99` EUR.
Every response carries an `X-Robots-Tag` that forbids indexing, and
the page's robots metadata forbids indexing. Crawling is allowed so messenger
preview bots can read the amount-specific Open Graph and Twitter Card metadata.
Shared links show a playful 1200×630 preview image and include the requested
amount in the preview title and description.

For same-device mobile payments, the page displays the transfer details and
offers buttons to copy either the IBAN or the complete transfer. The QR code is
kept behind an expandable section for scanning from a second device.

The IBAN is XOR-masked with a random per-response key before it is embedded in
the HTML and is reconstructed by the browser on load. This hides the plain IBAN
from casual page-source inspection, but is obfuscation rather than access
control because the browser necessarily receives everything needed to decode it.

If the URL contains no valid amount, the page displays an amount field and
redirects the visitor to the corresponding amount URL after validation.
The server also converts the form's no-JavaScript `?amount=` fallback into the
canonical `/<amount>/` path.

## Configuration

Set these only in the ignored repository-root `.env`:

```dotenv
ZAHLDEINESCHULDENAN_HOST=zahldeineschuldenantobias.betz.coffee
PAYMENT_RECIPIENT_NAME=Your account holder name
PAYMENT_IBAN=DE...
PAYMENT_BIC=...
PAYPAL_ME_NAME=YourPayPalMeName
```

## Local checks

```sh
npm --prefix apps/zahldeineschuldenan test
docker compose --env-file .env --profile external config --quiet
docker compose --env-file .env build zahldeineschuldenan
```

For production, select `zahldeineschuldenan` in the manual deploy workflow.
The workflow pulls registry-backed services and builds services with a local
`build:` definition before recreating them.
