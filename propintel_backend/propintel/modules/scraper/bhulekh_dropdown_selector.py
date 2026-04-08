"""
bhulekh_dropdown_selector.py

Robust dropdown selector for Bhulekh form with intelligent waits and retries.
Handles page structure changes and slow government site responses.
"""
import json
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


class BhulekhDropdownSelector:
    """Handles Bhulekh dropdown selection with robust waits and error handling."""

    def __init__(self):
        self.base_url = "https://bhulekh.mahabhumi.gov.in"
        self.driver = None

    def setup_driver(self):
        """Configure and initialize Chrome WebDriver with anti-detection options."""
        from selenium.webdriver.chrome.options import Options

        chrome_options = Options()
        chrome_options.add_argument("--start-maximized")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--disable-extensions")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option("useAutomationExtension", False)

        # Important for slow government sites
        chrome_options.page_load_strategy = "eager"

        self.driver = webdriver.Chrome(options=chrome_options)
        self.driver.set_page_load_timeout(60)
        self.driver.set_script_timeout(30)

    def open_site(self, max_retries=3):
        """Open Bhulekh site with retry logic."""
        last_error = None

        for attempt in range(1, max_retries + 1):
            try:
                self.driver.get(self.base_url)

                WebDriverWait(self.driver, 30).until(
                    EC.presence_of_element_located((By.TAG_NAME, "body"))
                )

                WebDriverWait(self.driver, 30).until(
                    EC.presence_of_element_located((By.ID, "ContentPlaceHolder1_ddlMainDist"))
                )

                time.sleep(2)
                return True

            except Exception as e:
                last_error = e

                try:
                    self.driver.execute_script("window.stop();")
                except Exception:
                    pass

                time.sleep(3)

        raise last_error

    def get_dropdown_options(self, element_id):
        """Get all valid options from a dropdown (excluding placeholders)."""
        select_element = Select(self.driver.find_element(By.ID, element_id))
        options = []

        for opt in select_element.options:
            value = (opt.get_attribute("value") or "").strip()
            text = (opt.text or "").strip()

            if value and text and value != "0":
                options.append({"text": text, "value": value})

        return options

    def wait_for_dropdown_refresh(self, element_id, min_options=2, timeout=20):
        """Wait for dropdown to populate with options after selection."""
        end_time = time.time() + timeout

        while time.time() < end_time:
            try:
                select_element = Select(self.driver.find_element(By.ID, element_id))
                valid_options = [
                    opt for opt in select_element.options
                    if (opt.get_attribute("value") or "").strip() not in ("", "0")
                ]
                if len(valid_options) >= min_options:
                    return True
            except Exception:
                pass

            time.sleep(1)

        return False

    def select_by_value(self, element_id, value, wait_sec=3):
        """Select dropdown option by value with post-selection wait."""
        Select(self.driver.find_element(By.ID, element_id)).select_by_value(str(value))
        time.sleep(wait_sec)
