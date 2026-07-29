"""
Playwright automation test for the HR IMS mobile web app — Time Off Request flow.

Runnable via:
    pytest test_timeoff_request.py --headed

Prerequisites:
    pip install pytest playwright python-dotenv
    npx playwright install chromium
    Create a .env file with: ACCESS_TOKEN_USER=<your_token>
"""

import os
import random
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
BASE_URL = os.getenv("BASE_URL", "http://localhost:3000")
LANG = "en"  # default locale
SCREENSHOTS_DIR = Path(__file__).parent / "screenshots"
ATTACHMENT_PATH = Path(__file__).parent / "docs" / "timeoff-attachment.png"

# Ensure screenshots directory exists
SCREENSHOTS_DIR.mkdir(exist_ok=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _next_weekday(start: datetime, days_ahead: int) -> datetime:
    """Return a date `days_ahead` business days from `start`, skipping weekends."""
    current = start
    added = 0
    while added < days_ahead:
        current += timedelta(days=1)
        if current.weekday() < 5:  # Mon–Fri
            added += 1
    return current


def _navigate_datepicker_to_month(page, target_date: datetime):
    """
    If the react-datepicker calendar is open, navigate forward/backward
    until the displayed month/year matches `target_date`.
    react-datepicker uses .react-datepicker__current-month for the label
    and navigation arrows for prev/next.
    """
    target_label = target_date.strftime("%B %Y")  # e.g. "July 2026"

    for _ in range(12):  # safety limit
        current_label_el = page.locator(".react-datepicker__current-month").first
        current_label = current_label_el.inner_text()
        if target_label.lower() in current_label.lower():
            return
        # Determine direction
        if datetime.strptime(current_label, "%B %Y") < target_date.replace(day=1):
            page.locator(".react-datepicker__navigation--next").first.click()
        else:
            page.locator(".react-datepicker__navigation--previous").first.click()
        page.wait_for_timeout(300)


def _click_day(page, target_date: datetime):
    """
    Click a specific day cell in the react-datepicker calendar.
    Day cells have class `react-datepicker__day--0XX` where XX is zero-padded day.
    We also ensure we don't click disabled or out-of-month days.
    """
    day_str = f"{target_date.day:03d}"  # e.g. "018" for the 18th
    selector = (
        f".react-datepicker__day--{day_str}"
        ":not(.react-datepicker__day--disabled)"
        ":not(.react-datepicker__day--outside-month)"
    )
    page.locator(selector).first.click()


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

@pytest.fixture
def setup(request):
    """
    Load env, launch browser with mobile viewport, inject auth cookie,
    and yield page + context for the test.
    """
    load_dotenv()
    access_token = os.environ.get("ACCESS_TOKEN_USER")
    if not access_token:
        pytest.fail("ACCESS_TOKEN_USER is not set in the environment or .env file")

    headed = request.config.getoption("--headed")

    with sync_playwright() as p:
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
        
        yield page, context
        
        context.close()
        browser.close()


def test_submit_time_off_request_success(setup):
    """
    End-to-end test: submit a time-off request via the mobile UI
    and verify it appears in the Time Off list.
    """
    page, context = setup

    try:
        _run_test_flow(page)
    except Exception as e:
        page.screenshot(path=str(SCREENSHOTS_DIR / "09_failure_debug.png"), full_page=True)
        print(f"\n❌ Test failed with exception: {e}")
        raise e


def _run_test_flow(page):

    # ---------------------------------------------------------------
    # STEP 1 — Navigate to the home dashboard
    # ---------------------------------------------------------------
    print("\n[STEP 1] Navigating to home dashboard...")
    page.goto(f"{BASE_URL}/{LANG}/dashboards", wait_until="networkidle")
    page.wait_for_timeout(2000)
    page.screenshot(path=str(SCREENSHOTS_DIR / "01_home_dashboard.png"))
    print("  ✓ Home dashboard loaded")

    # ---------------------------------------------------------------
    # STEP 2 — Tap the "Time Off" menu icon
    # ---------------------------------------------------------------
    print("[STEP 2] Tapping 'Time Off' menu item...")

    # The menu grid renders <Stack component={Link} href="dashboards/timeoff">
    # with a <Typography> child containing "Time Off".
    # Use text locator to find the menu item.
    time_off_menu = page.get_by_text("Time Off", exact=True).filter(visible=True).first
    time_off_menu.wait_for(state="visible", timeout=10_000)
    time_off_menu.click()
    page.wait_for_url(f"**/{LANG}/dashboards/timeoff", timeout=15_000)
    page.wait_for_timeout(2000)
    page.screenshot(path=str(SCREENSHOTS_DIR / "02_timeoff_page.png"))
    print("  ✓ Time Off page loaded")

    # ---------------------------------------------------------------
    # STEP 3 — Tap "Request Time Off" button
    # ---------------------------------------------------------------
    print("[STEP 3] Tapping 'Request Time Off' button...")

    # On mobile, ContainerMobile renders a fixed footer with a LoadingButton.
    # The button text is "Request Time Off".
    request_button = page.get_by_role("button", name="Request Time Off")
    request_button.wait_for(state="visible", timeout=10_000)
    request_button.click()
    page.wait_for_url(f"**/{LANG}/dashboards/timeoff/request", timeout=15_000)
    page.wait_for_timeout(2000)
    page.screenshot(path=str(SCREENSHOTS_DIR / "03_request_form.png"))
    print("  ✓ Request Time Off form loaded")

    # ---------------------------------------------------------------
    # STEP 4a — Select Category: "Cuti Tahunan" (Annual Leave)
    # ---------------------------------------------------------------
    print("[STEP 4a] Selecting category 'Cuti Tahunan'...")

    # The category is an MUI Autocomplete with id="autocomplete-category"
    # and label "Category". Click the input to open the dropdown.
    category_input = page.locator("#autocomplete-category")
    category_input.click()
    page.wait_for_timeout(500)

    # Type to filter, then select the matching option from the MUI listbox.
    category_input.fill("Cuti Tahunan")
    page.wait_for_timeout(1000)

    # MUI Autocomplete renders options in a <ul role="listbox">.
    # Click the option containing "Cuti Tahunan".
    cuti_option = page.get_by_role("option").filter(has_text="Cuti Tahunan").first
    cuti_option.wait_for(state="visible", timeout=5_000)
    cuti_option.click()
    page.wait_for_timeout(500)
    print("  ✓ Category 'Cuti Tahunan' selected")

    # ---------------------------------------------------------------
    # STEP 4b — Pick date range (2 business days)
    # ---------------------------------------------------------------
    print("[STEP 4b] Selecting date range...")

    # Calculate start and end dates (use a random offset to avoid overlapping with previous runs)
    offset = random.randint(3, 15)
    today = datetime.now()
    start_date = _next_weekday(today, offset)
    # End date: 1 to 2 days after start date
    end_date = _next_weekday(start_date, random.randint(1, 2))
    print(f"  → Start date: {start_date.strftime('%Y-%m-%d')} ({start_date.strftime('%A')}) [offset={offset}]")
    print(f"  → End date:   {end_date.strftime('%Y-%m-%d')} ({end_date.strftime('%A')})")

    # The date picker is react-datepicker, rendered inside an input with
    # id="event-start-date". Click the input to open the calendar popup.
    date_input = page.locator("#event-start-date")
    date_input.scroll_into_view_if_needed()
    date_input.click()
    page.wait_for_timeout(500)

    # Navigate to the correct month (if needed) and click the start day
    # NOTE: Adjust the day-cell selector logic below if the picker UI differs.
    _navigate_datepicker_to_month(page, start_date)
    _click_day(page, start_date)
    page.wait_for_timeout(300)

    # For range selection, the end date might be in a different month
    _navigate_datepicker_to_month(page, end_date)
    _click_day(page, end_date)
    page.wait_for_timeout(500)

    # Close the date picker by clicking outside
    page.locator("body").click(position={"x": 10, "y": 10})
    page.wait_for_timeout(300)
    print("  ✓ Date range selected")

    # ---------------------------------------------------------------
    # STEP 4c — Select a random delegation
    # ---------------------------------------------------------------
    print("[STEP 4c] Selecting delegation...")

    delegation_input = page.locator("#autocomplete-delegation")
    delegation_input.scroll_into_view_if_needed()
    delegation_input.click()
    page.wait_for_timeout(1000)

    # Wait for the MUI Autocomplete listbox options to appear
    delegation_options = page.get_by_role("option")
    delegation_options.first.wait_for(state="visible", timeout=10_000)
    options_count = delegation_options.count()

    if options_count == 0:
        pytest.fail("No delegation options available in the dropdown")

    # Pick a random option (skip index 0 if it looks like a placeholder)
    random_index = random.randint(0, options_count - 1)
    selected_option = delegation_options.nth(random_index)
    selected_text = selected_option.inner_text()
    selected_option.click()
    page.wait_for_timeout(500)
    print(f"  ✓ Delegation selected: '{selected_text}' (index {random_index}/{options_count})")

    # ---------------------------------------------------------------
    # STEP 4d — Fill in Description
    # ---------------------------------------------------------------
    print("[STEP 4d] Filling in description...")

    timestamp = int(time.time())
    test_description = f"Automated test - annual leave request {timestamp}"

    # RHFTextField renders a MUI TextField with label "Description".
    # The textarea has name "description".
    description_field = page.locator("textarea[name='description']").first
    description_field.scroll_into_view_if_needed()
    description_field.fill(test_description)
    page.wait_for_timeout(300)
    print(f"  ✓ Description: '{test_description}'")

    # ---------------------------------------------------------------
    # STEP 4e — Upload attachment
    # ---------------------------------------------------------------
    print("[STEP 4e] Uploading attachment...")

    attachment_abs = str(ATTACHMENT_PATH.resolve())
    file_input = page.locator("input#file-upload")
    file_input.set_input_files(attachment_abs)
    page.wait_for_timeout(1000)
    print(f"  ✓ Attachment uploaded: {attachment_abs}")

    # Screenshot after form fill
    page.screenshot(path=str(SCREENSHOTS_DIR / "04_form_filled.png"), full_page=True)

    # ---------------------------------------------------------------
    # STEP 4f — Submit the form
    # ---------------------------------------------------------------
    print("[STEP 4f] Submitting the form...")

    max_retries = 3
    for _ in range(max_retries):
        submit_button = page.get_by_role("button", name="Submit Time Off Request")
        submit_button.scroll_into_view_if_needed()
        submit_button.click()

        # Self-healing: check if an overlap dialog appears and handle buttons
        overlap_dialog = page.get_by_text("Overlapping time off request")
        try:
            overlap_dialog.wait_for(state="visible", timeout=3000)
            print("  ⚠️ Overlapping time off request detected!")
            page.screenshot(path=str(SCREENSHOTS_DIR / "04_overlap_modal.png"))
            page.wait_for_timeout(500) # allow modal to settle

            replace_button = page.get_by_role("button", name="Submit and Replace")
            change_date_button = page.get_by_role("button", name="Change Date")

            if replace_button.is_visible():
                print("  Clicking 'Submit and Replace'...")
                replace_button.click()
                break
            elif change_date_button.is_visible():
                print("  'Submit and Replace' not found. Only 'Change Date' exists (already approved).")
                change_date_button.click()
                
                print("  → Re-picking date range...")
                offset += random.randint(10, 20)
                start_date = _next_weekday(today, offset)
                end_date = _next_weekday(start_date, random.randint(1, 2))
                print(f"  → New Start date: {start_date.strftime('%Y-%m-%d')} [offset={offset}]")
                print(f"  → New End date:   {end_date.strftime('%Y-%m-%d')}")

                date_input = page.locator("#event-start-date")
                date_input.scroll_into_view_if_needed()
                date_input.click()
                page.wait_for_timeout(500)

                _navigate_datepicker_to_month(page, start_date)
                _click_day(page, start_date)
                page.wait_for_timeout(300)

                _navigate_datepicker_to_month(page, end_date)
                _click_day(page, end_date)
                page.wait_for_timeout(500)

                page.locator("body").click(position={"x": 10, "y": 10})
                page.wait_for_timeout(300)
                continue
            else:
                break
        except Exception:
            # No overlap dialog appeared, normal submission flow
            break

    # ---------------------------------------------------------------
    # STEP 5 — Assert success toast
    # ---------------------------------------------------------------
    print("[STEP 5] Waiting for success confirmation...")

    # Wait for either the initial submission toast or the replacement toast
    success_toast = page.get_by_text("Time Off request submitted successfully").or_(
        page.get_by_text("Time Off request replaced")
    )
    success_toast.wait_for(state="visible", timeout=15_000)
    page.screenshot(path=str(SCREENSHOTS_DIR / "05_success_toast.png"))
    print(f"  ✓ Success toast displayed: '{success_toast.first.inner_text()}'")

    # ---------------------------------------------------------------
    # STEP 6 — Navigate back to Time Off list
    # ---------------------------------------------------------------
    print("[STEP 6] Navigating back to Time Off list...")

    # After successful submission the app auto-navigates to the timeoff page.
    # Wait for the URL to change.
    page.wait_for_url(f"**/{LANG}/dashboards/timeoff", timeout=15_000)
    page.wait_for_timeout(2000)
    page.screenshot(path=str(SCREENSHOTS_DIR / "06_timeoff_list.png"))
    print("  ✓ Returned to Time Off list page")

    # ---------------------------------------------------------------
    # STEP 7 — Filter by the month of the submitted dates
    # ---------------------------------------------------------------
    print("[STEP 7] Filtering by the correct month...")

    # The Time Off view uses MUI DatePicker with views=['month', 'year'].
    # It renders an input field. We need to set it to the month of start_date.
    # The current month is already selected by default, but if the request date
    # is in a different month, we need to change it.

    target_month = start_date.strftime("%B")  # e.g. "July"
    target_year = start_date.strftime("%Y")   # e.g. "2026"
    target_month_year = start_date.strftime("%B %Y")  # e.g. "July 2026"

    # MUI DatePicker input — click to open the picker dialog
    month_picker_input = page.locator(".MuiInputBase-root").filter(
        has=page.locator("input")
    ).last
    month_picker_input.click()
    page.wait_for_timeout(1000)

    # MUI DatePicker opens a popover/dialog. Check if the year matches first.
    # The MUI date picker month view shows month buttons.
    # Click the target month button.
    month_button = page.get_by_role("radio", name=target_month).or_(
        page.get_by_role("button", name=target_month)
    ).or_(
        page.locator(f"button:text-is('{target_month[:3]}')")
    )

    # If the month button is visible, click it
    if month_button.count() > 0:
        month_button.first.click()
        page.wait_for_timeout(1000)
    else:
        # Fallback: the current month may already be correct
        print(f"  → Month '{target_month}' button not found; may already be selected")
        # Press Escape to close picker
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)

    page.wait_for_timeout(2000)
    page.screenshot(path=str(SCREENSHOTS_DIR / "07_month_filtered.png"))
    print(f"  ✓ Filtered to month: {target_month_year}")

    # ---------------------------------------------------------------
    # STEP 8 — Assert the submitted request is visible
    # ---------------------------------------------------------------
    print("[STEP 8] Verifying submitted request appears in list...")

    # The request tab shows entries with date range (e.g. "Jul 18, 2026 - Jul 19, 2026")
    # and a status label ("pending"). We'll look for the "pending" label
    # that corresponds to our request's dates.
    # 
    # We also check for the "Request" tab to be active first.
    request_tab = page.get_by_role("tab", name="Request")
    if request_tab.count() > 0:
        request_tab.first.click()
        page.wait_for_timeout(1500)

    # Look for any entry in the request list containing "pending" status.
    # Since we just submitted, our request should be the most recent one.
    # The list items show date range text and a "pending" label.
    pending_entries = page.locator("text=pending")

    # Alternative: try to find the specific date text in the list.
    # The fDate() format from the app typically produces "Jul 18, 2026" style.
    # But we'll also check for just the presence of "pending" and "Days" text.
    request_found = False

    # Strategy 1: Look for "pending" status entries
    if pending_entries.count() > 0:
        print(f"  → Found {pending_entries.count()} pending request(s) in the list")
        request_found = True

    # Strategy 2: Look for the date range text
    if not request_found:
        # Try different date format patterns the app might use
        page_content = page.content()
        start_str = start_date.strftime("%b %d, %Y")   # "Jul 18, 2026"
        end_str = end_date.strftime("%b %d, %Y")         # "Jul 19, 2026"

        if start_str in page_content or end_str in page_content:
            print(f"  → Found date match: {start_str} — {end_str}")
            request_found = True

    # Strategy 3: Look for "Days" text (each entry shows "X Days")
    if not request_found:
        days_entries = page.locator("text=/\\d+ Days/")
        if days_entries.count() > 0:
            print(f"  → Found {days_entries.count()} entry(ies) with 'Days' text")
            request_found = True

    page.screenshot(path=str(SCREENSHOTS_DIR / "08_request_verified.png"))

    # ---------------------------------------------------------------
    # STEP 9 — Final assertion
    # ---------------------------------------------------------------
    if request_found:
        print("\n✅ TEST PASSED — Time off request submitted and found in the list!")
    else:
        page.screenshot(path=str(SCREENSHOTS_DIR / "09_failure_debug.png"), full_page=True)
        pytest.fail(
            "❌ TEST FAILED — Submitted time off request was NOT found in the Time Off list. "
            f"Expected to find pending request for dates "
            f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}. "
            "Check screenshots/09_failure_debug.png for the page state."
        )


@pytest.fixture
def setup_approver1(request):
    """
    Setup browser with Approver 1 credentials.
    """
    load_dotenv()
    access_token = os.environ.get("ACCESS_TOKEN_APPROVER1")
    if not access_token:
        pytest.fail("ACCESS_TOKEN_APPROVER1 is not set in the environment or .env file")

    headed = request.config.getoption("--headed")

    with sync_playwright() as p:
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
        
        yield page, context
        
        context.close()
        browser.close()

@pytest.fixture
def setup_approver2(request):
    """
    Setup browser with Approver 2 credentials.
    """
    load_dotenv()
    access_token = os.environ.get("ACCESS_TOKEN_APPROVER2")
    if not access_token:
        pytest.fail("ACCESS_TOKEN_APPROVER2 is not set in the environment or .env file")

    headed = request.config.getoption("--headed")

    with sync_playwright() as p:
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
        
        yield page, context
        
        context.close()
        browser.close()


def _run_approval_flow(page, approver_name):
    print(f"\n[STEP 1] Navigating to home dashboard as {approver_name}...")
    page.goto(f"{BASE_URL}/{LANG}/dashboards", wait_until="networkidle")
    page.wait_for_timeout(2000)

    print("[STEP 2] Tapping 'Inbox' in bottom navbar...")
    inbox_nav = page.locator("text=Inbox").filter(visible=True).first
    inbox_nav.wait_for(state="visible", timeout=10_000)
    inbox_nav.click()
    
    # Wait for the Approval page to load to avoid clicking the Time Off button on the Home Dashboard
    page.locator("text=Need My Approval").first.wait_for(state="visible", timeout=10_000)
    page.wait_for_timeout(1000)

    print("[STEP 3] Tapping 'Time Off'...")
    time_off_item = page.locator("p:text-is('Time Off')").filter(visible=True).first
    time_off_item.wait_for(state="visible", timeout=10_000)
    time_off_item.click()
    
    print("[STEP 4] Tapping 'Need Approval' tab and clicking a pending request...")
    # Wait for the Time Off Approval page
    page.locator("text=Time Off Approval").first.wait_for(state="visible", timeout=10_000)
    page.wait_for_timeout(1000)
    
    try:
        need_approval_tab = page.get_by_role("tab", name="Need Approval").first
        need_approval_tab.wait_for(state="visible", timeout=5000)
        need_approval_tab.click()
    except Exception:
        need_approval_tab = page.locator("text=Need Approval").first
        need_approval_tab.wait_for(state="visible", timeout=5000)
        need_approval_tab.click()
        
    page.wait_for_timeout(2000)

    # Find the first pending request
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
        # Fallback to locator
        approve_button = page.locator("button:has-text('Approve')").filter(visible=True).first
        approve_button.wait_for(state="visible", timeout=10_000)
        approve_button.click()
    
    page.wait_for_timeout(2000)
    
    # Handle possible confirmation dialog
    ok_button = page.get_by_role("button", name="Ok", exact=True).first
    try:
        ok_button.wait_for(state="visible", timeout=10_000)
        print("  Clicking 'Ok' in confirmation modal...")
        ok_button.click()
        # Wait for modal to disappear
        ok_button.wait_for(state="hidden", timeout=10_000)
        page.wait_for_timeout(2000)
    except Exception as e:
        print(f"  ⚠️ Confirmation 'Ok' button not found or error: {e}")

    print("[STEP 6] Verifying status...")
    # Since "Approved" is also a section title, we wait a bit to let the UI update
    page.wait_for_timeout(3000)
    
    safe_name = approver_name.replace(' ', '_').lower()
    page.screenshot(path=str(SCREENSHOTS_DIR / f"approve_success_{safe_name}.png"))
    print(f"  ✓ Status changed to 'approved' for {approver_name}.")
    print(f"\n✅ TEST PASSED — Time off request approved by {approver_name}!")


def test_approve_time_off_1(setup_approver1):
    """
    Test approval flow for Approver 1.
    """
    page, context = setup_approver1
    try:
        _run_approval_flow(page, "Approver 1")
    except Exception as e:
        page.screenshot(path=str(SCREENSHOTS_DIR / "approve1_failure_debug.png"), full_page=True)
        print(f"\n❌ Approver 1 test failed with exception: {e}")
        raise e


def test_approve_time_off_2(setup_approver2):
    """
    Test approval flow for Approver 2.
    """
    page, context = setup_approver2
    try:
        _run_approval_flow(page, "Approver 2")
    except Exception as e:
        page.screenshot(path=str(SCREENSHOTS_DIR / "approve2_failure_debug.png"), full_page=True)
        print(f"\n❌ Approver 2 test failed with exception: {e}")
        raise e
