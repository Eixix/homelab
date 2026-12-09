#!/usr/bin/env python3
"""Check IVR readiness without exposing SIP configuration in Docker health logs."""
import os
import re
import subprocess
import sys


def cli(command):
    result = subprocess.run(["asterisk", "-rx", command], capture_output=True,
                            text=True, timeout=2, check=True)
    return result.stdout


def healthy(mode, second_line=False):
    if mode not in ("local", "vodafone"):
        return False
    modules = cli("module show")
    for module in ("chan_pjsip.so", "res_agi.so", "app_dial.so", "bridge_simple.so"):
        if not re.search(re.escape(module) + r"[^\n]*\bRunning\b", modules):
            return False
    dialplan = cli("dialplan show ivr")
    if "AGI(/usr/local/bin/menu.py,public)" not in dialplan:
        return False
    if second_line and "AGI(/usr/local/bin/menu.py,number54)" not in dialplan:
        return False
    endpoints = cli("pjsip show endpoints")
    endpoint = "local-test" if mode == "local" else "vodafone"
    if not re.search(r"^\s*Endpoint:\s+" + endpoint + r"\s", endpoints, re.MULTILINE):
        return False
    if mode == "vodafone":
        registrations = cli("pjsip show registrations")
        registered = re.findall(r"^\s*([\w-]+)/\S+[^\S\n]+\S+[^\S\n]+Registered\b",
                                registrations, re.MULTILINE)
        return ("vodafone-registration" in registered
                and (not second_line or "vodafone-54-registration" in registered))
    return True


def main():
    try:
        mode = os.environ.get("ASTERISK_MODE", "local")
        ok = healthy(mode, mode == "vodafone" and bool(os.environ.get("ASTERISK_54_SIP_USER")))
    except (OSError, subprocess.SubprocessError):
        ok = False
    if not ok:
        print("Asterisk IVR is not ready")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
