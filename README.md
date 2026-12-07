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

## Setup (about 15 minutes, one time)

### 1. Put this folder on GitHub
Create a new **public** repo on github.com (e.g. `hrv-coach`) with no README. Then on your Mac,
in this folder:

```bash
git remote add origin https://github.com/<your-username>/hrv-coach.git
```
```bash
git push -u origin main
```

### 2. Log in to Garmin once on your Mac
```bash
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
```
```bash
python3 scripts/setup_local.py
```
The script asks for your Garmin email, your password (hidden as you type) and, if your account
uses two-step login, the code Garmin sends you. It then prints **three secrets** and **your
coach's link**. Your password isn't saved anywhere.

### 3. Add the secrets on GitHub
In the repo, go to **Settings → Secrets and variables → Actions → New repository secret** and add
each one exactly as printed:

| Name | What it is |
|---|---|
| `GARMIN_TOKENS` | Garmin login token (not your password) |
| `DATA_KEY` | key that unlocks the data (it's also in the coach's link) |
| `TOKEN_KEY` | key for the stored Garmin token (never share it) |

### 4. Turn on the web page
**Settings → Pages → Build and deployment → Source: Deploy from a branch → `main` / `/docs` → Save.**

### 5. Run the first sync
**Actions → Garmin sync → Run workflow.** The first run pulls the last 90 days (it takes about
a minute). After that, the sync runs every morning at about 07:17 and 10:17 Finnish time.

### 6. Send the link to your coach
It's the link `setup_local.py` printed:
`https://<your-username>.github.io/hrv-coach/#<DATA_KEY>`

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
  `python3 scripts/setup_local.py` again and update `GARMIN_TOKENS` on GitHub. Then delete
  `state/tokens.enc` in the repo so the new token gets used. Keep `DATA_KEY` and `TOKEN_KEY`
  the same, so the coach's link keeps working.
- **The sync stops working completely:** this uses the unofficial
  [`garminconnect`](https://github.com/cyberjunky/python-garminconnect) library, and Garmin
  sometimes changes things. Raise the version in `requirements.txt` and re-run.
- **You want to change the coach's link:** this needs a new `DATA_KEY`, which means
  re-encrypting the data or starting a fresh history. Simplest: set a new `DATA_KEY`, delete
  `docs/data.enc`, run the workflow (it backfills 90 days again), and send the new link.
- GitHub pauses scheduled workflows after 60 days with no repo activity. The daily data commits
  count as activity, so this shouldn't happen while syncing works.
