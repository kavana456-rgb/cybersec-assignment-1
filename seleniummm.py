from gettext import install
from os import mkdir
# make a project
from pathlib import Path
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# ===== A) output folder for evidence =====
OUT = Path("artifacts")
OUT.mkdir(exist_ok=True)

def snap(driver, label):
    """Screenshot + a simple CSV log line (timestamp, label, title, URL)."""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    png = OUT / f"{ts}_{label}.png"
    driver.save_screenshot(str(png))
    with open(OUT / "pages_log.csv", "a", encoding="utf-8") as f:
        f.write(f"{datetime.now().isoformat(timespec='seconds')},{label},{driver.title},{driver.current_url}\n")
    print(f"[✓] {label} | {driver.title} | {driver.current_url}")

# ===== B) start browser =====
options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")
# want headless (no window)? uncomment:
# options.add_argument("--headless=new")

driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 12)  # explicit waits are life

try:
    # ===== C) open login page =====
    driver.get("https://demo.testfire.net/login.jsp")
    wait.until(EC.title_contains("Online Banking"))  # page is ready
    snap(driver, "00_login_page")

    # ===== D) sign in with demo creds =====
    # this app uses name='uid' and name='passw' for fields; button name='btnSubmit'
    user = wait.until(EC.visibility_of_element_located((By.NAME, "uid")))
    pwd  = driver.find_element(By.NAME, "passw")
    user.clear(); user.send_keys("jsmith")
    pwd.clear();  pwd.send_keys("demo1234")
    driver.find_element(By.NAME, "btnSubmit").click()

    # after login, a "Sign Off" link appears → good sanity check
    wait.until(EC.presence_of_element_located((By.LINK_TEXT, "Sign Off")))
    snap(driver, "01_after_login")

    # helper to click nav links that might have slightly different text
    def click_nav(text_options):
        for t in text_options:
            try:
                el = wait.until(EC.element_to_be_clickable((By.LINK_TEXT, t)))
                el.click()
                return t
            except Exception:
                pass
        raise RuntimeError(f"Could not find any of: {text_options}")

    # ===== E) navigate 5+ pages =====
    # 1) Accounts / Summary
    clicked = click_nav(["View Account Summary", "View Accounts", "Accounts"])
    snap(driver, f"02_{clicked.replace(' ', '_')}")

    # 2) open an account (by partial text, like an account number or label)
    tried = False
    for label in ["800000", "800001", "Checking", "Savings"]:
        try:
            wait.until(EC.element_to_be_clickable((By.PARTIAL_LINK_TEXT, label))).click()
            tried = True
            break
        except Exception:
            pass
    if not tried:
        # fallback: first link in any table
        links = driver.find_elements(By.CSS_SELECTOR, "table a")
        if links: links[0].click()
    snap(driver, "03_account_detail")

    # 3) transactions/history (some builds show a link, some embed on page)
    try:
        click_nav(["Recent Transactions", "Transactions", "Account History"])
    except Exception:
        pass
    snap(driver, "04_transactions")

    # 4) transfer funds
    try:
        click_nav(["Transfer Funds", "Transfer Between Accounts", "Make a Transfer"])
        snap(driver, "05_transfer_funds")
    except Exception:
        snap(driver, "05_transfer_funds_not_found")

    # 5) logout
    click_nav(["Sign Off", "Sign Out", "Logout"])
    wait.until(EC.title_contains("Online Banking"))
    snap(driver, "06_signed_off")
    print("\nDone. Check the artifacts/ folder.")

finally:
    driver.quit()
r