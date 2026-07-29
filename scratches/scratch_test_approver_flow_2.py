from playwright.sync_api import sync_playwright
import os
from dotenv import load_dotenv

load_dotenv()
BASE_URL = os.getenv("BASE_URL", "http://localhost:3001")
LANG = "en"

for app_name, env_var in [("Approver 1", "ACCESS_TOKEN_APPROVER1"), ("Approver 2", "ACCESS_TOKEN_APPROVER2")]:
    access_token = os.environ.get(env_var)
    if not access_token:
        print(f"Skipping {app_name}, {env_var} not found")
        continue
        
    print(f"\n--- Testing {app_name} ---")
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
        
        # 1. Home
        page.goto(f"{BASE_URL}/{LANG}/dashboards", wait_until="networkidle")
        
        # 2. Click Inbox
        inbox_btn = page.locator("text=Inbox").filter(visible=True).first
        inbox_btn.wait_for(state="visible", timeout=10000)
        inbox_btn.click()
        page.locator("text=Need My Approval").first.wait_for(state="visible", timeout=10000)
        page.wait_for_timeout(1000)
        
        # 3. Click Overtime
        overtime_item = page.locator("p:text-is('Overtime')").filter(visible=True).first
        overtime_item.wait_for(state="visible", timeout=10000)
        overtime_item.click()
        page.wait_for_timeout(2000)
        
        print("URL after click:", page.url)
        page.locator("text=Overtime Approval").first.wait_for(state="visible", timeout=10000)
        
        # 4. Check pending request
        pending_items = page.locator("text=pending")
        print(f"Pending count for {app_name}:", pending_items.count())
        if pending_items.count() > 0:
            pending_items.first.click()
            page.wait_for_timeout(2000)
            
            # Check approve button
            approve_btn = page.get_by_role("button", name="Approve", exact=True).first
            try:
                approve_btn.wait_for(state="visible", timeout=5000)
                print("Approve button visible:", approve_btn.is_visible())
            except Exception as e:
                print("Approve button not found:", e)
            
        browser.close()
