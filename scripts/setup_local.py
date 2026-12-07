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
    print("\n=== Add these three secrets in GitHub: repo > Settings > Secrets and variables > Actions ===\n")
    print("Name:  GARMIN_TOKENS")
    print("Value:", tokens)
    print("\nName:  DATA_KEY")
    print("Value:", key)
    print("\nName:  TOKEN_KEY")
    print("Value:", token_key)
    print("\n=== Link for your coach (keep it private; the part after # is the key) ===\n")
    print(repo_pages_url() + "#" + key)
    print("\nYour password is NOT stored anywhere. Only the login token is.")


if __name__ == "__main__":
    main()
