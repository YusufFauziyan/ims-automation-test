from playwright.sync_api import sync_playwright
import os
from dotenv import load_dotenv

load_dotenv()
BASE_URL = os.getenv("BASE_URL", "http://localhost:3000")
LANG = "en"
access_token = os.environ.get("ACCESS_TOKEN_APPROVER1")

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
    page.goto(f"{BASE_URL}/{LANG}/dashboards", wait_until="networkidle")
    
    # Click Inbox
    inbox_nav = page.get_by_text("Inbox", exact=True).filter(visible=True).first
    if inbox_nav.count() == 0:
        inbox_nav = page.locator("text=Inbox").first
    inbox_nav.click()
    page.wait_for_timeout(2000)
    
    # Dump elements with Time Off
    locs = page.get_by_text("Time Off", exact=True)
    print(f"Found {locs.count()} exact 'Time Off' elements")
    for i in range(locs.count()):
        el = locs.nth(i)
        is_vis = el.is_visible()
        print(f"--- Index {i} (Visible: {is_vis}) ---")
        print(el.evaluate("el => el.outerHTML"))
        
    browser.close()
