# 🅿️ SmartPark Pro — Smart Parking Management System

A complete, database-driven parking management web application built with **Flask**, **SQLite**, **Bootstrap 5**, **Chart.js** and **vanilla JavaScript** for an MCA Python hackathon. Every dashboard number, slot status, receipt and charge comes from SQLite — there is no static demo data on the pages.

**GitHub repository:** https://github.com/6382763323/smartpark-pro

**Demo video:** [Watch / download](video/README.md) · [Direct MP4](https://github.com/6382763323/smartpark-pro/raw/main/video/SmartPark_Pro_Demo.mp4) · [Hackathon presentation](presentation/README.md)

---

## ✨ Features

| Feature | Description |
| --- | --- |
| Role-based login | Attendant and Mall Manager accounts, hashed passwords (Werkzeug), sessions |
| Account lockout | 3 consecutive failed logins lock the account with a clear message |
| Attendant dashboard | Live slot statistics, quick entry/exit buttons, activity charts and tables |
| Manager dashboard | Read-only capacity, occupancy, car/bike charts and live parked vehicles |
| Visual parking map | Clickable slot cards with filters and a detail modal |
| Smart allocation | First free slot of the chosen vehicle type is reserved automatically |
| Duplicate prevention | A vehicle already parked cannot be entered again |
| Automatic billing | ₹20 first hour, ₹10 per extra hour, partial hours rounded up, ₹100 cap |
| Printable receipt | Professional billing receipt with print support |
| Parking history | Search by plate, filter by type/date, sort by time, vehicle or amount |
| Live updates | Dashboard statistics are polled from a JSON endpoint every 15 seconds |
| Responsive UI | Dark-navy / white / emerald SaaS design that works on mobile |

---

## ⚙️ Installation (VS Code terminal)

Requirements: **Python 3.9+** (Flask 3 works on 3.8+).

1. Open the `smartpark_pro` folder in VS Code.

2. Create and activate a virtual environment:

   **Windows PowerShell**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
   If PowerShell blocks the script, run:
   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\.venv\Scripts\Activate.ps1
   ```

   **macOS / Linux**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Start the server:
   ```bash
   python app.py
   ```

5. Open **http://127.0.0.1:5000** in your browser.

The SQLite database (`database/smartpark.db`) and all demo data are created automatically on the first run. No migration or manual setup is needed.

> **Port already in use?** Run `python app.py --port 5001` and open `http://127.0.0.1:5001`. The `--port` flag is built into `app.py`.

---

## 🔑 Demo login credentials

| Role | Username | Password | Access |
| --- | --- | --- | --- |
| **Attendant** | `attendant` | `attendant123` | Full parking operations: entry, exit, dashboards, history |
| **Mall Manager** | `manager` | `manager123` | Read-only dashboards, slot map, history and receipts |

You can also click the demo credential chips on the login page to fill the form automatically.

> ⚠️ After 3 wrong password attempts an account is locked. Unlock it with:
> ```bash
> python app.py --unlock attendant
> ```
> (or `python app.py --unlock manager`).

---

## 💰 Parking fee rules

- First hour: **₹20**
- Every additional hour: **₹10**
- Any part of an hour counts as a full hour
- Maximum charge: **₹100**

Examples: 30 min → ₹20 · 1 h → ₹20 · 1 h 30 m → ₹30 · 2 h → ₹30 · 3 h → ₹40 · 10 h → ₹100.

---

## 🗂️ Project structure

```
smartpark_pro/
├── app.py                  # Flask app factory, routes registration, CLI unlock
├── database.py             # SQLite connection, schema and seed data
├── auth.py                 # Login, sessions, lockout and role protection
├── parking.py              # Entry/exit logic, dashboards, history, receipt, API
├── billing.py              # Fee calculation and duration formatting
├── requirements.txt
├── README.md
├── test_smoke.py           # Automated end-to-end workflow tests
├── database/
│   └── smartpark.db        # Created automatically on first run
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── attendant_dashboard.html
│   ├── manager_dashboard.html
│   ├── parking_slots.html
│   ├── vehicle_entry.html
│   ├── vehicle_exit.html
│   ├── parking_history.html
│   ├── receipt.html
│   └── error.html
└── static/
    ├── css/style.css
    ├── js/script.js
    └── images/             # Place custom branding assets here
```

---

## 🧪 Automated testing

Run the included smoke test suite against a temporary database (your main data is untouched):

```bash
python test_smoke.py
```

It covers login success/failure/lockout/unlock, logout protection, car and bike entry, duplicate rejection, full-zone rejection, exit billing (including the ₹100 cap), slot release, dashboard statistics, manager route protection and history filtering.

---

## 🔐 Implementation notes

- Passwords are stored as PBKDF2-SHA256 hashes via `werkzeug.security.generate_password_hash`.
- Entry and exit operations use `BEGIN IMMEDIATE` SQLite transactions with guarded `UPDATE ... WHERE status = 'Free'` statements so a slot can never be double-allocated.
- All SQL uses parameterised queries (`?` placeholders); sort options are whitelisted in Python.
- Manager access is enforced server-side with `@role_required("manager")` on every route — hiding a button is never the only protection.
- The dashboard JSON endpoint (`/api/stats`) is also protected by session authentication.
- Change `SECRET_KEY` for any real deployment by setting the `SMARTPARK_SECRET_KEY` environment variable.

---

## 🚀 Quick demo walkthrough

1. Sign in as **attendant**.
2. Click **Quick Vehicle Entry**, enter `MH12AB1234`, choose **Car**, submit → slot `C01` becomes occupied.
3. Enter `KA01AB1234` as a **Bike** → slot `B01` becomes occupied.
4. Try entering `MH12AB1234` again → rejected as already parked.
5. Open **Vehicle Exit**, pick the car, set the exit time a few hours later, submit → receipt with the calculated fee appears.
6. Print the receipt, then check **Parking History** for the saved record.
7. Sign out, sign in as **manager**, confirm read-only dashboards and that `/entry` / `/exit` are blocked.
