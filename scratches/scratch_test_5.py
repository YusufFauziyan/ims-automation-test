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
    
    # 1. Click Inbox
    page.locator("p:text-is('Inbox')").first.click()
    page.wait_for_timeout(2000)
    
    # 2. Click Time Off
    page.locator("p:text-is('Time Off')").first.click()
    page.wait_for_timeout(2000)
    
    # 3. Click first pending request
    page.locator("text=pending").first.click()
    page.wait_for_timeout(2000)
    
    # Check buttons
    btns = page.get_by_role("button", name="Approve")
    print(f"Role button count: {btns.count()}")
    
    exact_text = page.get_by_text("Approve", exact=True)
    print(f"Exact text count: {exact_text.count()}")
    for i in range(exact_text.count()):
        print(exact_text.nth(i).evaluate("el => el.outerHTML"))
        
    text_approve = page.locator("text=Approve")
    print(f"Text approve count: {text_approve.count()}")
    for i in range(text_approve.count()):
        print(f"Text match {i} tag: " + text_approve.nth(i).evaluate("el => el.tagName"))

    browser.close()
