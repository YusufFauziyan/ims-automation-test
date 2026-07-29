"""
Playwright automation test for the HR IMS mobile web app — Shift Request & Approval flow.

Runnable via:
    pytest test_shift_request.py --headed -s

Prerequisites:
    pip install pytest playwright python-dotenv
    npx playwright install chromium
    Create a .env file with:
        ACCESS_TOKEN_USER=<token>
        ACCESS_TOKEN_APPROVER1=<token>
        ACCESS_TOKEN_APPROVER2=<token>
"""

import os
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright, expect

# Load environment variables
load_dotenv()

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
BASE_URL = os.getenv("BASE_URL", "http://localhost:3001")
LANG = "en"  # default locale
SCREENSHOTS_DIR = Path(__file__).parent / "screenshots"
ATTACHMENT_PATH = Path(__file__).parent / "docs" / "timeoff-attachment.png"

# Ensure screenshots directory exists
SCREENSHOTS_DIR.mkdir(exist_ok=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _create_browser_context(p, access_token: str, request):
    """Helper to launch browser with mobile viewport and auth cookies."""
    headed = request.config.getoption("--headed")
    browser = p.chromium.launch(headless=not headed)
    context = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=3,
        is_mobile=True,
        has_touch=True,
        user_agent=(
            "Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X) "
            "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.0 "
            "Mobile/15E148 Safari/604.1"
        ),
    )
    context.add_cookies([{"name": "accessToken", "value": access_token, "url": BASE_URL}])
    page = context.new_page()
    page.set_default_timeout(30_000)
    page.on("console", lambda msg: print(f"  [BROWSER CONSOLE] {msg.type}: {msg.text}"))
    return browser, context, page


# ---------------------------------------------------------------------------
# Test Functions & Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def setup_user(request):
    load_dotenv()
    access_token = os.environ.get("ACCESS_TOKEN_USER")
    if not access_token:
        pytest.fail("ACCESS_TOKEN_USER is not set in environment or .env file")
    
    with sync_playwright() as p:
        browser, context, page = _create_browser_context(p, access_token, request)
        yield page, context
        context.close()
        browser.close()


@pytest.fixture
def setup_approver1(request):
    load_dotenv()
    access_token = os.environ.get("ACCESS_TOKEN_APPROVER1")
    if not access_token:
        pytest.fail("ACCESS_TOKEN_APPROVER1 is not set in environment or .env file")
    
    with sync_playwright() as p:
        browser, context, page = _create_browser_context(p, access_token, request)
        yield page, context
        context.close()
        browser.close()


@pytest.fixture
def setup_approver2(request):
    load_dotenv()
    access_token = os.environ.get("ACCESS_TOKEN_APPROVER2")
    if not access_token:
        pytest.fail("ACCESS_TOKEN_APPROVER2 is not set in environment or .env file")
    
    with sync_playwright() as p:
        browser, context, page = _create_browser_context(p, access_token, request)
        yield page, context
        context.close()
        browser.close()


# ---------------------------------------------------------------------------
# Test Flows
# ---------------------------------------------------------------------------

def test_submit_shift_request(setup_user):
    """
    Step 1: Submit a Shift Request as User.
    Flow:
    1. Login with ACCESS_TOKEN_USER
    2. Click attendance icon
    3. Verify 3 tabs (logs, attendance, shift) and click shift tab
    4. Click 'Request Shift' / 'Request Change Shift' button
    5. Fill form: change to, work schedule from - work schedule to, description, attachment
    6. Submit shift request
    """
    page, context = setup_user
    try:
        _run_user_shift_request_flow(page)
    except Exception as e:
        page.screenshot(path=str(SCREENSHOTS_DIR / "shift_user_failure_debug.png"), full_page=True)
        print(f"\n❌ Shift submit failed with exception: {e}")
        raise e


def test_approve_shift_1(setup_approver1):
    """
    Step 2: Approve Shift Request as Approver 1.
    Flow:
    1. Login with ACCESS_TOKEN_APPROVER1
    2. Click inbox
    3. Click shift
    4. Click pending request
    5. Click approve (and OK modal if shown)
    """
    page, context = setup_approver1
    try:
        _run_shift_approval_flow(page, "Approver 1")
    except Exception as e:
        page.screenshot(path=str(SCREENSHOTS_DIR / "shift_approve1_failure_debug.png"), full_page=True)
        print(f"\n❌ Approver 1 shift test failed with exception: {e}")
        raise e


def test_approve_shift_2(setup_approver2):
    """
    Step 3: Approve Shift Request as Approver 2.
    Flow:
    1. Login with ACCESS_TOKEN_APPROVER2
    2. Click inbox
    3. Click shift
    4. Click pending request
    5. Click approve (and OK modal if shown)
    """
    page, context = setup_approver2
    try:
        _run_shift_approval_flow(page, "Approver 2")
    except Exception as e:
        page.screenshot(path=str(SCREENSHOTS_DIR / "shift_approve2_failure_debug.png"), full_page=True)
        print(f"\n❌ Approver 2 shift test failed with exception: {e}")
        raise e


# ---------------------------------------------------------------------------
# Internal Flow Implementations
# ---------------------------------------------------------------------------

def _run_user_shift_request_flow(page):
    print("\n[STEP 1] Navigating to home dashboard as User...")
    page.goto(f"{BASE_URL}/{LANG}/dashboards", wait_until="networkidle")
    page.wait_for_timeout(1000)
    page.screenshot(path=str(SCREENSHOTS_DIR / "shift_01_home.png"))

    print("[STEP 2] Tapping 'Attendance' icon on dashboard...")
    attendance_icon = page.locator("a[href*='dashboards/attendance']").first
    if attendance_icon.count() == 0 or not attendance_icon.is_visible():
        attendance_icon = page.locator("p:text-is('Attendance')").first
    attendance_icon.wait_for(state="visible", timeout=10_000)
    attendance_icon.click()

    page.wait_for_url("**/dashboards/attendance", timeout=15_000)
    page.wait_for_timeout(1000)
    page.screenshot(path=str(SCREENSHOTS_DIR / "shift_02_dashboard.png"))

    print("[STEP 3] Verifying 3 tabs (Logs, Attendance, Shift) & clicking 'Shift' tab...")
    logs_tab = page.get_by_role("tab", name="Logs").first
    attendance_tab = page.get_by_role("tab", name="Attendance").first
    shift_tab = page.get_by_role("tab", name="Shift").first

    expect(logs_tab).to_be_visible()
    expect(attendance_tab).to_be_visible()
    expect(shift_tab).to_be_visible()
    print("  ✓ Found tabs: Logs, Attendance, Shift")

    # Click Shift tab
    shift_tab.click()
    page.wait_for_timeout(1000)
    page.screenshot(path=str(SCREENSHOTS_DIR / "shift_03_tab_selected.png"))

    print("[STEP 4] Tapping 'Request Change Shift' / 'Request Shift' button...")
    req_btn = page.locator("button:has-text('Request')").filter(visible=True).first
    req_btn.wait_for(state="visible", timeout=10_000)
    req_btn.click()

    page.wait_for_url("**/dashboards/attendance/request/shift", timeout=15_000)
    page.locator("#event-start-date").wait_for(state="visible", timeout=10_000)
    page.wait_for_timeout(1000)
    page.screenshot(path=str(SCREENSHOTS_DIR / "shift_04_request_form.png"))

    print("[STEP 5] Filling Shift Form...")

    # 5.1 Fill Change To
    print("  5.1 Selecting 'Change to'...")
    change_to_input = page.locator(".MuiAutocomplete-root").filter(has=page.locator("label:has-text('Change to')")).locator("input").first
    if change_to_input.count() == 0:
        change_to_input = page.get_by_label("Change to").first
    change_to_input.click()
    page.wait_for_timeout(500)

    # Pick first option from MUI Autocomplete listbox
    options = page.get_by_role("option")
    options.first.wait_for(state="visible", timeout=10_000)
    first_opt_text = options.first.inner_text()
    print(f"  Selecting option: '{first_opt_text}'")
    options.first.click()
    page.wait_for_timeout(500)

    # 5.2 Work Schedule From - Work Schedule To
    print("  5.2 Selecting 'Working Schedule (From)'...")
    schedule_from_input = page.locator(".MuiAutocomplete-root").filter(has=page.locator("label:has-text('Working Schedule (From)')")).locator("input").first
    if schedule_from_input.count() == 0:
        schedule_from_input = page.get_by_label("Working Schedule (From)").first
    schedule_from_input.click()
    page.wait_for_timeout(500)

    options = page.get_by_role("option")
    if options.count() > 0 and options.first.is_visible():
        print(f"  Selecting option: '{options.first.inner_text()}'")
        options.first.click()
        page.wait_for_timeout(500)

    print("  5.2 Selecting 'Working Schedule (To)'...")
    schedule_to_input = page.locator(".MuiAutocomplete-root").filter(has=page.locator("label:has-text('Working Schedule (To)')")).locator("input").first
    if schedule_to_input.count() == 0:
        schedule_to_input = page.get_by_label("Working Schedule (To)").first
    schedule_to_input.click()
    page.wait_for_timeout(500)

    options = page.get_by_role("option")
    if options.count() > 0 and options.first.is_visible():
        print(f"  Selecting option: '{options.first.inner_text()}'")
        options.first.click()
        page.wait_for_timeout(500)

    # 5.3 Description
    ts = int(time.time())
    desc_text = f"Automated test shift request {ts}"
    print(f"  5.3 Filling description: '{desc_text}'...")
    desc_input = page.locator("textarea[name='description']").first
    desc_input.wait_for(state="visible", timeout=5000)
    desc_input.fill(desc_text)
    page.wait_for_timeout(300)

    # 5.4 Attachment
    if ATTACHMENT_PATH.exists():
        print(f"  5.4 Uploading attachment from {ATTACHMENT_PATH.name}...")
        page.set_input_files("#file-upload", str(ATTACHMENT_PATH.resolve()))
        page.wait_for_timeout(500)
    else:
        print(f"  ⚠️ Attachment file not found at {ATTACHMENT_PATH}")

    page.screenshot(path=str(SCREENSHOTS_DIR / "shift_05_form_filled.png"), full_page=True)

    # ---------------------------------------------------------------
    # STEP 6 — Submit shift request
    # ---------------------------------------------------------------
    print("[STEP 6] Submitting shift request...")
    submit_btn = page.locator("button:has-text('Submit Shift Request'), button:has-text('Submit Request')").filter(visible=True).first
    submit_btn.wait_for(state="visible", timeout=10_000)
    submit_btn.click()
    page.wait_for_timeout(2000)

    # Self-healing for overlap modal if present
    overlap_modal = page.locator("text=Overlapping shift request")
    if overlap_modal.count() > 0 and overlap_modal.is_visible():
        print("  ⚠️ Overlapping request detected! Clicking 'Submit and Replace'...")
        replace_btn = page.get_by_role("button", name="Submit and Replace").filter(visible=True).first
        if replace_btn.count() > 0 and replace_btn.is_visible():
            replace_btn.click()
        else:
            change_date_btn = page.locator("button:has-text('Change Date')").first
            change_date_btn.click()
            page.wait_for_timeout(500)

        page.wait_for_timeout(3000)

    print("  Waiting for redirection to Attendance dashboard...")
    page.wait_for_url("**/dashboards/attendance", timeout=15_000)
    page.wait_for_timeout(2000)

    page.screenshot(path=str(SCREENSHOTS_DIR / "shift_06_user_submitted.png"))
    print("\n✅ TEST PASSED — Shift request successfully submitted!")


def _run_shift_approval_flow(page, approver_name: str):
    print(f"\n[STEP 1] Navigating to home dashboard as {approver_name}...")
    page.goto(f"{BASE_URL}/{LANG}/dashboards", wait_until="networkidle")
    page.wait_for_timeout(1000)

    print("[STEP 2] Tapping 'Inbox' in bottom navbar...")
    inbox_btn = page.locator("text=Inbox").filter(visible=True).first
    inbox_btn.wait_for(state="visible", timeout=10_000)
    inbox_btn.click()

    page.locator("text=Need My Approval").first.wait_for(state="visible", timeout=10_000)
    page.wait_for_timeout(1000)

    print("[STEP 3] Tapping 'Shift'...")
    p_el = page.locator("p").filter(has_text="Shift").first
    container_div = p_el.locator("xpath=ancestor::div[contains(@class, 'cursor-pointer')]").first
    container_div.wait_for(state="visible", timeout=10_000)
    container_div.click()

    page.locator("text=Shift Approval").first.wait_for(state="visible", timeout=10_000)
    page.wait_for_timeout(1000)

    print("[STEP 4] Tapping 'Need Approval' tab and clicking a pending request...")
    try:
        need_approval_tab = page.get_by_role("tab", name="Need Approval").first
        need_approval_tab.wait_for(state="visible", timeout=5000)
        need_approval_tab.click()
    except Exception:
        need_approval_tab = page.locator("text=Need Approval").first
        need_approval_tab.wait_for(state="visible", timeout=5000)
        need_approval_tab.click()

    page.wait_for_timeout(1000)

    # Click first pending request
    pending_request = page.locator("text=pending").first
    pending_request.wait_for(state="visible", timeout=10_000)
    pending_request.click()

    print("  Waiting for request detail data to finish loading...")
    page.locator("text=Reason").or_(page.locator("text=Shift")).first.wait_for(state="visible", timeout=15_000)
    try:
        page.locator(".MuiSkeleton-root").first.wait_for(state="hidden", timeout=10_000)
    except Exception:
        pass
    page.wait_for_timeout(1000)

    print("[STEP 5] Tapping 'Approve'...")
    approve_button = page.get_by_role("button", name="Approve", exact=True).first
    try:
        approve_button.wait_for(state="visible", timeout=10_000)
        approve_button.click()
    except Exception:
        # Fallback to locator
        approve_button = page.locator("button:has-text('Approve')").filter(visible=True).first
        approve_button.wait_for(state="visible", timeout=10_000)
        approve_button.click()

    page.wait_for_timeout(2000)

    # Handle possible confirmation dialog
    ok_button = page.get_by_role("button", name="Ok", exact=True).first
    ok_button.wait_for(state="visible", timeout=10_000)
    print("  Clicking 'Ok' in confirmation modal...")
    ok_button.click()
    ok_button.wait_for(state="hidden", timeout=10_000)
    page.wait_for_timeout(1000)

    print("[STEP 6] Waiting for toast notification...")
    safe_name = approver_name.replace(' ', '_').lower()
    toast_el = page.locator(".Toastify__toast-body, .Toastify__toast").first
    try:
        toast_el.wait_for(state="visible", timeout=15_000)
        toast_text = toast_el.inner_text().strip()
        print(f"  → Toast received: '{toast_text}'")

        if "error" in toast_text.lower() or "wrong" in toast_text.lower() or "failed" in toast_text.lower():
            page.screenshot(path=str(SCREENSHOTS_DIR / f"shift_approve_failed_{safe_name}.png"), full_page=True)
            pytest.fail(f"❌ Approval failed with error toast: '{toast_text}'")
        else:
            page.screenshot(path=str(SCREENSHOTS_DIR / f"shift_approve_success_{safe_name}.png"))
            print(f"  ✓ Success toast displayed for {approver_name}.")
            print(f"\n✅ TEST PASSED — Shift request approved by {approver_name}!")
    except pytest.fail.Exception:
        raise
    except Exception as e:
        page.screenshot(path=str(SCREENSHOTS_DIR / f"shift_approve_timeout_{safe_name}.png"), full_page=True)
        pytest.fail(f"❌ Approval by {approver_name} FAILED: Toast notification did not appear within timeout. Details: {e}")
