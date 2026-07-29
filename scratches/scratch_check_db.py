from playwright.sync_api import sync_playwright
import os
from dotenv import load_dotenv

load_dotenv()
BASE_URL = os.getenv("BASE_URL", "http://localhost:3001")
LANG = "en"
access_token = os.environ.get("ACCESS_TOKEN_USER")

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
    
    # Listen to API requests and responses
    page.on("request", lambda req: print("REQ:", req.method, req.url) if "/api/" in req.url else None)
    page.on("response", lambda res: print("RES:", res.status, res.url) if "/api/" in res.url else None)
    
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
    
    page.locator("textarea[name='description']").fill("Automated test - overtime request debug")
    
    # Submit using visible button
    print("Clicking submit...")
    submit_btn = page.locator("button").filter(has_text="Submit").filter(visible=True).first
    submit_btn.click()
    page.wait_for_timeout(3000)

    browser.close()
