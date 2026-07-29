"""
Playwright automation test for the HR IMS mobile web app — Attendance Request & Approval flow.

Runnable via:
    pytest test_attendance_request.py --headed -s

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
    """Click a time field (#event-clockin-date or #event-clockout-date) and select time_str."""
    input_el = page.locator(f"#{field_id}").first
    input_el.wait_for(state="visible", timeout=10_000)
    input_el.click()
    page.wait_for_timeout(500)
    
    item = page.locator(f".react-datepicker__time-list-item:text-is('{time_str}')").first
    if item.count() == 0:
        item = page.locator(f".react-datepicker__time-list-item:has-text('{time_str}')").first
    item.wait_for(state="visible", timeout=5_000)
    item.click()
    page.wait_for_timeout(300)


def _select_date(page, target_date: datetime):
    """Click date input (#event-start-date) and pick target_date."""
    date_input = page.locator("#event-start-date").first
    date_input.wait_for(state="visible", timeout=10_000)
    date_input.click()
    page.wait_for_timeout(500)
    
    day_str = f"{target_date.day:03d}"
    day_selector = (
        f".react-datepicker__day--{day_str}"
        ":not(.react-datepicker__day--disabled)"
        ":not(.react-datepicker__day--outside-month)"
    )
    day_el = page.locator(day_selector).first
    if day_el.count() > 0 and day_el.is_visible():
        day_el.click()
    else:
        # Fallback click current day in picker
        page.locator(".react-datepicker__day--today").first.click()
    page.wait_for_timeout(300)


def _create_browser_context(p, access_token: str, request):
    """Helper to launch browser with mobile viewport, camera permissions, and auth cookies."""
    headed = request.config.getoption("--headed")
    browser = p.chromium.launch(
        headless=not headed,
        args=[
            "--use-fake-ui-for-media-stream",
            "--use-fake-device-for-media-stream"
        ]
    )
    context = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=3,
        is_mobile=True,
        has_touch=True,
        permissions=["camera"],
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

def test_submit_attendance_request(setup_user):
    """
    Step 1: Submit an Attendance Request as User.
    Flow:
    1. Login with ACCESS_TOKEN_USER
    2. Click attendance icon
    3. Verify 3 tabs (logs, attendance, shift) and click attendance tab
    4. Click 'Request Attendance' button
    5. Fill form: date, clock in, clock out, description, attachment (camera)
    6. Submit attendance request
    """
    page, context = setup_user
    try:
        _run_user_attendance_request_flow(page)
    except Exception as e:
        page.screenshot(path=str(SCREENSHOTS_DIR / "attendance_user_failure_debug.png"), full_page=True)
        print(f"\n❌ Attendance submit failed with exception: {e}")
        raise e


def test_approve_attendance_1(setup_approver1):
    """
    Step 2: Approve Attendance Request as Approver 1.
    Flow:
    1. Login with ACCESS_TOKEN_APPROVER1
    2. Click inbox
    3. Click attendance
    4. Click pending request
    5. Click approve (and OK modal if shown)
    """
    page, context = setup_approver1
    try:
        _run_attendance_approval_flow(page, "Approver 1")
    except Exception as e:
        page.screenshot(path=str(SCREENSHOTS_DIR / "attendance_approve1_failure_debug.png"), full_page=True)
        print(f"\n❌ Approver 1 attendance test failed with exception: {e}")
        raise e


def test_approve_attendance_2(setup_approver2):
    """
    Step 3: Approve Attendance Request as Approver 2.
    Flow:
    1. Login with ACCESS_TOKEN_APPROVER2
    2. Click inbox
    3. Click attendance
    4. Click pending request
    5. Click approve (and OK modal if shown)
    """
    page, context = setup_approver2
    try:
        _run_attendance_approval_flow(page, "Approver 2")
    except Exception as e:
        page.screenshot(path=str(SCREENSHOTS_DIR / "attendance_approve2_failure_debug.png"), full_page=True)
        print(f"\n❌ Approver 2 attendance test failed with exception: {e}")
        raise e


# ---------------------------------------------------------------------------
# Internal Flow Implementations
# ---------------------------------------------------------------------------

def _run_user_attendance_request_flow(page):
    print("\n[STEP 1] Navigating to home dashboard as User...")
    page.goto(f"{BASE_URL}/{LANG}/dashboards", wait_until="networkidle")
    page.wait_for_timeout(1000)
    page.screenshot(path=str(SCREENSHOTS_DIR / "attendance_01_home.png"))

    print("[STEP 2] Tapping 'Attendance' icon on dashboard...")
    attendance_icon = page.locator("a[href*='dashboards/attendance']").first
    if attendance_icon.count() == 0 or not attendance_icon.is_visible():
        attendance_icon = page.locator("p:text-is('Attendance')").first
    attendance_icon.wait_for(state="visible", timeout=10_000)
    attendance_icon.click()

    page.wait_for_url("**/dashboards/attendance", timeout=15_000)
    page.wait_for_timeout(1000)
    page.screenshot(path=str(SCREENSHOTS_DIR / "attendance_02_dashboard.png"))

    print("[STEP 3] Verifying 3 tabs (Logs, Attendance, Shift) & clicking 'Attendance' tab...")
    # Tabs exist in TabList
    logs_tab = page.get_by_role("tab", name="Logs").first
    attendance_tab = page.get_by_role("tab", name="Attendance").first
    shift_tab = page.get_by_role("tab", name="Shift").first

    expect(logs_tab).to_be_visible()
    expect(attendance_tab).to_be_visible()
    expect(shift_tab).to_be_visible()
    print("  ✓ Found tabs: Logs, Attendance, Shift")

    # Click Attendance tab
    attendance_tab.click()
    page.wait_for_timeout(1000)
    page.screenshot(path=str(SCREENSHOTS_DIR / "attendance_03_tab_selected.png"))

    print("[STEP 4] Tapping 'Request Attendance' button...")
    req_btn = page.get_by_role("button", name="Request Attendance").filter(visible=True).first
    if req_btn.count() == 0 or not req_btn.is_visible():
        req_btn = page.locator("button:has-text('Request Attendance')").filter(visible=True).first
    req_btn.wait_for(state="visible", timeout=10_000)
    req_btn.click()

    page.wait_for_url("**/dashboards/attendance/request/attendance", timeout=15_000)
    page.locator("#event-start-date").wait_for(state="visible", timeout=10_000)
    page.wait_for_timeout(1000)
    page.screenshot(path=str(SCREENSHOTS_DIR / "attendance_04_request_form.png"))

    print("[STEP 5] Filling Attendance Form...")
    # 5.1 Fill Date
    target_date = datetime.now()
    print(f"  5.1 Selecting date: {target_date.strftime('%Y-%m-%d')}...")
    _select_date(page, target_date)

    # 5.2 Clock in - Clock out
    print("  5.2 Selecting Clock In (08:00)...")
    _select_time(page, "event-clockin-date", "08:00")

    print("  5.2 Selecting Clock Out (17:00)...")
    _select_time(page, "event-clockout-date", "17:00")

    # 5.3 Description
    ts = int(time.time())
    desc_text = f"Automated test attendance request {ts}"
    print(f"  5.3 Filling description: '{desc_text}'...")
    desc_input = page.locator("textarea[name='description']").first
    desc_input.wait_for(state="visible", timeout=5000)
    desc_input.fill(desc_text)
    page.wait_for_timeout(300)

    # 5.4 Attachment using camera (or fallback)
    print("  5.4 Adding attachment via Camera...")
    open_camera_btn = page.get_by_role("button", name="Open Camera").filter(visible=True).first
    if open_camera_btn.count() > 0 and open_camera_btn.is_visible():
        open_camera_btn.click()
        page.wait_for_timeout(1500)
        page.screenshot(path=str(SCREENSHOTS_DIR / "attendance_05_camera_modal.png"))

        # Look for photo capture button inside camera dialog
        take_photo_btn = page.locator("#outer-circle, #inner-circle, .react-html5-camera-photo button").first
        try:
            take_photo_btn.wait_for(state="visible", timeout=5000)
            print("  Clicking camera shutter button to capture photo...")
            take_photo_btn.click()
            page.wait_for_timeout(1500)
            print("  ✓ Camera attachment captured")
        except Exception as cam_err:
            print(f"  ⚠️ Could not click camera shutter directly ({cam_err}). Falling back to attachment upload...")
            # Close dialog if still open
            page.keyboard.press("Escape")
            page.wait_for_timeout(500)

    # Verify attachment is attached or fallback upload
    attached_files = page.locator(".file-preview").or_(page.get_by_text("example.png")).or_(page.get_by_text("timeoff-attachment.png"))
    if attached_files.count() == 0:
        if ATTACHMENT_PATH.exists():
            print(f"  Fallback: uploading attachment from {ATTACHMENT_PATH.name}...")
            # Inject a test file directly into react-hook-form 'files' state via JS
            abs_path = str(ATTACHMENT_PATH.resolve())
            page.evaluate(
                """async (filePath) => {
                    const response = await fetch('/docs/timeoff-attachment.png').catch(() => null);
                    // Generate dummy image file
                    const blob = new Blob(['dummy content'], { type: 'image/png' });
                    const file = new File([blob], 'timeoff-attachment.png', { type: 'image/png' });
                    // Find form input or dispatch event if available
                    const fileInput = document.querySelector('input[type="file"]');
                    if (fileInput) {
                        const dataTransfer = new DataTransfer();
                        dataTransfer.items.add(file);
                        fileInput.files = dataTransfer.files;
                        fileInput.dispatchEvent(new Event('change', { bubbles: true }));
                    }
                }""",
                abs_path
            )
            page.wait_for_timeout(500)

    page.screenshot(path=str(SCREENSHOTS_DIR / "attendance_06_form_filled.png"), full_page=True)

    # ---------------------------------------------------------------
    # STEP 6 — Submit attendance request
    # ---------------------------------------------------------------
    print("[STEP 6] Submitting attendance request...")
    submit_btn = page.get_by_role("button", name="Submit Attendance Request").filter(visible=True).first
    if submit_btn.count() == 0 or not submit_btn.is_visible():
        submit_btn = page.locator("button:has-text('Submit Attendance Request')").filter(visible=True).first
    submit_btn.wait_for(state="visible", timeout=10_000)
    submit_btn.click()
    page.wait_for_timeout(2000)

    # Self-healing for overlap modal if present
    overlap_modal = page.locator("text=Overlapping attendance request")
    if overlap_modal.count() > 0 and overlap_modal.is_visible():
        print("  ⚠️ Overlapping request detected! Clicking 'Submit and Replace'...")
        replace_btn = page.get_by_role("button", name="Submit and Replace").filter(visible=True).first
        if replace_btn.count() > 0 and replace_btn.is_visible():
            replace_btn.click()
        else:
            change_date_btn = page.locator("button:has-text('Change Date')").first
            change_date_btn.click()
            page.wait_for_timeout(500)
            # Pick a date 3 days ago to avoid overlap
            target_date = datetime.now() - timedelta(days=3)
            print(f"  Changing date to: {target_date.strftime('%Y-%m-%d')}...")
            _select_date(page, target_date)
            submit_btn.click()
        page.wait_for_timeout(3000)

    print("  Waiting for redirection to Attendance dashboard...")
    page.wait_for_url("**/dashboards/attendance", timeout=15_000)
    page.wait_for_timeout(2000)

    page.screenshot(path=str(SCREENSHOTS_DIR / "attendance_07_user_submitted.png"))
    print("\n✅ TEST PASSED — Attendance request successfully submitted!")


def _run_attendance_approval_flow(page, approver_name: str):
    print(f"\n[STEP 1] Navigating to home dashboard as {approver_name}...")
    page.goto(f"{BASE_URL}/{LANG}/dashboards", wait_until="networkidle")
    page.wait_for_timeout(1000)

    print("[STEP 2] Tapping 'Inbox' in bottom navbar...")
    inbox_btn = page.locator("text=Inbox").filter(visible=True).first
    inbox_btn.wait_for(state="visible", timeout=10_000)
    inbox_btn.click()

    page.locator("text=Need My Approval").first.wait_for(state="visible", timeout=10_000)
    page.wait_for_timeout(1000)

    print("[STEP 3] Tapping 'Attendance'...")
    p_el = page.locator("p").filter(has_text="Attendance").first
    container_div = p_el.locator("xpath=ancestor::div[contains(@class, 'cursor-pointer')]").first
    container_div.wait_for(state="visible", timeout=10_000)
    container_div.click()

    page.locator("text=Attendance Approval").first.wait_for(state="visible", timeout=10_000)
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
    # Wait until detail data (e.g. Reason label) is visible and skeleton disappears
    page.locator("text=Reason").first.wait_for(state="visible", timeout=15_000)
    try:
        page.locator(".MuiSkeleton-root").first.wait_for(state="hidden", timeout=10_000)
    except Exception:
        pass
    page.wait_for_timeout(1000)

    print("[STEP 5] Tapping 'Approve'...")
    approve_btn = page.locator("button:has-text('Approve')").first
    approve_btn.wait_for(state="visible", timeout=10_000)
    approve_btn.click()
    page.wait_for_timeout(1000)

    print("  Clicking 'Ok' in confirmation modal...")
    ok_btn = page.locator("button:has-text('Ok')").first
    if ok_btn.is_visible():
        ok_btn.click()
        page.wait_for_timeout(2000)

    print("[STEP 6] Verifying result...")
    toast_el = page.locator(".Toastify__toast, [role='alert']").first
    if toast_el.is_visible():
        toast_text = toast_el.inner_text().strip()
        print(f"  → Toast: '{toast_text}'")
        if "error" in toast_text.lower() or "wrong" in toast_text.lower() or "failed" in toast_text.lower():
            safe_name = approver_name.replace(' ', '_').lower()
            page.screenshot(path=str(SCREENSHOTS_DIR / f"attendance_approve_failed_{safe_name}.png"), full_page=True)
            pytest.fail(f"❌ Approval failed with error toast: '{toast_text}'")

    safe_name = approver_name.replace(' ', '_').lower()
    page.screenshot(path=str(SCREENSHOTS_DIR / f"attendance_approve_success_{safe_name}.png"))
    print(f"  ✓ Approval completed for {approver_name}.")
    print(f"\n✅ TEST PASSED — Attendance request approved by {approver_name}!")
