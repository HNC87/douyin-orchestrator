"""
Douyin Login Helper - Auto-detect version
Opens browser, auto-detects login success by checking cookies, then saves.
No need to press Enter - it saves automatically when login is detected.
"""
import asyncio, os, sys, time
from pathlib import Path
from playwright.async_api import async_playwright

COOKIE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "douyin_cookies.json")

async def login_and_save():
    cookie_path = os.path.abspath(COOKIE_FILE)
    print(f"Cookie save path: {cookie_path}")
    print("=" * 50)
    print("Browser opening... Please login to Douyin.")
    print("Cookie will be saved AUTOMATICALLY after login detected.")
    print("=" * 50)

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context = await browser.new_context(viewport={"width": 1280, "height": 720})
        page = await context.new_page()

        try:
            await page.goto("https://www.douyin.com/", wait_until="domcontentloaded", timeout=120000)
        except:
            print("Page loading slow, but browser is open. Continue logging in...")

        # Poll for login cookies every 3 seconds, timeout after 5 minutes
        print("Waiting for login...")
        logged_in = False
        for i in range(100):  # 100 * 3s = 5 min
            await asyncio.sleep(3)
            try:
                cookies = await context.cookies()
                cookie_names = [c["name"] for c in cookies]
                # Douyin uses sessionid or passport_csrf_token after login
                has_login = any("sessionid" in n or "passport" in n or "sid_guard" in n for n in cookie_names)
                if has_login:
                    logged_in = True
                    print(f"Login detected! Found {len(cookies)} cookies. Saving...")
                    break
                # Also check if we can access user page
                try:
                    await page.goto("https://www.douyin.com/passport/general/login_guiding_strategy/", timeout=5000)
                    url = page.url
                    if "login" not in url.lower():
                        logged_in = True
                        print("Login detected via URL check! Saving...")
                        break
                    # Go back to main page
                    await page.goto("https://www.douyin.com/", timeout=10000)
                except:
                    pass
                if i % 10 == 9:
                    print(f"  Still waiting... ({(i+1)*3}s elapsed)")
            except Exception as e:
                # Browser might be closing
                print(f"  Cookie check error: {e}")
                break

        if logged_in:
            try:
                await context.storage_state(path=cookie_path)
                print(f"Saved to: {cookie_path}")
            except Exception as e:
                print(f"Save failed: {e}")
        else:
            print("Timeout - no login detected in 5 minutes.")
            # Try to save anyway in case user logged in via different method
            try:
                await context.storage_state(path=cookie_path)
                print(f"Saved current state to: {cookie_path} (login status uncertain)")
            except:
                pass

        try:
            await context.close()
            await browser.close()
        except:
            pass

    print("Done.")
    return logged_in

if __name__ == "__main__":
    result = asyncio.run(login_and_save())
    sys.exit(0 if result else 1)
