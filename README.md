# envlock — Encrypted .env sharing for teams

Secure your environment variables so they can be safely committed to Git and shared with your team.

## Installation

### One-liner (Windows)

```powershell
# Installs envlock, adds it to your PATH automatically
irm https://raw.githubusercontent.com/katrate/envlock/master/scripts/install.ps1 | iex
```

### Manual (any platform)

```bash
pip install git+https://github.com/katrate/envlock.git
```

## Uninstallation

### One-liner (Windows)

```powershell
irm https://raw.githubusercontent.com/katrate/envlock/master/scripts/uninstall.ps1 | iex
```

### Via CLI (any platform)

```bash
envlock -un
```

Or after already uninstalling, clean PATH remnants manually by removing any `envlock` entries.

## The Problem

`.env` files contain secrets (API keys, DB passwords, tokens) and are always in `.gitignore` — never committed. New team members have to manually copy/paste secrets from a password manager, Slack, or a Notion page. It's slow, error-prone, and un tracked.

## The Solution

**envlock** encrypts your `.env` into a `.env.lock` file that **can** be committed to Git. Team members just run `envlock decrypt`, enter the shared password, and get their `.env` back instantly.

```
┌──────────┐   envlock encrypt    ┌────────────┐   git push   ┌───────────┐
│  .env    │  ──────────────────▶ │ .env.lock  │  ──────────▶ │  GitHub   │
│ (secret) │                      │ (safe to   │               │           │
└──────────┘                      │  commit)   │               └───────────┘
                                  └────────────┘                    │
                                                            git pull │
                                                                    ▼
┌──────────┐   envlock decrypt    ┌────────────┐                   │
│  .env    │  ◀────────────────── │ .env.lock  │  ◀────────────────┘
│ (secret) │                      │            │
└──────────┘                      └────────────┘
```

## How It Works

### Encryption (`.env` → `.env.lock`)

```
Password (prompt)
    │
    ▼
PBKDF2HMAC (SHA-256, 600,000 iterations + random salt)
    │
    ▼
AES-256-GCM encryption
    │
    ▼
.env.lock = [salt (16B) | nonce (12B) | ciphertext | auth_tag (16B)]
                     │           │
              (stored as base64, single line)
```

- **Salt** is random each time — even the same `.env` + same password produces different output
- **Auth tag** acts as integrity check — wrong password fails at the crypto level, no "stored password" to compare against

### Decryption (`.env.lock` → `.env`)

```
Password (prompt) + .env.lock
    │
    ▼
Extract salt, nonce, ciphertext, auth_tag
    │
    ▼
Derive key via PBKDF2 (salt + password)
    │
    ▼
AES-256-GCM decrypt
    │
    ├── auth_tag valid   → .env restored
    └── auth_tag invalid → "Wrong password!"
```

**The password is never stored anywhere.** The `.env.lock` file only contains the encrypted blob. The crypto itself proves whether the password is correct.

## Security

| Feature | Detail |
|---------|--------|
| Algorithm | **AES-256-GCM** (authenticated encryption) |
| Key derivation | **PBKDF2-HMAC-SHA256** with 600,000 iterations |
| Salt | 16 random bytes, unique per encryption |
| Nonce | 12 random bytes, unique per encryption |
| Auth tag | 16 bytes — detects tampering + wrong password |
| Password storage | **Never stored** — zero persistence |

## Commands

### `envlock encrypt`

Reads `.env` from the current directory, prompts for a password (hidden input), and writes `.env.lock`.

```
$ envlock encrypt
Enter password:
Confirm password:
[OK] .env.lock created — commit it safely!
```

- Warns if `.env` is missing or if `.env.lock` already exists (asks before overwriting)

### `envlock decrypt`

Reads `.env.lock`, prompts for the password, and restores `.env`.

```
$ envlock decrypt
Enter password:
[OK] .env restored and .env.lock removed!
```

- Warns if `.env` already exists (asks before overwriting)
- Prints "Wrong password!" if the password doesn't match

### `envlock -un`

Uninstalls envlock and cleans up PATH entries.

```
$ envlock -un
==> Uninstalling envlock...
Found existing installation: envlock 0.1.0
Uninstalling envlock-0.1.0:
  Successfully uninstalled envlock-0.1.0
[OK] Removed envlock entries from your PATH.

  OK envlock has been uninstalled.
```

## Workflow for Teams

### 1. Project owner — set up secrets

```bash
# Your project has a .env with real secrets
echo "DB_PASSWORD=supersecret" > .env
git add .gitignore
echo ".env" >> .gitignore

# Encrypt and commit
envlock encrypt
git add .env.lock
git commit -m "Add encrypted env secrets"
git push
```

### 2. Team member — onboard

```bash
git pull
envlock decrypt
# Enter the password (shared via secure channel)
# .env is ready to use!
```

## File Format (`.env.lock`)

A single line of base64-encoded data:

```
<base64(salt + nonce + ciphertext + auth_tag)>
```

Example:
```
oDh3fF7GqZw8QxRtYvBnMpKyLrCtHjUaWmXcVbNgFdSaPz...
```

This is pure text — **safe to commit**, diff, and review.

## License

MIT
