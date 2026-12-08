"""Daily sync: Garmin -> encrypted docs/data.enc (served by GitHub Pages).

Env (GitHub secrets):
  SETUP          one value from setup_local.py containing the three below
  DATA_KEY       key that encrypts the data; also in the coach's link
  TOKEN_KEY      separate key for the stored Garmin login token (never shared)
  GARMIN_TOKENS  initial login token from setup_local.py (used until state/tokens.enc exists)
  GARMIN_EMAIL / GARMIN_PASSWORD   optional fallback if no MFA
  BACKFILL_DAYS  days to fetch on first run (default 90)
  REFRESH_DAYS   recent days re-fetched every run (default 7)
"""
import datetime as dt
import os
import statistics
import sys
import time
from pathlib import Path

from garminconnect import Garmin

from crypto_util import decrypt, encrypt

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "docs" / "data.enc"
TOKEN_FILE = ROOT / "state" / "tokens.enc"


def env(name, default=None, required=False):
    v = os.environ.get(name, "").strip()
    if not v and required:
        sys.exit(f"Missing secret/env {name}. See README.")
    return v or default


def login(token_key):
    tokens = None
    if TOKEN_FILE.exists():
        try:
            tokens = decrypt(TOKEN_FILE.read_text(), token_key)["tokens"]
        except Exception as e:  # wrong key or corrupt: fall back to secret
            print("Could not read stored token, falling back to secret:", type(e).__name__)
    tokens = tokens or env("GARMIN_TOKENS")
    email, pw = env("GARMIN_EMAIL"), env("GARMIN_PASSWORD")
    if not tokens and not (email and pw):
        sys.exit("No Garmin login available. Run scripts/setup_local.py and set GARMIN_TOKENS.")

    g = Garmin(email, pw) if email and pw else Garmin()
    try:
        g.login(tokens) if tokens else g.login()
    except Exception as e:
        if tokens and email and pw:
            print("Token login failed, trying password:", type(e).__name__)
            g = Garmin(email, pw)
            g.login()
        else:
            raise
    # Save the token only if it changed (refreshed), so hourly runs don't create empty commits.
    new_tokens = g.client.dumps()
    if new_tokens != tokens:
        TOKEN_FILE.parent.mkdir(exist_ok=True)
        TOKEN_FILE.write_text(encrypt({"tokens": new_tokens}, token_key))
    return g


def safe(fn, *a):
    try:
        return fn(*a)
    except Exception as e:
        print(f"  {fn.__name__}{a}: {type(e).__name__}")
        return None


def fetch_day(g, day):
    d = day.isoformat()
    out = {}

    hrv = safe(g.get_hrv_data, d) or {}
    s = (hrv.get("hrvSummary") or {}) if isinstance(hrv, dict) else {}
    if s.get("lastNightAvg"):
        out["hrv"] = round(float(s["lastNightAvg"]), 1)

    sleep = safe(g.get_sleep_data, d) or {}
    hr_vals = [p.get("value") for p in (sleep.get("sleepHeartRate") or []) if isinstance(p, dict)]
    hr_vals = [v for v in hr_vals if isinstance(v, (int, float)) and v > 0]
    if hr_vals:
        out["sleep_min"] = int(min(hr_vals))
        out["sleep_avg"] = round(statistics.mean(hr_vals), 1)
    dto = sleep.get("dailySleepDTO") or {}
    if "sleep_avg" not in out and dto.get("avgHeartRate"):
        out["sleep_avg"] = round(float(dto["avgHeartRate"]), 1)

    summ = safe(g.get_user_summary, d) or {}
    rhr = summ.get("restingHeartRate") or sleep.get("restingHeartRate")
    if rhr:
        out["rhr"] = int(rhr)
    return out


def unpack_setup():
    """SETUP secret = one base64 blob from setup_local.py holding all three values."""
    blob = env("SETUP")
    if not blob:
        return
    import base64, json
    d = json.loads(base64.b64decode(blob.strip()))
    for k in ("DATA_KEY", "TOKEN_KEY", "GARMIN_TOKENS"):
        if d.get(k) and not os.environ.get(k, "").strip():
            os.environ[k] = d[k]


def main():
    unpack_setup()
    data_key = env("DATA_KEY", required=True)
    token_key = env("TOKEN_KEY", required=True)

    history = {"days": {}}
    if DATA_FILE.exists():
        history = decrypt(DATA_FILE.read_text(), data_key)

    today = dt.date.today()
    n = int(env("REFRESH_DAYS", "7")) if history["days"] else int(env("BACKFILL_DAYS", "90"))
    g = login(token_key)

    changed = 0
    for i in range(n - 1, -1, -1):
        day = today - dt.timedelta(days=i)
        rec = fetch_day(g, day)
        print(day, rec)
        prev = history["days"].get(day.isoformat(), {})
        merged = {**prev, **rec}  # a failed call never erases data we already have
        if merged and merged != prev:
            history["days"][day.isoformat()] = merged
            changed += 1
        time.sleep(0.4)

    if changed == 0 and DATA_FILE.exists():
        print("No new data from Garmin yet. Nothing to update.")
        return
    history["updated"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")
    DATA_FILE.parent.mkdir(exist_ok=True)
    DATA_FILE.write_text(encrypt(history, data_key))
    print(f"Done. {changed} day(s) changed, {len(history['days'])} total.")


if __name__ == "__main__":
    main()
