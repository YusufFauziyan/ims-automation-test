# 🧪 IMS — Time Off Automation Test

Playwright + Python automation test for the **Time Off Request** flow on the IMS mobile web app.

---

## 📋 Prerequisites

| Tool    | Version | Install                            |
| ------- | ------- | ---------------------------------- |
| Python  | ≥ 3.9   | [python.org](https://python.org)   |
| Node.js | ≥ 18    | Required for Playwright browsers   |
| IMS App | —       | Running at `http://localhost:3000` |

---

## ⚡ Quick Start

### 1. Create a virtual environment (recommended)

```bash
python -m venv venv
```

Activate it:

```bash
# macOS / Linux
source venv/bin/activate

# Windows (cmd)
venv\Scripts\activate

# Windows (PowerShell)
venv\Scripts\Activate.ps1
```

> **💡 Tip:** You'll see `(venv)` in your terminal prompt when the venv is active.

### 2. Install dependencies

```bash
pip install pytest playwright python-dotenv pytest-html
```

### 3. Install Playwright browsers

```bash
playwright install chromium
```

### 4. Set your access token

Open the `.env` file and paste your `accessToken` cookie value:

```env
ACCESS_TOKEN_USER=<your_token_here>
```

> **💡 How to get the token:**
>
> 1. Open the IMS app in your browser (`http://localhost:3000`)
> 2. Log in normally
> 3. Open **DevTools** → **Application** → **Cookies** → `http://localhost:3000`
> 4. Copy the value of the `accessToken` cookie
> 5. Paste it into `.env`

---

## 🚀 Running the Test

### Run with browser visible (headed mode)

```bash
pytest test_timeoff_request.py --headed -s
```

| Flag       | Purpose                                   |
| ---------- | ----------------------------------------- |
| `--headed` | Opens the browser so you can see the test |
| `-s`       | Shows `print()` output (step-by-step log) |

### Run headless (CI mode)

```bash
pytest test_timeoff_request.py -s
```

---

## 📊 Generating & Viewing HTML Report

### Option 1 — Using `pytest-html` (recommended)

Generate a detailed HTML report with a single command:

```bash
pytest test_timeoff_request.py --headed -s --html=report.html --self-contained-html
```

Then open the report:

```bash
open report.html
```

> On Linux use `xdg-open report.html`, on Windows use `start report.html`.

### Option 2 — Using JUnit XML (for CI/CD)

```bash
pytest test_timeoff_request.py -s --junitxml=report.xml
```

This produces a standard XML report consumable by CI tools (GitLab CI, Jenkins, etc.).

---

## 📸 Screenshots

The test captures screenshots at every key step and saves them to the `screenshots/` folder:

| File                      | Step                                 |
| ------------------------- | ------------------------------------ |
| `01_home_dashboard.png`   | After loading the home dashboard     |
| `02_timeoff_page.png`     | After navigating to Time Off page    |
| `03_request_form.png`     | After opening the request form       |
| `04_form_filled.png`      | After filling all form fields        |
| `05_success_toast.png`    | After submission success toast       |
| `06_timeoff_list.png`     | After returning to Time Off list     |
| `07_month_filtered.png`   | After filtering by the correct month |
| `08_request_verified.png` | Final verification of the request    |
| `09_failure_debug.png`    | Only on failure — full page snapshot |

---

## 📁 Project Structure

```
ims/
├── .env                        # Access token (not committed)
├── test_timeoff_request.py     # Main test file
├── docs/
│   └── timeoff-attachment.png  # Test attachment file
├── screenshots/                # Auto-generated screenshots
│   ├── 01_home_dashboard.png
│   ├── 02_timeoff_page.png
│   └── ...
├── report.html                 # Generated HTML report
└── README.md                   # This file
```

---

## 🔧 Troubleshooting

| Issue                          | Solution                                                                               |
| ------------------------------ | -------------------------------------------------------------------------------------- |
| `ACCESS_TOKEN_USER is not set` | Make sure `.env` file exists and has a valid token                                     |
| Token expired                  | Re-login to the IMS app and copy a fresh `accessToken` cookie                          |
| Browser doesn't open           | Run with `--headed` flag                                                               |
| `TimeoutError` on navigation   | Make sure the IMS app is running at `http://localhost:3000` (`npm run dev -- -p 3000`) |
| Date picker fails              | Dates may fall on holidays/weekends blocked by the app; adjust `_next_weekday()` logic |
| No delegation options          | Ensure the logged-in user has colleagues in the same department                        |
| `pytest: command not found`    | Run `pip install pytest` or use `python -m pytest ...`                                 |

---

## 📝 Example Output

```
[STEP 1] Navigating to home dashboard...
  ✓ Home dashboard loaded
[STEP 2] Tapping 'Time Off' menu item...
  ✓ Time Off page loaded
[STEP 3] Tapping 'Request Time Off' button...
  ✓ Request Time Off form loaded
[STEP 4a] Selecting category 'Cuti Tahunan'...
  ✓ Category 'Cuti Tahunan' selected
[STEP 4b] Selecting date range...
  → Start date: 2026-07-20 (Monday)
  → End date:   2026-07-21 (Tuesday)
  ✓ Date range selected
[STEP 4c] Selecting delegation...
  ✓ Delegation selected: 'John Doe' (index 2/5)
[STEP 4d] Filling in description...
  ✓ Description: 'Automated test - annual leave request 1752742921'
[STEP 4e] Uploading attachment...
  ✓ Attachment uploaded
[STEP 4f] Submitting the form...
[STEP 5] Waiting for success confirmation...
  ✓ Success toast displayed
[STEP 6] Navigating back to Time Off list...
  ✓ Returned to Time Off list page
[STEP 7] Filtering by the correct month...
  ✓ Filtered to month: July 2026
[STEP 8] Verifying submitted request appears in list...
  → Found 1 pending request(s) in the list

✅ TEST PASSED — Time off request submitted and found in the list!
```
# ims-automation-test
