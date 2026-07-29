You are tasked with writing a Playwright Python automation test for an HR mobile web application.

OBJECTIVE
Automate the "Time Off Request" flow on a mobile viewport, targeting the app running at
http://localhost:3000, and verify that a submitted time off request appears successfully
in the Time Off calendar/list.

ENVIRONMENT & AUTH SETUP

- Base URL: http://localhost:3000
- Authentication is cookie-based. Do NOT perform a UI login.
- Read the access token from an environment variable named ACCESS_TOKEN_USER
  (e.g. os.environ["ACCESS_TOKEN_USER"]).
- Before navigating to any page, inject the cookie into the browser context using:
  context.add_cookies([{
  "name": "accessToken",
  "value": os.environ["ACCESS_TOKEN_USER"],
  "url": "http://localhost:3000"
  }])
- Load the token from a .env file using python-dotenv, with the key:
  ACCESS_TOKEN_USER=<paste_token_here>

VIEWPORT

- This is a mobile-first app. Configure the browser context with a mobile viewport
  (e.g. iPhone 12 profile: width=390, height=844, device_scale_factor=3, is_mobile=True,
  has_touch=True). Use Playwright's built-in device descriptor "iPhone 12" if available.

TEST SCOPE
Module: Time Off
Test name: test_submit_time_off_request_success

TEST FLOW (step by step)

1. Navigate to the home page (http://localhost:3000) with the injected accessToken cookie.
2. On the home dashboard, tap/click the "Attendance" menu icon labeled "Time Off"
   (grid item with a "Time Off" clipboard icon).
3. On the Time Off page, tap the "Request Time Off" button/action.
4. Fill out the Request Time Off form:
   a. Category: select "Cuti Tahunan" (Annual Leave) from the category dropdown/select.
   b. Date range: pick a start date and an end date spanning 2 days
   (e.g. today + 1 day, and today + 2 days — adjust to avoid weekends/holidays if the
   date picker blocks them).
   c. Delegation: select a random option from the delegation dropdown (pick any option
   that is not the placeholder/empty value).
   d. Description: fill in a generated test description, e.g.
   "Automated test - annual leave request {timestamp}".
   e. Attachment: upload the file located at docs/timeoff-attachment.png using the
   file input's set_input_files() method.
   f. Submit the form by clicking "Submit Time Off Request".
5. Wait for and assert a success confirmation (toast/snackbar/dialog) after submission.
6. Navigate back to the Time Off list/calendar view.
7. Select/filter the month corresponding to the date(s) used in step 4b.
8. Assert that the newly submitted time off request appears in that month's list
   (match by description text, date range, or category "Cuti Tahunan").
9. If the request is found → mark the test as PASSED (time off automation success).
   If not found → fail the test with a clear error message.

ASSERTIONS / SUCCESS CRITERIA

- Form submission does not show validation errors.
- A success toast/message is shown after submit.
- The submitted request (matching description or date range) is visible when filtering
  by the correct month in the Time Off history/calendar view.

TECHNICAL REQUIREMENTS

- Use Playwright's sync or async API (specify preference; default to sync_api).
- Use robust locators (role-based, text-based, or data-testid if available) rather than
  brittle CSS/XPath selectors — inspect the DOM if selectors are unknown and add
  placeholders/comments where selectors need to be confirmed against the real app.
- Wrap the flow in a single pytest test function with clear step-by-step comments.
- Add screenshots at key steps (after form fill, after submit, after month filter) saved
  to a /screenshots folder for debugging.
- Handle the date picker interaction generically (open picker, click day cells) since
  the exact picker UI may vary — add a comment noting where to adjust the date-cell
  selector logic.
- Print/log which delegation option was randomly selected, and which 2 dates were chosen,
  for traceability in test output.

DELIVERABLE
A single Python file (test_timeoff_request.py) using pytest + playwright, runnable via:
pytest test_timeoff_request.py --headed
