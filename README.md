# HRV & night heart rate for my coach

This is a private web page showing the last 2–4 weeks (up to 3 months) of:

- **Overnight HRV** (Garmin's "last night average")
- **Night heart rate**: resting HR, lowest HR during sleep, average HR during sleep
- Next to each day: **the average of the previous 7 days** (the day itself isn't included)
- A status flag (OK / Watch / Alert) when HRV is clearly below baseline or resting HR is clearly above it

It syncs from Garmin Connect automatically every morning and costs nothing to run.

**Privacy:** the repository is public (free GitHub Pages hosting requires that), but the data
file is encrypted (AES-256). The key exists only in the part of your coach's link after `#`,
and browsers never send that part to any server. Without the link, `data.enc` is unreadable.
Your Garmin login token is encrypted with a separate key that's never shared with the coach.

---

## Setup (one time, about 5 minutes)

Open **Terminal** on your Mac and paste this one line:

```bash
git clone https://github.com/Arpsi/hrv-coach.git && cd hrv-coach && curl -LsSf https://astral.sh/uv/install.sh | sh && ~/.local/bin/uv run --python 3.12 --with-requirements requirements.txt scripts/setup_local.py
```
(This uses `uv`, which downloads Python 3.12 on its own. The Garmin library needs Python 3.12 or
newer, and macOS ships with 3.9.)

Log in with your Garmin email and password (plus the code, if Garmin sends one). Then follow
the three steps it prints:

- **A.** Add **one** GitHub secret called `SETUP`.
- **B.** Turn on GitHub Pages (main, /docs).
- **C.** Optional: run the first sync now instead of waiting for the next morning.

At the end it prints your coach's link: `https://arpsi.github.io/hrv-coach/#…`

---

## How the numbers are calculated

- **Previous 7-day avg** = the mean of the 7 days *before* that day. It's shown only when at
  least 4 of those 7 nights have data.
- **Status (OK / Watch / Alert):** the day's difference from its 7-day average, divided by your normal day-to-day
  spread (standard deviation over the previous 30 days). HRV counts as worse when lower, resting
  HR when higher.
  - ✓ OK
  - ! Watch: more than 1 SD worse
  - ! Alert: more than 2 SD worse
  - The status shows "–" until there are about 2 weeks of data.

## When something breaks

- **The sync fails with a login error:** Garmin has invalidated the token. Run
  `python3 scripts/setup_local.py` again, replace the `SETUP` secret, delete `docs/data.enc`
  and `state/tokens.enc`, and send the coach the new link it prints.
- **The sync stops working completely:** this uses the unofficial
  [`garminconnect`](https://github.com/cyberjunky/python-garminconnect) library, and Garmin
  sometimes changes things. Raise the version in `requirements.txt` and re-run.
- **You want to change the coach's link:** this needs a new `DATA_KEY`, which means
  re-encrypting the data or starting a fresh history. Simplest: set a new `DATA_KEY`, delete
  `docs/data.enc`, run the workflow (it backfills 90 days again), and send the new link.
- GitHub pauses scheduled workflows after 60 days with no repo activity. The daily data commits
  count as activity, so this shouldn't happen while syncing works.
