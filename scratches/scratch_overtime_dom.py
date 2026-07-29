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
    page.goto(f"{BASE_URL}/{LANG}/dashboards/overtime/request", wait_until="networkidle")
    
    print("Page Title/Heading:", page.title())
    
    # Check date input
    date_input = page.locator("#event-start-date")
    print("Date input exists:", date_input.count())
    
    # Check start time input
    start_input = page.locator("#event-start")
    print("Start input exists:", start_input.count())
    
    # Check finish time input
    finish_input = page.locator("#event-finish")
    print("Finish input exists:", finish_input.count())
    
    # Check description input
    desc_input = page.locator("textarea[name='description']")
    print("Desc input exists:", desc_input.count())
    
    # Check file input
    file_input = page.locator("#file-upload")
    print("File input exists:", file_input.count())
    
    # Check submit button
    submit_btn = page.locator("button[type='submit']")
    print("Submit btn count:", submit_btn.count())
    for i in range(submit_btn.count()):
        print(f"Submit btn {i}: {submit_btn.nth(i).text_content().strip()}")

    browser.close()
