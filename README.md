# ChronoPass

**Generate and rotate strong passwords without storing a single password anywhere.**

ChronoPass is a self-hosted, stateless password generator with a clean web interface. Instead of saving passwords in a database or cloud vault, it deterministically derives the exact same strong password every time from your **site**, **login**, **master passphrase**, **current quarter**, and a private **server pepper**.

---

## Why Use ChronoPass?

- **Nothing to leak or sync:** No database, no browser storage, and no saved passwords on disk.
- **Built-in quarterly rotation:** Passwords automatically roll over each quarter (`2026-Q1`, `2026-Q2`, etc.). When it's time to update a password, **Rotate** mode gives you both your *previous* and *current* password side by side.
- **Instant typo detection:** Every response shows a 2-word **Fingerprint** (e.g. `cobalt-tiger`). If you mistype your master passphrase or start the app with the wrong pepper, the fingerprint changes immediately.
- **Strong passwords by default:** Every password (8–32 characters, default 16) is guaranteed to include uppercase, lowercase, numbers, and web-safe symbols.
- **100% offline-friendly:** The web UI has zero external dependencies and makes no third-party requests.

---

## Quick Start

### Option 1: Docker (Recommended)

**1. Build the image:**
```bash
docker build -t chronopass .
```

**2. First run — generate your personal server pepper:**
```bash
docker run -p 8000:8000 chronopass
```
On first run without `APP_PEPPER`, ChronoPass auto-generates a memorable pepper (e.g. `indigo-nectar-ivory-43`) and prints a one-time backup command in your terminal. **Save that command** so your passwords stay consistent across restarts.

**3. Run with your saved pepper:**
```bash
docker run --restart=on-failure -e APP_PEPPER=your-saved-pepper -p 8000:8000 chronopass
```
*(Add `-d` after `docker run` to run it in the background.)*

**4. Open the app:**  
Go to **http://localhost:8000/** in your browser.

---

### Option 2: Run Locally with Python

```powershell
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# macOS / Linux: source .venv/bin/activate

pip install -r requirements.txt

# Set your pepper (PowerShell)
$env:APP_PEPPER = "your-saved-pepper"
# macOS / Linux: export APP_PEPPER="your-saved-pepper"

uvicorn app:app --reload
```

Open **http://127.0.0.1:8000/** in your browser.

---

## How to Use the App

### Generate a Password
1. Open **http://localhost:8000/** and confirm the top-right badge says **API Online**.
2. Stay on the **Generate** tab.
3. Enter:
   - **Site** (e.g. `github.com`)
   - **Login** (e.g. `you@email.com`)
   - **Master passphrase** (your secret phrase — never saved)
   - **Length** (slide between `8` and `32`, default `16`)
   - **Epoch** *(optional)* — leave blank to automatically use the current UTC quarter (e.g. `2026-Q4`).
4. Click **Generate password**.
5. Check the **Fingerprint** and **Pepper hint**, then click **Copy** (or **Show** to view it).

### Rotate a Password (New Quarter)
When a new quarter starts and you need to update a site's password:
1. Switch to the **Rotate** tab.
2. Fill in the same **Site**, **Login**, and **Master passphrase**, then click **Generate rotation pair**.
3. You'll get two passwords:
   - **Previous password** (e.g. `2026-Q3`) — use this to log in or fill the site's *"Current password"* field.
   - **Current password** (e.g. `2026-Q4`) — paste this into the site's *"New password"* field.

### Everyday Tips
- **Back up your `APP_PEPPER`:** If you change or lose `APP_PEPPER`, ChronoPass will derive different passwords for every site.
- **Memorize your Fingerprint:** Your 2-word fingerprint (like `cobalt-tiger`) only depends on your master passphrase and `APP_PEPPER`. Seeing the same words each time confirms there are no typos.
- **Use Clear when finished:** Clicking **Clear** immediately wipes all fields and derived passwords from the screen.

---

## Security & Privacy

ChronoPass is designed so that even if someone inspects the server or browser, your secrets stay protected:

| Protection | How it works |
| --- | --- |
| **Zero storage** | No database, no logs of passphrases/passwords, and no browser `localStorage`/`sessionStorage`. |
| **Two-factor derivation** | Combines your `passphrase` + server `APP_PEPPER` via domain-separated **HMAC-SHA256** and stretches with **PBKDF2-HMAC-SHA256 (600,000 iterations)**. |
| **No secret exposure** | Raw `APP_PEPPER` is never returned by the API; `pepper_hint` masks the middle (e.g. `in••••••3`). |
| **Browser hardening** | Serves `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, and a strict `Content-Security-Policy` (`default-src 'self'`). |
| **Hardened container** | Minimal `python:3.12-slim` image running as a non-root user (`appuser`) with only `fastapi` and `uvicorn`. |

---

## Using the API Directly

Interactive API documentation is available at **http://localhost:8000/docs**.

| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/` | `GET` | Web UI |
| `/health` | `GET` | Health check (`{"status": "ok"}`) |
| `/generate` | `POST` | Derive a password for the current or specified epoch |
| `/rotate` | `POST` | Derive both the previous and current epoch passwords |

**Example request (`POST /generate` or `POST /rotate`):**
```json
{
  "site": "github.com",
  "login": "you@email.com",
  "passphrase": "your-master-passphrase",
  "epoch": "2026-Q4",
  "length": 16
}
```
*(Both `epoch` and `length` are optional.)*

---

## For Developers

### Project Structure
```text
.
├── engine.py                # Pure Python standard-library crypto & epoch logic
├── app.py                   # FastAPI application, HTTP endpoints, and static serving
├── static/                  # Zero-dependency web UI (index.html, styles.css, app.js)
├── test_app.py              # Crypto & API pytest suite (20 parametrized test cases)
├── test_frontend.py         # Web UI route, asset, and security header tests
├── requirements.txt         # Minimal pinned runtime dependencies
├── requirements_dev.txt     # Test-only dependencies
├── dockerfile               # Non-root production container image
└── .github/workflows/ci.yml # 3-stage DevSecOps CI pipeline
```

### Running Tests
```bash
pip install -r requirements.txt -r requirements_dev.txt
pytest -v
```

### CI Pipeline
Every push or pull request to `main` runs `.github/workflows/ci.yml`:
1. **`test`** — Runs `pytest -v`.
2. **`security`** — Runs **Bandit** (`engine.py`, `app.py`) and **pip-audit** (`requirements.txt`).
3. **`docker-scan`** — Builds the Docker image and scans it with **Trivy** (fails on fixable `HIGH` or `CRITICAL` vulnerabilities).
