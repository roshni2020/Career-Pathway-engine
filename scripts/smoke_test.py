"""Minimal end-to-end smoke test for a running EvidPath API."""

import json
import os
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


BASE_URL = os.environ.get("EVIDPATH_API_URL", "http://127.0.0.1:8000").rstrip("/")


def request(path, method="GET", data=None, token=None):
    body = json.dumps(data).encode() if data is not None else None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = Request(f"{BASE_URL}{path}", data=body, headers=headers, method=method)
    with urlopen(req, timeout=30) as response:
        return response.status, json.load(response)


def main():
    stamp = int(time.time() * 1000)
    email = f"smoke-{stamp}@example.com"
    password = "SmokeTest123!"

    checks = []
    status, health = request("/")
    checks.append(("health", status == 200 and health.get("status") == "running"))

    status, registered = request(
        "/api/register", "POST",
        {"email": email, "name": "Smoke Test", "password": password},
    )
    checks.append(("registration", status == 200 and bool(registered.get("token"))))

    status, logged_in = request(
        "/api/login", "POST", {"email": email, "password": password}
    )
    token = logged_in.get("token")
    checks.append(("login", status == 200 and bool(token)))

    status, roles = request("/api/roles", token=token)
    checks.append(("roles", status == 200 and len(roles.get("roles", [])) > 0))

    query = {"skills": ["Python", "SQL", "Git"], "target_role": "Data Scientist", "explain": False}
    status, gap = request("/api/skill-gap", "POST", query, token)
    checks.append(("skill gap", status == 200 and "match_score" in gap))

    status, roadmap = request(
        "/api/roadmap", "POST", {**query, "n_steps": 3}, token
    )
    checks.append(("roadmap", status == 200 and len(roadmap.get("nodes", [])) >= 2))

    for name, passed in checks:
        print(f"{'PASS' if passed else 'FAIL'}  {name}")
    if not all(passed for _, passed in checks):
        return 1
    print(f"\nEvidPath smoke test passed against {BASE_URL}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"FAIL  {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(1)
