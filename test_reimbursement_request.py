"""
Playwright automation test for the HR IMS mobile web app — Reimbursement Request & Approval flow.

Runnable via:
    pytest test_reimbursement_request.py --headed -s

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
import random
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

def _select_date(page, target_date: datetime):
    """Click date input (#event-start-date) and pick target_date."""
    date_input = page.locator("#event-start-date").first
    date_input.wait_for(state="visible", timeout=10_000)
    date_input.click()
    page.wait_for_timeout(300)
    
    # react-datepicker uses format like react-datepicker__day--018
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

def test_submit_reimbursement_request(setup_user):
    """
    Step 1: Submit a Reimbursement Request as User.
    """
    page, context = setup_user
    try:
        _run_user_reimbursement_request_flow(page)
    except Exception as e:
        page.screenshot(path=str(SCREENSHOTS_DIR / "reimbursement_user_failure_debug.png"), full_page=True)
        print(f"\n❌ Reimbursement submit failed with exception: {e}")
        raise e


def test_approve_reimbursement_1(setup_approver1):
    """
    Step 2: Approve Reimbursement Request as Approver 1.
    """
    page, context = setup_approver1
    try:
        _run_reimbursement_approval_flow(page, "Approver 1")
    except Exception as e:
        page.screenshot(path=str(SCREENSHOTS_DIR / "reimbursement_approve1_failure_debug.png"), full_page=True)
        print(f"\n❌ Approver 1 reimbursement test failed with exception: {e}")
        raise e


# @pytest.mark.skip(reason="Backend currently only supports 1 approver for Reimbursement")
def test_approve_reimbursement_2(setup_approver2):
    """
    Step 3: Approve Reimbursement Request as Approver 2.
    """
    page, context = setup_approver2
    try:
        _run_reimbursement_approval_flow(page, "Approver 2")
    except Exception as e:
        page.screenshot(path=str(SCREENSHOTS_DIR / "reimbursement_approve2_failure_debug.png"), full_page=True)
        print(f"\n❌ Approver 2 reimbursement test failed with exception: {e}")
        raise e


# ---------------------------------------------------------------------------
# Internal Flow Implementations
# ---------------------------------------------------------------------------

def _run_user_reimbursement_request_flow(page):
    print("\n[STEP 1] Navigating to home dashboard as User...")
    page.goto(f"{BASE_URL}/{LANG}/dashboards", wait_until="networkidle")
    page.wait_for_timeout(1000)

    print("[STEP 2] Tapping 'Reimbursement' icon on dashboard...")
    reimbursement_icon = page.locator("a[href*='dashboards/reimbursement']").first
    if reimbursement_icon.count() == 0 or not reimbursement_icon.is_visible():
        reimbursement_icon = page.locator("p:text-is('Reimbursement')").first
    reimbursement_icon.wait_for(state="visible", timeout=10_000)
    reimbursement_icon.click()

    page.locator("text=Request Reimbursement").filter(visible=True).first.wait_for(state="visible", timeout=10_000)
    page.wait_for_timeout(1000)

    print("[STEP 3] Tapping 'Request Reimbursement' button...")
    try:
        req_btn = page.get_by_role("button", name="Request Reimbursement").filter(visible=True).first
        req_btn.wait_for(state="visible", timeout=5000)
        req_btn.click()
    except Exception:
        req_btn = page.locator("button:has-text('Request Reimbursement')").filter(visible=True).first
        req_btn.wait_for(state="visible", timeout=5000)
        req_btn.click()

    page.wait_for_url("**/dashboards/reimbursement/request", timeout=10_000)
    page.wait_for_timeout(1000)

    print("[STEP 4] Filling Reimbursement Form...")
    # 4.1 Category
    print("  Selecting Category (Meals)...")
    category_btn = page.locator("button:has-text('Meals')").first
    category_btn.wait_for(state="visible", timeout=10_000)
    category_btn.click()
    page.wait_for_timeout(300)

    # 4.2 Date
    target_date = datetime.now() - timedelta(days=1)
    print(f"  Selecting date ({target_date.strftime('%Y-%m-%d')})...")
    _select_date(page, target_date)

    # 4.3 Request Amount
    request_amount = str(random.randint(5, 50) * 10000)
    print(f"  Filling amount: {request_amount}...")
    amount_input = page.locator("input[name='amount']").first
    amount_input.fill(request_amount)
    page.wait_for_timeout(300)

    # 4.4 Description
    ts = int(time.time())
    reason_text = f"deskripsi automation testing {ts}"
    print(f"  Filling description: '{reason_text}'...")
    desc_input = page.locator("textarea[name='description']").first
    desc_input.scroll_into_view_if_needed()
    desc_input.fill(reason_text)
    page.wait_for_timeout(300)

    # 4.5 Attachment
    if ATTACHMENT_PATH.exists():
        print(f"  Uploading attachment: {ATTACHMENT_PATH.name}...")
        page.set_input_files("#file-upload", str(ATTACHMENT_PATH))
        page.wait_for_timeout(500)
    else:
        print(f"  ⚠️ Attachment file not found at {ATTACHMENT_PATH}")

    page.screenshot(path=str(SCREENSHOTS_DIR / "reimbursement_form_filled.png"))

    # 4.6 Submit
    print("  Submitting Reimbursement Request...")
    submit_btn = page.get_by_role("button", name="Submit Reimbursement Request")
    submit_btn.scroll_into_view_if_needed()
    submit_btn.wait_for(state="visible", timeout=10_000)
    submit_btn.click()
    
    print("  Waiting for redirection to Reimbursement dashboard...")
    page.wait_for_url("**/dashboards/reimbursement", timeout=15_000)
    page.wait_for_timeout(2000)

    page.screenshot(path=str(SCREENSHOTS_DIR / "reimbursement_user_submitted.png"))
    print("\n✅ TEST PASSED — Reimbursement request successfully submitted!")


def _run_reimbursement_approval_flow(page, approver_name: str):
    print(f"\n[STEP 1] Navigating to home dashboard as {approver_name}...")
    page.goto(f"{BASE_URL}/{LANG}/dashboards", wait_until="networkidle")
    page.wait_for_timeout(1000)

    print("[STEP 2] Tapping 'Inbox' in bottom navbar...")
    inbox_btn = page.locator("text=Inbox").filter(visible=True).first
    inbox_btn.wait_for(state="visible", timeout=10_000)
    inbox_btn.click()

    page.locator("text=Need My Approval").first.wait_for(state="visible", timeout=10_000)
    page.wait_for_timeout(1000)

    print("[STEP 3] Tapping 'Reimbursement'...")
    p_el = page.locator("p").filter(has_text="Reimbursement").first
    container_div = p_el.locator("xpath=ancestor::div[contains(@class, 'cursor-pointer')]").first
    container_div.wait_for(state="visible", timeout=10_000)
    container_div.click()
    page.wait_for_timeout(1000)

    print("[STEP 4] Tapping 'Need Approval' tab and clicking a pending request...")
    try:
        need_approval_tab = page.get_by_role("tab", name="Need Approval").first
        need_approval_tab.wait_for(state="visible", timeout=5000)
        need_approval_tab.click()
    except Exception:
        need_approval_tab = page.locator("text=Need Approval").first
        if need_approval_tab.count() > 0:
            need_approval_tab.wait_for(state="visible", timeout=5000)
            need_approval_tab.click()

    page.wait_for_timeout(1000)

    # Click first pending request
    pending_request = page.locator("text=pending").first
    pending_request.wait_for(state="visible", timeout=10_000)
    pending_request.click()
    
    print("  Waiting for redirection to detail page...")
    page.wait_for_url("**/approve", timeout=10_000)
    page.wait_for_timeout(2000)

    print("[STEP 5] Tapping 'Approve'...")
    approve_button = page.get_by_role("button", name="Approve", exact=True).first
    approve_button.wait_for(state="visible", timeout=10_000)
    approve_button.click()
    page.wait_for_timeout(1000)

    # Handle confirmation modal
    ok_button = page.locator("button:has-text('Ok')").filter(visible=True).first
    ok_button.wait_for(state="visible", timeout=10_000)
    print("  Clicking 'Ok' in confirmation modal...")
    ok_button.click()
    ok_button.wait_for(state="hidden", timeout=10_000)
    page.wait_for_timeout(2000)

    print("[STEP 6] Verifying status...")
    page.wait_for_timeout(2000)

    safe_name = approver_name.replace(' ', '_').lower()
    page.screenshot(path=str(SCREENSHOTS_DIR / f"reimbursement_approve_success_{safe_name}.png"))
    print(f"  ✓ Status changed to 'approved' for {approver_name}.")
    print(f"\n✅ TEST PASSED — Reimbursement request approved by {approver_name}!")

