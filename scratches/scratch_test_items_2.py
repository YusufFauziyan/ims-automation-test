from playwright.sync_api import sync_playwright
import os
from dotenv import load_dotenv

load_dotenv()
BASE_URL = os.getenv("BASE_URL", "http://localhost:3001")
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
    page.goto(f"{BASE_URL}/{LANG}/dashboards/approval", wait_until="networkidle")
    
    p_el = page.locator("p").filter(has_text="Overtime").first
    container_div = p_el.locator("xpath=ancestor::div[contains(@class, 'cursor-pointer')]").first
    
    print("Clicking container div...")
    container_div.click()
    
    try:
        page.wait_for_url("**/approval/overtime**", timeout=5000)
        print("Successfully navigated to:", page.url)
    except Exception as e:
        print("Navigation timeout:", e)
        print("Fallback to direct goto if needed...")
        page.goto(f"{BASE_URL}/{LANG}/dashboards/approval/overtime")
        print("Fallback URL:", page.url)

    browser.close()
