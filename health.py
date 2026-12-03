"""Spotify API / Premium watcher, and the status line that ends every log channel message.

Spotify has no endpoint for the Premium status of the developer app's owner, but when it
lapses every official Web API call answers:
  403 Active premium subscription required for the owner of the app. ...
So we make small official calls and look for that answer.

The probes must be routes where private-router has no unofficial ("partner") fallback and
this bot has no cache, otherwise an expired Premium stays hidden. Track search, album tracks
and playlist tracks are not usable for this.

Check by hand: venv/bin/python health.py
"""

import json
import logging
import os
import re
import threading
import time
from datetime import datetime, timezone

import requests

from variables import (
    private_router_token,
    private_router_url,
    spotify_health_interval_seconds,
    spotify_health_recheck_seconds,
)

_STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs", "spotify_health.json")
_PREMIUM_ERROR = "active premium subscription required"
_PROBES = (
    ("track", "/v1/spotify/tracks/get", {"track_id": "11dFghVXANMlKmJXsNCbNl"}),
    ("search", "/v1/spotify/search", {"q": "abba", "type": "album", "limit": 1}),
)
_ATTEMPTS = 5
_ATTEMPT_WAIT = 10

OK = "ok"
UNREACHABLE = "unreachable"  # network, WARP, router, 429 or 5xx: says nothing about Premium
FAILING = "failing"  # Spotify refused the call for a reason other than Premium
EXPIRED = "premium_expired"
_SEVERITY = (OK, UNREACHABLE, FAILING, EXPIRED)

# Same logger as log.py. Not imported from there: log.py imports this file.
_logger = logging.getLogger("spotseek")


def classify(status_code, body):
    """Status for one private-router answer. Spotify's own code is inside the body."""
    if status_code == 200:
        return OK
    if _PREMIUM_ERROR in body.lower():
        return EXPIRED
    match = re.search(r"http status: (\d{3})", body)
    if match and 400 <= int(match.group(1)) < 500 and match.group(1) != "429":
        return FAILING
    return UNREACHABLE


def _probe(path, payload):
    """(status, detail). Only unclear failures are retried; the WARP route often drops calls."""
    detail = ""
    for attempt in range(_ATTEMPTS):
        if attempt:
            time.sleep(_ATTEMPT_WAIT)
        try:
            r = requests.post(
                private_router_url + path,
                headers={"Authorization": f"Bearer {private_router_token}"},
                json=payload,
                timeout=60,
            )
            status, detail = classify(r.status_code, r.text), r.text[:500]
        except requests.RequestException as e:
            status, detail = UNREACHABLE, str(e)[:500]
        if status != UNREACHABLE:
            return status, "" if status == OK else detail
    return UNREACHABLE, detail


def _load_state():
    try:
        with open(_STATE_FILE, encoding="utf-8") as fh:
            state = json.load(fh)
        return state if isinstance(state, dict) else {}
    except (OSError, ValueError):
        return {}


def check_now():
    """Probe Spotify, save the result and return it."""
    previous = _load_state()
    results = {name: _probe(path, payload) for name, path, payload in _PROBES}
    status = max((s for s, _ in results.values()), key=_SEVERITY.index)
    now = int(time.time())
    state = {
        "status": status,
        "checked_at": now,
        "since": previous.get("since", now) if previous.get("status") == status else now,
        "last_ok": now if status == OK else previous.get("last_ok"),
        "failed": [name for name, (s, _) in results.items() if s != OK],
        "details": {name: detail for name, (_, detail) in results.items() if detail},
    }
    tmp = _STATE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, _STATE_FILE)
    _logger.info("spotify health: %s", json.dumps(state, ensure_ascii=False))
    return state


def _utc(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%b %d %H:%M UTC") if ts else "never"


def status_line():
    """One line for the end of every log channel message. Never raises."""
    try:
        state = _load_state()
        status, checked = state.get("status"), state.get("checked_at")
        if status not in _SEVERITY or not checked:
            return "⚪ Spotify API: not checked yet"
        if time.time() - checked > 2 * spotify_health_interval_seconds:
            return f"⚪ Spotify API: watcher is not running, last check {_utc(checked)}"
        if status == OK:
            return f"🟢 Spotify API OK, Premium active (checked {_utc(checked)})"
        if status == EXPIRED:
            return f"🔴 Spotify Premium EXPIRED, renew it (seen since {_utc(state.get('since'))})"
        if status == FAILING:
            failed = ", ".join(state.get("failed") or [])
            return f"🔴 Spotify API failing: {failed}, not a Premium error (since {_utc(state.get('since'))})"
        return f"🟡 Spotify API unreachable, Premium unknown (last OK {_utc(state.get('last_ok'))})"
    except Exception as e:
        _logger.error("spotify health status line failed: %s", e)
        return "⚪ Spotify API: status unknown"


def _seconds_until_due():
    state = _load_state()
    # After a bad result look again sooner, so a renewed Premium turns green quickly.
    interval = (
        spotify_health_interval_seconds if state.get("status") == OK else spotify_health_recheck_seconds
    )
    return state.get("checked_at", 0) + interval - time.time()


def _watch():
    while True:
        try:
            if _seconds_until_due() <= 0:
                check_now()
        except Exception as e:
            _logger.error("spotify health check failed: %s", e)
        time.sleep(60)


def start_watcher():
    """Background thread, so a slow check never holds up downloads."""
    threading.Thread(target=_watch, name="spotify-health", daemon=True).start()


if __name__ == "__main__":
    print(json.dumps(check_now(), ensure_ascii=False, indent=2))
    print(status_line())
