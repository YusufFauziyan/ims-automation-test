from playwright.sync_api import sync_playwright
import os
from dotenv import load_dotenv
from pathlib import Path
from datetime import datetime, timedelta

load_dotenv()
BASE_URL = os.getenv("BASE_URL", "http://localhost:3001")
LANG = "en"
access_token = os.environ.get("ACCESS_TOKEN_USER")
ATTACHMENT_PATH = Path(__file__).parent / "docs" / "timeoff-attachment.png"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=3,
        is_mobile=True,
        has_touch=True,
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.0 Mobile/15E148 Safari/604.1"
    )
    context.add_cookies([{"name": "accessToken", "value": access_token, "url": BASE_URL}])
    page = context.new_page()
    
    page.goto(f"{BASE_URL}/{LANG}/dashboards/overtime/request", wait_until="networkidle")
    
    # Fill form
    page.locator("#event-start").click()
    page.wait_for_timeout(300)
    page.locator(".react-datepicker__time-list-item:text-is('09:00')").first.click()
    page.wait_for_timeout(300)
    
    page.locator("#event-finish").click()
    page.wait_for_timeout(300)
    page.locator(".react-datepicker__time-list-item:text-is('17:00')").first.click()
    page.wait_for_timeout(300)
    
    ts = int(datetime.now().timestamp())
    reason_text = f"Automated test - overtime request {ts}"
    page.locator("textarea[name='description']").fill(reason_text)
    page.set_input_files("#file-upload", str(ATTACHMENT_PATH))
    page.wait_for_timeout(500)
    
    # Submit using visible button
    print("Clicking submit...")
    submit_btn = page.locator("button").filter(has_text="Submit").filter(visible=True).first
    print("Submit text:", submit_btn.inner_text())
    submit_btn.click()
    page.wait_for_timeout(3000)
    
    # Check if overlap dialog appeared
    overlap_modal = page.locator("text=Overlapping overtime request")
    print("Overlap modal count:", overlap_modal.count())
    if overlap_modal.count() > 0 and overlap_modal.is_visible():
        print("Overlap detected! Clicking 'Change Date'...")
        page.locator("button:has-text('Change Date')").first.click()
        page.wait_for_timeout(500)
        
        # Change date to 2 days ago
        target_date = datetime.now() - timedelta(days=2)
        print(f"Selecting date: {target_date.strftime('%Y-%m-%d')}")
        page.locator("#event-start-date").click()
        page.wait_for_timeout(500)
        
        day_str = f"{target_date.day:03d}"
        day_selector = f".react-datepicker__day--{day_str}:not(.react-datepicker__day--disabled):not(.react-datepicker__day--outside-month)"
        page.locator(day_selector).first.click()
        page.wait_for_timeout(500)
        
        print("Submitting again...")
        page.locator("button").filter(has_text="Submit").filter(visible=True).first.click()
        page.wait_for_timeout(3000)
        
    print("Current URL:", page.url)
    browser.close()
