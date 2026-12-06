# 📱 Telegram tdata Bulk Scanner & Auditor

A fast, robust, and automated Python tool to inspect, audit, and verify **Telegram Desktop (`tdata`)** session folders.

It supports **recursive auto-discovery** across nested folder structures (e.g. `hello/session1/telegram/tdata`), connects directly to official Telegram MTProto Datacenters, tests session authorization status with anti-hanging timeouts, and exports findings to formatted console tables, JSON, CSV, and standalone Telethon `.session` files.

---

## 🌟 Key Features

* **🔍 Recursive Bulk Discovery:** Point the scanner to any root directory; it automatically traverses all subdirectories and finds every valid `tdata` folder based on internal cryptographic signatures (`key_data` / `key_datas`).
* **⚡ Anti-Hanging & Smart Timeouts:** When Telegram servers silently drop packets on dead/revoked keys, the scanner enforces strict timeouts (default `4.0s` or customizable via `--timeout`) to prevent the scan from stalling.
* **🛡️ Live Telegram MTProto Verification:** Decrypts the session's internal auth keys and queries Telegram's official datacenters (DC 1 through DC 5) to verify live status.
* **📊 Deep Account Auditing:**
  * User ID, Username, First & Last Name
  * Registered Phone Number
  * Telegram Premium Status (⭐️)
  * Active Linked Devices count (`GetAuthorizationsRequest`)
* **🔄 Session Exporter:** Convert and export active accounts directly into portable `.session` files (compatible with Telethon and Pyrogram userbots/scripts).
* **📁 Multi-Format Reporting:** Export comprehensive scan logs into structured **JSON** and **CSV** files.
* **🔒 Passcode Support:** Seamlessly unlocks local Telegram Desktop app passcodes with `--passcode`.

---

## 📋 Prerequisites

* **Python:** Python 3.10+ (tested up to Python 3.14).
* **Git:** Required by pip to install the open-source decrypter module directly from GitHub.

---

## 🚀 Setup & Installation

### 1. Linux / macOS / GitHub Codespaces

```bash
# 1. Open terminal inside the project folder
cd midnight-mode

# 2. Install dependencies and the `telegram` command globally (no virtual environment required)
pip install -r requirements.txt
pip install -e .

# 3. Launch the interactive CLI from anywhere
telegram
```

### 2. Windows (PowerShell / Command Prompt)

```powershell
# 1. Open PowerShell inside the project folder
cd midnight-mode

# 2. Install dependencies and the `telegram` command directly (no virtual environment required)
pip install -r requirements.txt
pip install -e .

# 3. Launch the interactive CLI
telegram
```

---

## 💻 How to Use

### 0. Interactive Menu (`telegram`)
```bash
telegram
```
*Displays the centered Telegram banner and lets you navigate `/check`, `/renovate`, `/delete`, `/join`, and `/report` with your arrow keys (`↑`/`↓` + `Enter`).*

You can also invoke `/check`, `/renovate`, or `/join` directly:
```bash
telegram check ./tdata_valid
telegram renovate --style mixed --target ./tdata_valid
telegram renovate --style hacker --dry-run
telegram join https://t.me/example
```

### 1. Auto-Scan Current Workspace
```bash
python check_tdata.py
# Or on Linux/macOS:
./check_tdata.py
```
*Recursively searches the current working directory for any nested `tdata` folders and verifies each one.*

### 2. Scan a Specific Parent Folder (Bulk Mode)
```bash
python check_tdata.py /path/to/sessions_folder
```
*Searches `/path/to/sessions_folder` and finds all instances like `sessions/session_01/tdata`, `sessions/group_A/Telegram/tdata`, etc.*

### 3. Check a Single `tdata` Folder Directly
```bash
python check_tdata.py ./my_account/tdata
```

### 4. Fast Scanning for Large Batches
When auditing 100+ sessions, you can lower the timeout to speed up dead session skipping:
```bash
python check_tdata.py ./sessions --timeout 2.5
```

### 5. Export Reports to JSON or CSV
```bash
# Save detailed JSON report
python check_tdata.py ./sessions --json results.json

# Save spreadsheet CSV report
python check_tdata.py ./sessions --csv results.csv

# Both at once
python check_tdata.py ./sessions --json results.json --csv results.csv
```

### 6. Automatically Export Active Sessions to `.session` Files
```bash
python check_tdata.py ./sessions --export-sessions ./valid_sessions
```
*Any account verified as active will automatically have its auth key saved into a reusable `.session` file inside `./valid_sessions`.*

### 7. Unlocking Passcode-Protected Sessions
If your Telegram Desktop instance has a local desktop passcode set:
```bash
python check_tdata.py ./tdata --passcode "YourLocalPassword"
```

---

## 📑 Status Meanings in Output

| Status | Meaning |
| :--- | :--- |
| **`ACTIVE`** (Green) | The account is valid, authorized, and actively connected to Telegram servers. |
| **`UNAUTHENTICATED`** (Yellow) | The `tdata` was saved from a fresh Telegram Desktop install where no user ever logged in (`User ID: 0`). |
| **`UNAUTHORIZED`** (Yellow) | The session was logged out or expired on Telegram's side. |
| **`TIMEOUT`** (Yellow) | The authorization key was revoked/deleted by Telegram. Telegram servers silently drop packets on dead keys; the script safely skips them. |
| **`BANNED`** (Red) | The account phone number has been deleted or permanently banned by Telegram. |
| **`REVOKED`** (Red) | The auth key was explicitly terminated by the user from "Devices / Active Sessions". |
| **`2FA_LOCKED`** (Yellow) | A Two-Step Verification cloud password is required. |
| **`FAILED`** (Red) | The folder is missing required files (e.g. `key_data`), is corrupted, or requires an unknown passcode. |

---

## 🛠️ CLI Options Reference

```text
usage: check_tdata.py [-h] [--timeout TIMEOUT] [--passcode PASSCODE]
                      [--json JSON_FILE] [--csv CSV_FILE]
                      [--export-sessions EXPORT_DIR] [target]

positional arguments:
  target                Root directory to scan recursively, or path to a specific tdata folder (default: current directory).

options:
  -h, --help            Show this help message and exit.
  --timeout TIMEOUT     Connection timeout in seconds per session (default: 4.0s).
  --passcode PASSCODE   Local Telegram Desktop passcode if accounts are locked.
  --json JSON_FILE      File path to save full results as JSON.
  --csv CSV_FILE        File path to save results as CSV.
  --export-sessions EXPORT_DIR
                        Directory to save converted Telethon .session files for active accounts.
```

---

## ❓ Frequently Asked Questions (FAQ)

**Q: Why do some sessions show `TIMEOUT` instead of `UNAUTHORIZED`?**  
**A:** When an authorization key is revoked or blacklisted, Telegram's MTProto servers do not send an error packet—they intentionally drop the connection to prevent attackers from probing session validity. The scanner detects this drop via its `--timeout` setting and marks the session as `TIMEOUT` without stalling your audit.

**Q: Can I use the exported `.session` files in my own Telethon / Pyrogram bots?**  
**A:** Yes! The `--export-sessions` flag exports standard Telethon SQLite `.session` files that you can load directly into `TelegramClient("session_name", api_id, api_hash)`.

**Q: Do I need Telegram API keys to run this?**  
**A:** No. The scanner is pre-configured with official Telegram Desktop client credentials (`api_id: 2040`), allowing it to communicate with MTProto directly.
