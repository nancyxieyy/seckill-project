#!/usr/bin/env python3
"""Register load-test users and write one JWT per line.

Usage: python3 loadtest/prepare_tokens.py [count] [output]
"""

import json
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8080"
PASSWORD = "pass1234"


def post(path, payload):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        BASE + path,
        data=data,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"POST {path} failed: HTTP {exc.code} {body}") from exc


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    output = sys.argv[2] if len(sys.argv) > 2 else "loadtest/tokens.csv"
    tokens = []
    for i in range(1, count + 1):
        nickname = f"lt_user_{i}"
        payload = {"nickname": nickname, "password": PASSWORD}
        post("/api/users/register", payload)
        logged_in = post("/api/users/login", payload)
        token = logged_in.get("data")
        if not token:
            raise SystemExit(f"login for {nickname} did not return a token: {logged_in}")
        tokens.append(token)
        if i % 50 == 0:
            print(f"prepared {i}/{count}", flush=True)
    with open(output, "w", encoding="utf-8") as handle:
        handle.write("\n".join(tokens) + "\n")
    print(f"wrote {len(tokens)} tokens to {output}")


if __name__ == "__main__":
    main()
