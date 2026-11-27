"""Cache public reads only. Never persist credentials or retry provider writes."""

import hashlib
import os
import sqlite3
import time
from pathlib import Path
from typing import Any

import requests


class Web:
    def __init__(self, path: Path = Path("cache/http.sqlite3")) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, timeout=10)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, stamp REAL, body BLOB)"
        )
        self.session = requests.Session()
        self.session.headers["User-Agent"] = (
            os.getenv("TRENDPOST_USER_AGENT") or "TrendPost/0.1 (public feeds reader)"
        )

    def get(self, url: str, **params: str) -> bytes:
        key = hashlib.sha256(repr((url, sorted(params.items()))).encode()).hexdigest()
        with self.db:
            self.db.execute("DELETE FROM cache WHERE stamp < ?", (time.time() - 900,))
            row = self.db.execute("SELECT body FROM cache WHERE key=?", (key,)).fetchone()
        if row:
            return row[0]
        # Retrying in application code avoids logging credential-bearing query strings.
        for attempt in range(3):
            try:
                r = self.session.get(url, params=params, timeout=(4, 12))
                if r.status_code not in (500, 502, 503, 504) or attempt == 2:
                    r.raise_for_status()
                    break
            except (requests.ConnectionError, requests.Timeout):
                if attempt == 2:
                    raise ValueError("Source connection timed out or failed.") from None
            time.sleep(0.6 * 2**attempt)
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO cache VALUES(?,?,?)", (key, time.time(), r.content)
            )
        return r.content

    def close(self) -> None:
        self.db.close()
        self.session.close()


def key(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ValueError(f"Set {name} in .env or choose a local provider.")
    return value


def post(
    url: str, payload: dict[str, Any], headers: dict[str, str] | None = None
) -> dict[str, Any]:
    try:
        r = requests.post(
            url, json=payload, headers=headers, timeout=(5, 120), allow_redirects=False
        )
        if not 200 <= r.status_code < 300:
            raise ValueError(
                f"Service returned HTTP {r.status_code}. Check model, access and quota."
            )
        return r.json()
    except requests.RequestException:
        raise ValueError("Service connection failed. Check endpoint and connectivity.") from None
