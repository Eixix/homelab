#!/usr/bin/env python3
"""Read-only post-deploy checks. Never print container logs or configuration."""

import json
import re
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def docker(*args):
    result = subprocess.run(
        ["docker", *args], capture_output=True, text=True, check=False, timeout=30
    )
    if result.returncode:
        # Docker errors may contain interpolated configuration or credentials.
        raise RuntimeError("Docker command failed: " + " ".join(args[:2]))
    return result.stdout


def expected_services(services, selection):
    if selection == ["all"]:
        return set(services)
    expected = set()

    def include(name):
        if name in expected:
            return
        if name not in services:
            raise RuntimeError(f"Unknown Compose service: {name}")
        expected.add(name)
        for dependency in services[name].get("depends_on", {}):
            include(dependency)

    for name in selection:
        include(name)
    return expected


def failures(services, expected, containers):
    completed_jobs = {
        name
        for service in services.values()
        for name, dependency in service.get("depends_on", {}).items()
        if dependency.get("condition") == "service_completed_successfully"
    }
    seen = set()
    broken = []
    for container in containers:
        labels = container.get("Config", {}).get("Labels") or {}
        if labels.get("com.docker.compose.oneoff", "false").lower() == "true":
            continue
        service = labels.get("com.docker.compose.service", "unknown")
        seen.add(service)
        name = container["Name"].lstrip("/")
        state = container["State"]
        status = state["Status"]
        health = state.get("Health", {}).get("Status")
        if service in completed_jobs:
            ok = status == "exited" and state.get("ExitCode") == 0
        else:
            ok = status == "running" and not state.get("Paused", False)
            ok = ok and health in (None, "healthy")
        if not ok:
            detail = f"{name} ({service}): {status}"
            if health:
                detail += f", health={health}"
            if status == "exited":
                detail += f", exit_code={state.get('ExitCode')}"
            broken.append(detail)
    broken.extend(f"{name}: missing container" for name in sorted(expected - seen))
    return sorted(broken)


def kitchenowl_route_failure(service):
    rule = service["labels"]["traefik.http.routers.kitchenowl.rule"]
    match = re.fullmatch(r"Host\(`([A-Za-z0-9.-]+)`\)", rule)
    if not match:
        return "KitchenOwl public API: invalid router host"

    url = f"https://{match[1]}/api/openapi"
    request = Request(url, headers={"User-Agent": "Homelab-Deploy-Smoke/1.0"})
    try:
        with urlopen(request, timeout=5) as response:
            if response.status != 200:
                return f"KitchenOwl public API: HTTP {response.status}"
            if response.geturl() != url or response.headers.get_content_type() != "application/json":
                return "KitchenOwl public API: unexpected response"
    except HTTPError as error:
        error.close()
        return f"KitchenOwl public API: HTTP {error.code}"
    except (URLError, OSError):
        return "KitchenOwl public API: HTTPS request failed"
    return None


def main(selection, timeout=180, interval=5):
    config = json.loads(docker("compose", "--env-file", ".env", "--profile", "*", "config", "--format", "json"))
    services = config["services"]
    expected = expected_services(services, selection)
    deadline = time.monotonic() + timeout
    consecutive_passes = 0
    while True:
        ids = docker("ps", "-aq", "--filter", "label=com.docker.compose.project=homelab").split()
        containers = json.loads(docker("inspect", *ids)) if ids else []
        broken = failures(services, expected, containers)
        if expected & {"kitchenowl-front", "kitchenowl-back"}:
            route_failure = kitchenowl_route_failure(services["kitchenowl-front"])
            if route_failure:
                broken.append(route_failure)
        consecutive_passes = 0 if broken else consecutive_passes + 1
        if consecutive_passes >= 3:
            print("Smoke test passed: containers and selected application routes are ready.")
            return 0
        if time.monotonic() >= deadline:
            print("Post-deploy smoke test failed:")
            for detail in broken:
                print(f"- {detail}")
            if not broken:
                print("- Checks did not pass three consecutive times.")
            return 1
        time.sleep(interval)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (RuntimeError, subprocess.TimeoutExpired, ValueError, KeyError) as error:
        print(f"Smoke test could not complete ({type(error).__name__}). Check Docker access and Compose configuration.")
        sys.exit(1)
