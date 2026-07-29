from playwright.sync_api import sync_playwright
import os
from dotenv import load_dotenv
from pathlib import Path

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
    
    # 1. Start Overtime (09:00)
    print("Clicking Start Overtime...")
    page.locator("#event-start").click()
    page.wait_for_timeout(500)
    # find list items
    item_09 = page.locator(".react-datepicker__time-list-item:text-is('09:00')").first
    print("Item 09:00 exists:", item_09.count())
    if item_09.count() > 0:
        item_09.click()
    page.wait_for_timeout(500)
    
    # 2. Finish Overtime (17:00)
    print("Clicking Finish Overtime...")
    page.locator("#event-finish").click()
    page.wait_for_timeout(500)
    item_17 = page.locator(".react-datepicker__time-list-item:text-is('17:00')").first
    print("Item 17:00 exists:", item_17.count())
    if item_17.count() > 0:
        item_17.click()
    page.wait_for_timeout(500)
    
    # 3. Description
    page.locator("textarea[name='description']").fill("Automation testing - overtime request")
    
    # 4. Attachment
    page.set_input_files("#file-upload", str(ATTACHMENT_PATH))
    page.wait_for_timeout(500)
    
    # Take screenshot before submit
    page.screenshot(path="scratch_overtime_filled.png")
    print("Screenshot saved to scratch_overtime_filled.png")
    
    browser.close()
