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
    
    page.on("console", lambda msg: print("CONSOLE:", msg.text))
    page.goto(f"{BASE_URL}/{LANG}/dashboards/overtime/request", wait_until="networkidle")
    
    not_found = page.locator("text=No Approver Found")
    print("Not approver found count:", not_found.count())
    
    # Dump all buttons
    btns = page.locator("button")
    print("All buttons count:", btns.count())
    for i in range(btns.count()):
        b = btns.nth(i)
        print(f"Button {i} (visible: {b.is_visible()}): text='{b.inner_text().strip()}' html={b.evaluate('el => el.outerHTML')}")

    browser.close()
