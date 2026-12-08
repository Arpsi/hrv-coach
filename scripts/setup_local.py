"""Run once on your Mac.

1. Logs in to Garmin (asks for your MFA code if your account has one).
2. Creates a random encryption key.
3. Prints the two values to paste into GitHub secrets, and your coach's link.

Nothing is sent anywhere except to Garmin's login.
"""
import getpass
import subprocess

from garminconnect import Garmin

from crypto_util import new_key


def _owner_repo():
    url = subprocess.check_output(["git", "remote", "get-url", "origin"], text=True).strip()
    path = url.split("github.com", 1)[1].lstrip(":/").removesuffix(".git")
    return path.split("/", 1)


def repo_url() -> str:
    try:
        user, repo = _owner_repo()
        return f"https://github.com/{user}/{repo}"
    except Exception:
        return "https://github.com/<your-username>/<repo-name>"


def repo_pages_url() -> str:
    try:
        url = subprocess.check_output(["git", "remote", "get-url", "origin"], text=True).strip()
        # git@github.com:user/repo.git or https://github.com/user/repo(.git)
        path = url.split("github.com", 1)[1].lstrip(":/").removesuffix(".git")
        user, repo = path.split("/", 1)
        return f"https://{user.lower()}.github.io/{repo}/"
    except Exception:
        return "https://<your-github-username>.github.io/<repo-name>/"


def main():
    email = input("Garmin email: ").strip()
    password = getpass.getpass("Garmin password (hidden): ")
    g = Garmin(email, password, prompt_mfa=lambda: input("MFA code from Garmin (email/app): ").strip())
    g.login()
    tokens = g.client.dumps()
    name = g.get_full_name() if hasattr(g, "get_full_name") else "ok"
    key = new_key()
    token_key = new_key()

    print("\nLogged in to Garmin as:", name)
    import base64, json
    blob = base64.b64encode(json.dumps({"GARMIN_TOKENS": tokens, "DATA_KEY": key, "TOKEN_KEY": token_key}).encode()).decode()
    print("\n=== STEP A: add ONE secret on GitHub ===")
    print("Open:  " + repo_url() + "/settings/secrets/actions/new")
    print("Name:  SETUP")
    print("Secret (copy the whole line below):\n")
    print(blob)
    print("\n=== STEP B: turn on the web page ===")
    print("Open:  " + repo_url() + "/settings/pages")
    print("Source: Deploy from a branch  ->  Branch: main  ->  Folder: /docs  ->  Save")
    print("\n=== STEP C (optional): sync now instead of tomorrow morning ===")
    print("Open:  " + repo_url() + "/actions/workflows/sync.yml  ->  Run workflow")
    print("\n=== Link for your coach (keep it private; the part after # is the key) ===\n")
    print(repo_pages_url() + "#" + key)
    print("\nYour password is NOT stored anywhere. Only the login token is.")


if __name__ == "__main__":
    main()
