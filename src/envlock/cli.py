import base64
import getpass
import os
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


def main():
    if len(sys.argv) < 2:
        print("Usage: envlock <encrypt|decrypt>")
        sys.exit(1)

    command = sys.argv[1].lower()
    if command == "encrypt":
        encrypt()
    elif command == "decrypt":
        decrypt()
    else:
        print(f"Unknown command: {command}")
        print("Usage: envlock <encrypt|decrypt>")
        sys.exit(1)


if __name__ == "__main__":
    main()
