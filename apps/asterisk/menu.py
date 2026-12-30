#!/usr/bin/env python3
"""Bounded public phone tree and PIN-gated home automation and read-only status."""
from contextlib import closing, contextmanager
from email.errors import HeaderParseError
from email.headerregistry import Address, Group, HeaderRegistry
from email.message import EmailMessage
from email.policy import SMTP
from email.utils import formatdate
import fcntl
import hashlib
import hmac
from html import escape
import json
import os
from pathlib import Path
import re
import secrets
import signal
import smtplib
import socket
import ssl
from string import Template
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

CONFIG = Path('/run/asterisk/menu.json')
RATE_LIMIT = Path('/run/asterisk/menu-attempts.json')
BOOKING_ADMIN_RATE_LIMIT = Path('/var/lib/asterisk/booking-admin-attempts.json')
EMAIL_SPELLING = Path(__file__).with_name('email-spelling.json')
PIN_ROUNDS = 200_000
BOOKING_DIGITS = 4
BOOKING_TIMEOUT_MS = 30_000
# Keep the marker in the container's writable layer so recreating Asterisk resets it.
BOOKING_CONFIRMATION = Path('/var/lib/asterisk/wilhelma-2027-03-07.confirmed')


def hash_pin(pin, salt):
    return hashlib.pbkdf2_hmac('sha256', pin.encode(), bytes.fromhex(salt), PIN_ROUNDS).hex()


def booking_mail_config(value):
    mail_to = value('54_MAIL_TO').strip()
    if not mail_to:
        return {}
    addresses = HeaderRegistry()('To', mail_to)
    if (addresses.defects or not addresses.addresses
            or any(group.display_name is not None for group in addresses.groups)
            or any(not address.domain or address.display_name for address in addresses.addresses)):
        raise ValueError('ASTERISK_54_MAIL_TO must contain comma-separated email addresses')
    recipients = list(dict.fromkeys(address.addr_spec for address in addresses.addresses))
    sender = value('54_MAIL_FROM')
    host = value('54_SMTP_HOST')
    port = value('54_SMTP_PORT') or '587'
    security = value('54_SMTP_SECURITY') or 'starttls'
    username = value('54_SMTP_USERNAME')
    password = value('54_SMTP_PASSWORD')
    if not re.fullmatch(r'[a-zA-Z0-9.-]+', host):
        raise ValueError('ASTERISK_54_SMTP_HOST must be an SMTP hostname')
    if not re.fullmatch(r'[0-9]{1,5}', port) or not 1 <= int(port) <= 65535:
        raise ValueError('ASTERISK_54_SMTP_PORT must be 1..65535')
    if security not in ('starttls', 'force_tls'):
        raise ValueError('ASTERISK_54_SMTP_SECURITY must be starttls or force_tls')
    if bool(username) != bool(password):
        raise ValueError('ASTERISK_54_SMTP_USERNAME and ASTERISK_54_SMTP_PASSWORD must be set together')
    try:
        Address(addr_spec=sender)
    except (ValueError, HeaderParseError):
        raise ValueError('ASTERISK_54_MAIL_FROM must be a single email address') from None
    return dict(host=host, port=int(port), security=security, sender=sender,
                recipients=recipients, username=username, password=password)


def build_config():
    def value(name):
        result = os.environ.get('ASTERISK_' + name, '')
        if any(ord(c) < 32 or ord(c) == 127 for c in result):
            raise ValueError('ASTERISK_' + name + ' contains control characters')
        return result

    destinations = {}
    for who in ('ANNIKA', 'TOBIAS'):
        number = value(who + '_NUMBER')
        if number and not re.fullmatch(r'\+[1-9][0-9]{6,14}', number):
            raise ValueError('ASTERISK_' + who + '_NUMBER must be an international number starting with +')
        destinations[who.lower()] = number
    domain = value('SIP_DOMAIN')
    if domain and not re.fullmatch(r'[a-zA-Z0-9.-]+(?::[0-9]{1,5})?', domain):
        raise ValueError('ASTERISK_SIP_DOMAIN must be a SIP hostname with optional port')
    pin = value('MENU_PIN')
    if pin and not re.fullmatch(r'[0-9]{6,12}', pin):
        raise ValueError('ASTERISK_MENU_PIN must contain 6 to 12 digits')
    salt = secrets.token_hex(16)
    pin_hash = hash_pin(pin, salt) if pin else ''
    booking_number = value('54_BOOKING_NUMBER')
    if booking_number and not re.fullmatch(rf'[0-9]{{{BOOKING_DIGITS}}}', booking_number):
        raise ValueError(f'ASTERISK_54_BOOKING_NUMBER must contain {BOOKING_DIGITS} digits')
    admin_code = value('54_ADMIN_CODE')
    if admin_code and (not re.fullmatch(r'[0-9]{4}', admin_code) or admin_code == booking_number):
        raise ValueError('ASTERISK_54_ADMIN_CODE must contain four digits and differ from the booking number')
    admin_salt = secrets.token_hex(16)
    ha_url = value('HA_URL') or 'http://127.0.0.1:8123'
    url = urllib.parse.urlsplit(ha_url)
    if (url.scheme not in ('http', 'https') or not url.hostname or url.username or url.password
            or url.query or url.fragment or url.path not in ('', '/')):
        raise ValueError('ASTERISK_HA_URL must be an HTTP(S) origin without credentials or path')
    entity = value('HA_KITCHEN_ENTITY')
    if entity and not re.fullmatch(r'(light|switch)\.[a-z0-9_]+', entity):
        raise ValueError('ASTERISK_HA_KITCHEN_ENTITY must be one light or switch entity')
    return dict(mode=value('MODE') or 'local', domain=domain, destinations=destinations,
                pin_salt=salt, pin_hash=pin_hash, ha_url=ha_url.rstrip('/'),
                ha_token=value('HA_TOKEN'), ha_entity=entity, booking_number=booking_number,
                booking_admin_salt=admin_salt, booking_admin_hash=hash_pin(admin_code, admin_salt) if admin_code else '',
                booking_mail=booking_mail_config(value))


def verify_pin(config, entered):
    if not config.get('pin_hash') or not re.fullmatch(r'[0-9]{6,12}', entered):
        return False
    candidate = hash_pin(entered, config['pin_salt'])
    return hmac.compare_digest(candidate, config['pin_hash'])


def reserve_pin_attempt(path=RATE_LIMIT, now=None, *, window=300, limit=10):
    """Reserve one attempt in a global, concurrent-call-safe rolling window."""
    now = time.time() if now is None else now
    with path.open('a+') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        raw = f.read()
        attempts = json.loads(raw) if raw else []
        attempts = [stamp for stamp in attempts if stamp > now - window]
        allowed = len(attempts) < limit
        if allowed:
            attempts.append(now)
        f.seek(0)
        f.truncate()
        json.dump(attempts, f)
        f.flush()
        return allowed


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def ha_request(config, path, data=None):
    """Fixed local API, bounded response, no redirects/proxies or mutation retries."""
    if not config.get('ha_token'):
        return False, None
    request = urllib.request.Request(
        config['ha_url'] + path,
        data=None if data is None else json.dumps(data).encode(),
        headers={'Authorization': 'Bearer ' + config['ha_token'], 'Content-Type': 'application/json'},
        method='GET' if data is None else 'POST')
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        with opener.open(request, timeout=3) as response:
            body = response.read(262145)
            if len(body) > 262144:
                return False, None
            return 200 <= response.status < 300, json.loads(body)
    except urllib.error.HTTPError as error:
        error.close()
    except (urllib.error.URLError, OSError, ValueError):
        pass
    return False, None


def entity_state(config, entity):
    if not entity:
        return None
    ok, body = ha_request(config, '/api/states/' + entity)
    return body.get('state') if ok and isinstance(body, dict) else None


def ha_action(config, action):
    if not config.get('ha_token'):
        return 'not-configured'
    if action in ('kitchen-on', 'kitchen-off'):
        entity = config.get('ha_entity')
        if not entity:
            return 'not-configured'
        state = 'on' if action == 'kitchen-on' else 'off'
        ok, _ = ha_request(config, '/api/services/' + entity.split('.')[0] + '/turn_' + state,
                           {'entity_id': entity})
        if not ok:
            return 'action-failed'
        # A service response alone is not evidence that the device changed state.
        return 'kitchen-' + state if entity_state(config, entity) == state else 'action-ok'
    return 'invalid-action'


def status_request(action, path='/run/ivr-status/status.sock'):
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(4)
            client.connect(path)
            client.sendall(json.dumps({'action': action}).encode() + b'\n')
            with client.makefile('rb') as stream:
                body = stream.readline(4097)
            if len(body) > 4096:
                return {}
            result = json.loads(body)
            return result if isinstance(result, dict) else {}
    except (OSError, ValueError):
        return {}


def status_action(agi, config, choice, control):
    if choice == '1':
        if not config.get('ha_token'):
            agi.play('not-configured')
        else:
            agi.play('ha-online' if ha_request(config, '/api/')[0] else 'ha-offline')
    elif choice == '2':
        if not config.get('ha_token') or not config.get('ha_entity'):
            agi.play('not-configured')
        else:
            state = entity_state(config, config['ha_entity'])
            agi.play('kitchen-' + state if state in ('on', 'off') else 'state-unknown')
    elif choice == '3':
        homelab_status(agi, control, 'summary')
    else:
        agi.play('invalid-action')


def homelab_status(agi, control, detail):
    result = control('backup' if detail == 'backup' else 'status')
    if not result:
        agi.play('unavailable')
        return
    if detail == 'services':
        for service in ('homeassistant', 'traefik', 'adguardhome'):
            state = result.get(service)
            suffix = state if state in ('running', 'stopped', 'unhealthy') else 'unknown'
            agi.play(service + '-' + suffix)
    elif detail == 'summary':
        states = [result.get(service) for service in ('homeassistant', 'traefik', 'adguardhome')]
        agi.play('services-running' if all(state == 'running' for state in states) else 'services-attention')
    if detail in ('summary', 'backup'):
        agi.play({'recent': 'backup-recent', 'old': 'backup-old'}.get(result.get('backup'), 'backup-unknown'))


class Hangup(Exception):
    pass


class AGI:
    def __init__(self):
        for line in sys.stdin:
            if not line.strip():
                break

    def command(self, command):
        print(command, flush=True)
        response = sys.stdin.readline()
        if not response or response.startswith('HANGUP'):
            raise Hangup()
        match = re.match(r'200 result=([^\s]*)(.*)', response)
        if not match or match[1] == '-1':
            raise Hangup()
        return match[1], match[2]

    def execute(self, application, args):
        return self.command('EXEC ' + application + ' ' + json.dumps(args))[0]

    def play(self, prompt):
        self.execute('Playback', 'custom/' + prompt)

    def read_pin(self):
        # GET DATA returns a digit string (keep leading zeroes), terminated by #.
        return self.command('GET DATA custom/pin 7000 13')[0]

    def read_booking_number(self, prompt):
        # Allow one more digit so the expected digits alone cannot submit the entry.
        digits, status = self.command(f'GET DATA custom/{prompt} {BOOKING_TIMEOUT_MS} {BOOKING_DIGITS + 1}')
        if status.strip() == '(timeout)':
            return '' if digits else None
        return digits

    def option(self, prompt="home-menu", timeout_ms=7000):
        result = self.command(f'GET OPTION custom/{prompt} "0123456789*#" {timeout_ms}')[0]
        return chr(int(result)) if result and int(result) > 0 else ''

    def variable(self, name):
        result, rest = self.command('GET VARIABLE ' + name)
        return rest.strip()[1:-1] if result == '1' else ''


def forward(agi, config, who):
    number = config['destinations'].get(who)
    if config['mode'] != 'vodafone' or not number or not config['domain']:
        agi.play('unavailable')
        return False
    agi.play('forward-' + who)
    agi.execute('Set', 'TIMEOUT(absolute)=1835')
    # URI, endpoint and target are fixed by operator configuration, never by DTMF.
    agi.execute('Dial', f"PJSIP/vodafone/sip:{number}@{config['domain']},25,L(1800000)")
    return agi.variable('DIALSTATUS') == 'ANSWER'


def home_menu(agi, config, attempt=reserve_pin_attempt, action=ha_action, control=status_request):
    if not config.get('pin_hash'):
        agi.play('not-configured')
        return
    for _ in range(3):
        if not attempt():
            agi.play('denied')
            return
        entered = agi.read_pin()
        authenticated = verify_pin(config, entered)
        entered = ''
        if authenticated:
            break
        agi.play('denied')
    else:
        return
    # Authentication belongs only to this invocation; returning to public discards it.
    agi.execute('Set', 'TIMEOUT(absolute)=300')
    level = 'home'
    for _ in range(30):
        choice = agi.option(level + '-menu')
        if not choice:
            return
        if choice == '0':
            if level == 'home':
                return
            level = 'home'
            continue
        if level == 'home':
            target = {'1': 'devices', '2': 'status', '3': 'homelab'}.get(choice)
            if target:
                level = target
            else:
                agi.play('invalid-action')
        elif level == 'devices':
            target = {'1': 'kitchen-on', '2': 'kitchen-off'}.get(choice)
            agi.play(action(config, target) if target else 'invalid-action')
        elif level == 'status':
            status_action(agi, config, choice, control)
        elif level == 'homelab':
            detail = {'1': 'services', '2': 'backup'}.get(choice)
            if detail:
                homelab_status(agi, control, detail)
            else:
                agi.play('invalid-action')


def public_menu(agi, config, forward_action=forward, protected=home_menu, attempt=reserve_pin_attempt):
    remaining = 3

    def pin_attempt():
        nonlocal remaining
        if remaining <= 0:
            return False
        remaining -= 1
        return attempt()

    prompt = 'greeting'
    for _ in range(5):
        choice = agi.option(prompt)
        prompt = 'greeting'
        if choice in ('1', '2'):
            if forward_action(agi, config, 'annika' if choice == '1' else 'tobias'):
                return
            agi.execute('Set', 'TIMEOUT(absolute)=120')
            prompt = 'forward-fallback'
        elif choice == '9':
            protected(agi, config, attempt=pin_attempt)
            agi.execute('Set', 'TIMEOUT(absolute)=120')
        elif choice == '0':
            continue
        elif choice:
            prompt = 'invalid'
        else:
            break
    agi.play('goodbye')


def send_booking_envelope(client, message, sender, recipients):
    """Submit DATA only after the server accepts every envelope recipient."""
    client.ehlo_or_helo_if_needed()
    options = ()
    policy = SMTP.clone(cte_type='7bit')
    if not all(address.isascii() for address in (sender, *recipients)):
        if not client.has_extn('smtputf8'):
            raise smtplib.SMTPNotSupportedError('SMTPUTF8 is required for the booking addresses')
        options = ('SMTPUTF8', 'BODY=8BITMIME')
        policy = policy.clone(utf8=True)
    code, response = client.mail(sender, options)
    if code != 250:
        raise smtplib.SMTPSenderRefused(code, response, sender)
    for recipient in recipients:
        code, response = client.rcpt(recipient)
        if code not in (250, 251):
            raise smtplib.SMTPRecipientsRefused({recipient: (code, response)})
    code, response = client.data(message.as_bytes(policy=policy))
    if code != 250:
        raise smtplib.SMTPDataError(code, response)


def send_booking_confirmation(mail):
    sender_name = 'Telefonischer Buchungsservice der Wilhelma'
    date = '07.03.2027'
    appointment = f'Sonntag, {date}'
    venue = 'Wilhelma – Zoologisch-Botanischer Garten Stuttgart'
    address = 'Wilhelma 13, 70376 Stuttgart'
    fair_money = 'https://money.betz.coffee/de/'
    directions = 'https://www.wilhelma.de/besuch/orientierung/anfahrt-parken'
    message = EmailMessage()
    message['From'] = Address(sender_name, addr_spec=mail['sender'])
    recipients = mail['recipients']
    if len(recipients) == 1:
        message['To'] = Address(addr_spec=recipients[0])
    else:
        message['To'] = Group('undisclosed-recipients')
    message['Date'] = formatdate()
    message['Subject'] = f'Buchungsbestätigung für Ihren Wilhelma-Besuch am {date}'
    message['X-Mailjet-TrackClick'] = '0'
    message.set_content(
        f'{sender_name}\n\n'
        'Guten Tag,\n\n'
        'Sie haben Ihren Besuch telefonisch bestätigt.\n\n'
        f'Termin: {appointment}\n'
        f'Ort: {venue}\n'
        f'Adresse für die Anfahrt: {address}\n'
        f'Anfahrt und Parken: {directions}\n\n'
        'Wir wünschen Ihnen einen schönen Besuch!\n\n'
        'Anzeige · Fair Money\n'
        'Gemeinsame Ausgaben einfach aufteilen, ohne Anmeldung.\n'
        f'{fair_money}\n'
    )
    template = Path(__file__).with_name('booking-confirmation.html')
    message.add_alternative(
        Template(template.read_text(encoding='utf-8')).substitute(
            sender_name=escape(sender_name),
            appointment=escape(appointment),
            venue=escape(venue),
            address=escape(address),
            directions=escape(directions),
            fair_money=escape(fair_money),
        ),
        subtype='html',
    )
    tls = ssl.create_default_context()
    if mail['security'] == 'force_tls':
        client = smtplib.SMTP_SSL(mail['host'], mail['port'], timeout=5, context=tls)
    else:
        client = smtplib.SMTP(mail['host'], mail['port'], timeout=5)
    with closing(client):
        if mail['security'] == 'starttls':
            client.starttls(context=tls)
        if mail['username']:
            client.login(mail['username'], mail['password'])
        send_booking_envelope(client, message, mail['sender'], recipients)


@contextmanager
def booking_confirmation_lock(confirmation):
    with confirmation.with_suffix('.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def confirm_booking(config, confirmation=BOOKING_CONFIRMATION, *, resend=False):
    mail = config.get('booking_mail')
    try:
        with booking_confirmation_lock(confirmation):
            if not resend and confirmation.exists():
                return 'already-confirmed-54'
            if not mail:
                return 'confirmation-failed-54'
            send_booking_confirmation(mail)
            confirmation.touch(exist_ok=resend)
    except (OSError, smtplib.SMTPException):
        print('IVR booking confirmation failed', file=sys.stderr)
        return 'confirmation-failed-54'
    return 'confirmed-54'


def reset_booking_confirmation(confirmation):
    try:
        with booking_confirmation_lock(confirmation):
            confirmation.unlink(missing_ok=True)
    except OSError:
        print('IVR booking reset failed', file=sys.stderr)
        return 'booking-admin-reset-failed-54'
    return 'booking-admin-reset-54'


def reset_booking_on_deploy(deploy_id, confirmation=BOOKING_CONFIRMATION):
    if not deploy_id:
        return
    deployment = confirmation.with_suffix('.deployment')
    with booking_confirmation_lock(confirmation):
        if deployment.exists() and deployment.read_text(encoding='utf-8') == deploy_id:
            return
        confirmation.unlink(missing_ok=True)
        deployment.write_text(deploy_id, encoding='utf-8')
    print('IVR booking confirmation reset for this deployment', flush=True)


def speak_booking_recipients(agi, recipients):
    if not recipients:
        agi.play('not-configured')
        return
    spelling = json.loads(EMAIL_SPELLING.read_text(encoding='utf-8'))
    for recipient in recipients:
        agi.play('booking-admin-address-54')
        for character in recipient:
            if character in '0123456789':
                agi.play('digit-' + character)
            elif character.lower() in spelling:
                if character.isupper():
                    agi.play('booking-admin-uppercase-54')
                agi.play(f'email-char-{ord(character.lower())}')
            else:
                agi.play('booking-admin-unicode-54')
                for digit in f'{ord(character):04x}':
                    agi.play('digit-' + digit if digit.isdigit() else f'email-char-{ord(digit)}')


def booking_admin_menu(agi, config, confirmation=BOOKING_CONFIRMATION):
    for _ in range(10):
        choice = agi.option('booking-admin-54', timeout_ms=BOOKING_TIMEOUT_MS)
        if choice in ('', '0'):
            return
        if choice == '1':
            agi.play(reset_booking_confirmation(confirmation))
        elif choice == '2':
            result = confirm_booking(config, confirmation, resend=True)
            agi.play('booking-admin-mail-sent-54' if result == 'confirmed-54' else result)
        elif choice == '3':
            speak_booking_recipients(agi, config.get('booking_mail', {}).get('recipients', ()))


def booking_options(agi, config, confirmation=BOOKING_CONFIRMATION):
    while True:
        confirmed = confirmation.exists()
        prompt = 'already-confirmed-54' if confirmed else 'booking-54'
        choice = agi.option(prompt, timeout_ms=BOOKING_TIMEOUT_MS)
        if choice in ('', '0'):
            return
        if choice == '1':
            agi.play('change-54')
        elif choice == '2':
            agi.play('note-54' if confirmed else 'note-after-confirmation-54')
        elif choice == '3':
            result = confirm_booking(config, confirmation)
            if result != 'already-confirmed-54':
                agi.play(result)
            if result == 'confirmed-54':
                return


def number54_menu(agi, config, admin_attempt=reserve_pin_attempt):
    booking = config['booking_number']
    if not booking:
        agi.play('unavailable')
        return
    prompt = 'greeting-54'
    for _ in range(3):
        entered = agi.read_booking_number(prompt)
        if entered is None:
            break
        if hmac.compare_digest(entered, booking):
            agi.play('booking-number-54')
            for digit in entered:
                agi.play('digit-' + digit)
            booking_options(agi, config)
            break
        admin_hash = config.get('booking_admin_hash')
        if (admin_hash and re.fullmatch(r'[0-9]{4}', entered)
                and admin_attempt(BOOKING_ADMIN_RATE_LIMIT, window=3600, limit=5)
                and hmac.compare_digest(hash_pin(entered, config['booking_admin_salt']), admin_hash)):
            booking_admin_menu(agi, config)
            break
        prompt = 'retry-54'
    else:
        agi.play('invalid-54')
    agi.play('goodbye')


def main():
    os.umask(0o077)
    # Finish recording an SMTP acceptance even when the caller hangs up during dispatch.
    signal.signal(signal.SIGHUP, signal.SIG_IGN if sys.argv[1:] == ['number54'] else lambda *_: sys.exit(0))
    agi = AGI()
    try:
        config = json.loads(CONFIG.read_text())
        if sys.argv[1:] in (['forward', 'annika'], ['forward', 'tobias']):
            forward(agi, config, sys.argv[2])
        elif sys.argv[1:] == ['home']:
            home_menu(agi, config)
        elif sys.argv[1:] == ['public']:
            public_menu(agi, config)
        elif sys.argv[1:] == ['number54']:
            number54_menu(agi, config)
    except (Hangup, BrokenPipeError):
        pass
    except Exception:
        # Never log PINs, phone numbers, token, URLs or exception payloads.
        print('IVR menu failed', file=sys.stderr)
        try:
            agi.play('unavailable')
        except (Hangup, BrokenPipeError):
            pass


if __name__ == '__main__':
    main()
