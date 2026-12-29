#!/usr/bin/env python3
"""Generate private PJSIP configuration without logging environment values."""
import os
import json
import re
from pathlib import Path
import sys


def setting(name, default="", required=False):
    value = os.environ.get("ASTERISK_" + name, default)
    if required and (not value or value.startswith("REPLACE_")):
        raise ValueError("ASTERISK_" + name + " must be configured")
    # Prevent config-line injection and ambiguous Asterisk escape sequences.
    if any(ord(c) < 32 for c in value) or "\\" in value:
        raise ValueError("ASTERISK_" + name + " contains unsupported control characters or backslashes")
    return value.replace(";", "\\;")


def registration(name, contact, user, provider, expiration, proxy, *, retry_auth=False):
    # A transient 401 must not disable the secondary line until the next deployment.
    retry = "retry_interval = 600\nauth_rejection_permanent = no\nmax_retries = 5" if retry_auth else "retry_interval = 60"
    return f"""[{name}-registration]
type = registration
transport = transport-udp
outbound_auth = vodafone-auth
server_uri = sip:{provider['REGISTRAR']}
client_uri = sip:{user}@{provider['SIP_DOMAIN']}
contact_user = {contact}
{retry}
forbidden_retry_interval = 600
expiration = {expiration}
{proxy}"""


def render():
    mode = setting("MODE", "local")
    if mode == "local":
        return Path("/etc/asterisk/pjsip.local.conf").read_text()
    if mode != "vodafone":
        raise ValueError("ASTERISK_MODE must be local or vodafone")
    names = ("BIND", "REGISTRAR", "SIP_USER", "SIP_DOMAIN", "AUTH_USERNAME", "SIP_PASSWORD", "INBOUND_SBC")
    v = {name: setting(name, required=True) for name in names}
    if v["INBOUND_SBC"] in ("0.0.0.0/0", "::/0"):
        raise ValueError("ASTERISK_INBOUND_SBC must not allow all sources")
    expiration = setting("REGISTRATION_EXPIRATION", "3600")
    if not expiration.isascii() or not expiration.isdecimal() or not 60 <= int(expiration) <= 86400:
        raise ValueError("ASTERISK_REGISTRATION_EXPIRATION must be 60..86400 seconds")
    dtmf_mode = setting("DTMF_MODE", "auto")
    if dtmf_mode not in ("auto", "auto_info", "rfc4733", "inband", "info"):
        raise ValueError("ASTERISK_DTMF_MODE must be auto, auto_info, rfc4733, inband or info")
    nat = ""
    for env, option in (("LOCAL_NET", "local_net"), ("PUBLIC_IP", "external_signaling_address"), ("PUBLIC_IP", "external_media_address")):
        value = setting(env)
        if value:
            nat += f"{option} = {value}\n"
    proxy = setting("OUTBOUND_PROXY")
    proxy = f"outbound_proxy = sip:{proxy}\\;lr\n" if proxy else ""
    registrations = registration("vodafone", "ivr", v["SIP_USER"], v, expiration, proxy)
    context = "from-vodafone"
    second_user = setting("54_SIP_USER")
    if second_user:
        if second_user.casefold() == v["SIP_USER"].casefold():
            raise ValueError("ASTERISK_54_SIP_USER must differ from ASTERISK_SIP_USER")
        if not setting("54_BOOKING_NUMBER"):
            raise ValueError("ASTERISK_54_BOOKING_NUMBER must be configured")
        registrations += registration("vodafone-54", "ivr-54", second_user, v, expiration, proxy, retry_auth=True)
        context = "from-vodafone-54"
    return f"""[global]
type = global
endpoint_identifier_order = ip
[transport-udp]
type = transport
protocol = udp
bind = {v['BIND']}
{nat}
[vodafone-auth]
type = auth
auth_type = userpass
username = {v['AUTH_USERNAME']}
password = {v['SIP_PASSWORD']}
{registrations}
[vodafone]
type = endpoint
transport = transport-udp
context = {context}
outbound_auth = vodafone-auth
from_user = {v['SIP_USER']}
from_domain = {v['SIP_DOMAIN']}
disallow = all
allow = alaw,ulaw
dtmf_mode = {dtmf_mode}
direct_media = no
rtp_symmetric = yes
force_rport = yes
rewrite_contact = yes
{proxy}
[vodafone-identify]
type = identify
endpoint = vodafone
match = {v['INBOUND_SBC']}
"""


def configure_ari():
    password = setting("DOORBELL_ARI_PASSWORD")
    runtime = Path("/run/asterisk")
    if not password:
        (runtime / "http.conf").write_text("[general]\nenabled=no\n")
        (runtime / "modules.conf").write_text("")
        (runtime / "ari.conf").write_text("[general]\nenabled=no\n")
        return
    if not re.fullmatch(r"[a-zA-Z0-9_-]{32,128}", password):
        raise ValueError("ASTERISK_DOORBELL_ARI_PASSWORD must be 32..128 URL-safe characters")
    (runtime / "http.conf").write_text(
        "[general]\nenabled=yes\nbindaddr=127.0.0.1\nbindport=8088\n"
    )
    (runtime / "ari.conf").write_text(
        "[general]\nenabled=yes\n[doorbellari]\ntype=user\nread_only=no\n"
        f"password={password}\n"
    )
    (runtime / "modules.conf").write_text('#include /etc/asterisk/doorbell-modules.conf\n')


def main():
    os.umask(0o077)
    from menu import build_config, reset_booking_on_deploy
    try:
        config = render()
        menu_config = build_config()
        deploy_id = setting("BOOKING_DEPLOY_ID")
        configure_ari()
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 1
    try:
        reset_booking_on_deploy(deploy_id)
    except OSError:
        print("IVR booking reset failed during deployment", file=sys.stderr)
        return 1
    target = Path("/run/asterisk/pjsip.conf")
    target.write_text(config)
    target.chmod(0o600)
    menu_target = Path("/run/asterisk/menu.json")
    menu_target.write_text(json.dumps(menu_config))
    menu_target.chmod(0o600)
    # Avoid forwarding credentials to Asterisk's process environment.
    for key in list(os.environ):
        if key.startswith("ASTERISK_"):
            del os.environ[key]
    os.execvp("asterisk", ["asterisk", "-f", "-C", "/etc/asterisk/asterisk.conf"])


if __name__ == "__main__":
    sys.exit(main())
