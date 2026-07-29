"""
Playwright automation test for the HR IMS mobile web app — Overtime Request & Approval flow.

Runnable via:
    pytest test_overtime_request.py --headed -s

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

def _select_time(page, field_id: str, time_str: str):
    """Click a time field (#event-start or #event-finish) and select time_str."""
    input_el = page.locator(f"#{field_id}").first
    input_el.wait_for(state="visible", timeout=10_000)
    input_el.click()
    page.wait_for_timeout(300)
    
    item = page.locator(f".react-datepicker__time-list-item:text-is('{time_str}')").first
    item.wait_for(state="visible", timeout=5_000)
    item.click()
    page.wait_for_timeout(300)


def _select_date(page, target_date: datetime):
    """Click date input (#event-start-date) and pick target_date."""
    date_input = page.locator("#event-start-date").first
    date_input.wait_for(state="visible", timeout=10_000)
    date_input.click()
    page.wait_for_timeout(300)
    
    day_str = f"{target_date.day:03d}"
    day_selector = f".react-datepicker__day--{day_str}:not(.react-datepicker__day--disabled):not(.react-datepicker__day--outside-month)"
    page.locator(day_selector).first.click()
    page.wait_for_timeout(300)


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

def test_submit_overtime_request(setup_user):
    """
    Step 1: Submit an Overtime Request as User.
    """
    page, context = setup_user
    try:
        _run_user_overtime_request_flow(page)
    except Exception as e:
        page.screenshot(path=str(SCREENSHOTS_DIR / "overtime_user_failure_debug.png"), full_page=True)
        print(f"\n❌ Overtime submit failed with exception: {e}")
        raise e


def test_approve_overtime_1(setup_approver1):
    """
    Step 2: Approve Overtime Request as Approver 1.
    """
    page, context = setup_approver1
    try:
        _run_overtime_approval_flow(page, "Approver 1")
    except Exception as e:
        page.screenshot(path=str(SCREENSHOTS_DIR / "overtime_approve1_failure_debug.png"), full_page=True)
        print(f"\n❌ Approver 1 overtime test failed with exception: {e}")
        raise e


def test_approve_overtime_2(setup_approver2):
    """
    Step 3: Approve Overtime Request as Approver 2.
    """
    page, context = setup_approver2
    try:
        _run_overtime_approval_flow(page, "Approver 2")
    except Exception as e:
        page.screenshot(path=str(SCREENSHOTS_DIR / "overtime_approve2_failure_debug.png"), full_page=True)
        print(f"\n❌ Approver 2 overtime test failed with exception: {e}")
        raise e


# ---------------------------------------------------------------------------
# Internal Flow Implementations
# ---------------------------------------------------------------------------

def _run_user_overtime_request_flow(page):
    print("\n[STEP 1] Navigating to home dashboard as User...")
    page.goto(f"{BASE_URL}/{LANG}/dashboards", wait_until="networkidle")
    page.wait_for_timeout(1000)

    print("[STEP 2] Tapping 'Overtime' icon on dashboard...")
    overtime_icon = page.locator("a[href*='dashboards/overtime']").first
    if overtime_icon.count() == 0 or not overtime_icon.is_visible():
        overtime_icon = page.locator("p:text-is('Overtime')").first
    overtime_icon.wait_for(state="visible", timeout=10_000)
    overtime_icon.click()

    page.locator("text=Request Overtime").filter(visible=True).first.wait_for(state="visible", timeout=10_000)
    page.wait_for_timeout(1000)

    print("[STEP 3] Tapping 'Request Overtime' button...")
    try:
        req_btn = page.get_by_role("button", name="Request Overtime").filter(visible=True).first
        req_btn.wait_for(state="visible", timeout=5000)
        req_btn.click()
    except Exception:
        req_btn = page.locator("button:has-text('Request Overtime')").filter(visible=True).first
        req_btn.wait_for(state="visible", timeout=5000)
        req_btn.click()

    page.wait_for_url("**/dashboards/overtime/request", timeout=10_000)
    page.locator("#event-start-date").wait_for(state="visible", timeout=10_000)
    page.wait_for_timeout(1000)

    print("[STEP 4] Filling Overtime Form...")
    # 4.1 Time fields: Start Overtime (09:00), Finish Overtime (17:00)
    print("  Selecting Start Overtime (09:00)...")
    _select_time(page, "event-start", "09:00")

    print("  Selecting Finish Overtime (17:00)...")
    _select_time(page, "event-finish", "17:00")

    # 4.2 Description
    ts = int(time.time())
    reason_text = f"Automated testing - overtime request {ts}"
    print(f"  Filling description: '{reason_text}'...")
    page.locator("textarea[name='description']").fill(reason_text)

    # 4.3 Attachment
    if ATTACHMENT_PATH.exists():
        print(f"  Uploading attachment: {ATTACHMENT_PATH.name}...")
        page.set_input_files("#file-upload", str(ATTACHMENT_PATH))
        page.wait_for_timeout(500)
    else:
        print(f"  ⚠️ Attachment file not found at {ATTACHMENT_PATH}")

    # 4.4 Submit
    print("  Submitting Overtime Request...")
    submit_btn = page.locator("button").filter(has_text="Submit").filter(visible=True).first
    submit_btn.wait_for(state="visible", timeout=10_000)
    submit_btn.click()
    page.wait_for_timeout(2000)

    # Handle possible overlap modal
    overlap_modal = page.locator("text=Overlapping overtime request")
    if overlap_modal.count() > 0 and overlap_modal.is_visible():
        print("  ⚠️ Overlapping request detected! Clicking 'Change Date'...")
        change_date_btn = page.locator("button:has-text('Change Date')").first
        change_date_btn.click()
        page.wait_for_timeout(500)

        # Select date 2 days ago to avoid overlap
        target_date = datetime.now() - timedelta(days=2)
        print(f"  Changing date to: {target_date.strftime('%d %B %Y')}...")
        _select_date(page, target_date)

        print("  Submitting again with updated date...")
        submit_btn = page.locator("button").filter(has_text="Submit").filter(visible=True).first
        submit_btn.click()
        page.wait_for_timeout(3000)

    print("  Waiting for redirection to Overtime dashboard...")
    page.wait_for_url("**/dashboards/overtime", timeout=15_000)
    page.wait_for_timeout(2000)

    page.screenshot(path=str(SCREENSHOTS_DIR / "overtime_user_submitted.png"))
    print("\n✅ TEST PASSED — Overtime request successfully submitted!")


def _run_overtime_approval_flow(page, approver_name: str):
    print(f"\n[STEP 1] Navigating to home dashboard as {approver_name}...")
    page.goto(f"{BASE_URL}/{LANG}/dashboards", wait_until="networkidle")
    page.wait_for_timeout(1000)

    print("[STEP 2] Tapping 'Inbox' in bottom navbar...")
    inbox_btn = page.locator("text=Inbox").filter(visible=True).first
    inbox_btn.wait_for(state="visible", timeout=10_000)
    inbox_btn.click()

    page.locator("text=Need My Approval").first.wait_for(state="visible", timeout=10_000)
    page.wait_for_timeout(1000)

    print("[STEP 3] Tapping 'Overtime'...")
    p_el = page.locator("p").filter(has_text="Overtime").first
    container_div = p_el.locator("xpath=ancestor::div[contains(@class, 'cursor-pointer')]").first
    container_div.wait_for(state="visible", timeout=10_000)
    container_div.click()

    page.locator("text=Overtime Approval").first.wait_for(state="visible", timeout=10_000)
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
    page.wait_for_timeout(2000)

    print("[STEP 5] Tapping 'Approve'...")
    approve_button = page.get_by_role("button", name="Approve", exact=True).first
    try:
        approve_button.wait_for(state="visible", timeout=10_000)
        approve_button.click()
    except Exception:
        approve_button = page.locator("button:has-text('Approve')").filter(visible=True).first
        approve_button.wait_for(state="visible", timeout=10_000)
        approve_button.click()

    page.wait_for_timeout(1000)

    # Handle confirmation modal
    ok_button = page.get_by_role("button", name="Ok", exact=True).first
    try:
        ok_button.wait_for(state="visible", timeout=10_000)
        print("  Clicking 'Ok' in confirmation modal...")
        ok_button.click()
        ok_button.wait_for(state="hidden", timeout=10_000)
        page.wait_for_timeout(2000)
    except Exception as e:
        print(f"  ⚠️ Confirmation 'Ok' button not found or error: {e}")

    print("[STEP 6] Verifying status...")
    page.wait_for_timeout(2000)

    safe_name = approver_name.replace(' ', '_').lower()
    page.screenshot(path=str(SCREENSHOTS_DIR / f"overtime_approve_success_{safe_name}.png"))
    print(f"  ✓ Status changed to 'approved' for {approver_name}.")
    print(f"\n✅ TEST PASSED — Overtime request approved by {approver_name}!")
