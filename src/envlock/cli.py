import base64
import getpass
import os
import subprocess
import sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


SALT_LEN = 16
NONCE_LEN = 12
AUTH_TAG_LEN = 16
ITERATIONS = 600_000
LOCK_FILE = ".env.lock"
ENV_FILE = ".env"


def _derive_key(password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=ITERATIONS,
    )
    return kdf.derive(password.encode("utf-8"))


def _file_exists(path: str, description: str) -> bool:
    if os.path.exists(path):
        response = input(f"[!] {description} already exists. Overwrite? [y/N] ").strip().lower()
        return response != "y"
    return False


def encrypt():
    if not os.path.exists(ENV_FILE):
        print(f"[X] {ENV_FILE} not found in current directory.")
        sys.exit(1)

    if _file_exists(LOCK_FILE, f"{LOCK_FILE}"):
        print("Cancelled.")
        sys.exit(0)

    password = getpass.getpass("Enter password: ")
    confirm = getpass.getpass("Confirm password: ")
    if password != confirm:
        print("[X] Passwords do not match.")
        sys.exit(1)

    if not password:
        print("[X] Password cannot be empty.")
        sys.exit(1)

    salt = os.urandom(SALT_LEN)
    nonce = os.urandom(NONCE_LEN)
    key = _derive_key(password, salt)

    with open(ENV_FILE, "rb") as f:
        plaintext = f.read()

    aesgcm = AESGCM(key)
    ciphertext = aesgcm.encrypt(nonce, plaintext, None)

    payload = salt + nonce + ciphertext
    encoded = base64.b64encode(payload).decode("ascii")

    with open(LOCK_FILE, "w", encoding="utf-8") as f:
        f.write(encoded + "\n")

    print(f"[OK] {LOCK_FILE} created — commit it safely!")


def decrypt():
    if not os.path.exists(LOCK_FILE):
        print(f"[X] {LOCK_FILE} not found in current directory.")
        sys.exit(1)

    if _file_exists(ENV_FILE, f"{ENV_FILE}"):
        print("Cancelled.")
        sys.exit(0)

    password = getpass.getpass("Enter password: ")
    if not password:
        print("[X] Password cannot be empty.")
        sys.exit(1)

    with open(LOCK_FILE, "r", encoding="utf-8") as f:
        encoded = f.read().strip()

    try:
        payload = base64.b64decode(encoded)
    except Exception:
        print("[X] Corrupted .env.lock file.")
        sys.exit(1)

    if len(payload) < SALT_LEN + NONCE_LEN:
        print("[X] Corrupted .env.lock file (too short).")
        sys.exit(1)

    salt = payload[:SALT_LEN]
    nonce = payload[SALT_LEN : SALT_LEN + NONCE_LEN]
    ciphertext = payload[SALT_LEN + NONCE_LEN :]

    key = _derive_key(password, salt)
    aesgcm = AESGCM(key)

    try:
        plaintext = aesgcm.decrypt(nonce, ciphertext, None)
    except Exception:
        print("[X] Wrong password or corrupted file.")
        sys.exit(1)

    with open(ENV_FILE, "wb") as f:
        f.write(plaintext)

    os.remove(LOCK_FILE)
    print(f"[OK] {ENV_FILE} restored and {LOCK_FILE} removed!")


def uninstall():
    print("==> Uninstalling envlock...")
    result = subprocess.run(
        [sys.executable, "-m", "pip", "uninstall", "envlock", "-y"],
        capture_output=True, text=True
    )
    print(result.stdout)
    if result.returncode != 0:
        print(result.stderr)
        print("[X] Failed to uninstall envlock package.")
        sys.exit(1)

    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        SPGP = 0x0002
        HWND_BROADCAST = 0xFFFF
        WM_SETTINGCHANGE = 0x001A

        user32 = ctypes.windll.user32

        user_path = (
            subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "[Environment]::GetEnvironmentVariable('PATH', 'User')"],
                capture_output=True, text=True
            ).stdout.strip()
        )
        old_paths = [p.rstrip("\\") for p in user_path.split(";")]
        new_paths = [p for p in old_paths if "envlock" not in p.lower()]
        if len(new_paths) != len(old_paths):
            new_path_str = ";".join(new_paths)
            subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 f"[Environment]::SetEnvironmentVariable('PATH', '{new_path_str}', 'User')"],
                capture_output=True
            )
            user32.SendMessageTimeoutW(HWND_BROADCAST, WM_SETTINGCHANGE, SPGP, 0, 0, 5000, None)
            print("[OK] Removed envlock entries from your PATH.")
        else:
            print("[OK] No envlock entries found in PATH.")

    print("")
    print("  OK envlock has been uninstalled.")


def main():
    if len(sys.argv) < 2:
        print("Usage: envlock <encrypt|decrypt|uninstall>")
        sys.exit(1)

    command = sys.argv[1].lower()
    if command in ("encrypt",):
        encrypt()
    elif command in ("decrypt",):
        decrypt()
    elif command in ("-un", "uninstall", "--uninstall"):
        uninstall()
    else:
        print(f"Unknown command: {command}")
        print("Usage: envlock <encrypt|decrypt|uninstall>")
        sys.exit(1)


if __name__ == "__main__":
    main()
