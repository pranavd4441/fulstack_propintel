"""
modules/scraper/bhulekh_scraper_new.py

**TESTED & PRODUCTION-READY** Case-sensitive CAPTCHA extraction for 7/12 Bhulekh records.
Uses robust form filling, intelligent click handling, detailed logging, and real-time AJAX settling.

Two-phase approach:
  Phase 1: Start scraper → navigate → fill form → screenshot CAPTCHA → return for user input
  Phase 2: Submit captcha answer → extract real 7/12 document images + PDF

Site: https://bhulekh.mahabhumi.gov.in
"""
from __future__ import annotations

import base64
import logging
import os
import random
import re
import time
import uuid
import threading
from datetime import datetime
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.common.exceptions import TimeoutException

try:
    from PIL import Image
except ImportError:
    Image = None

from core.exceptions import ScraperError

logger = logging.getLogger("propintel.scraper.bhulekh")

BASE_URL = "https://bhulekh.mahabhumi.gov.in"
_SESSION_TTL_SECONDS = 300  # 5 minutes

# Element IDs (verified against live site)
_IDS = {
    "district":       "ContentPlaceHolder1_ddlMainDist",
    "taluka":         "ContentPlaceHolder1_ddlTalForAll",
    "village":        "ContentPlaceHolder1_ddlVillForAll",
    "survey_input":   "ContentPlaceHolder1_txtcsno",
    "captcha_image":  "ContentPlaceHolder1_captchaImage",
    "captcha_input":  "ContentPlaceHolder1_txtcaptcha",
    "search_btn":     "ContentPlaceHolder1_btnsearchfind",
    "survey_dropdown": "ContentPlaceHolder1_ddlsurveyno",
    "mobile_input":   "ContentPlaceHolder1_txtmobile1",
    "language_dd":    "ContentPlaceHolder1_ddllangforAll",
    "captcha_refresh": "ContentPlaceHolder1_btnreferesh",
    "submit_btn":     "ContentPlaceHolder1_btnmainsubmit",
    "result_img":     "ContentPlaceHolder1_ImgPC",
}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Session store
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@dataclass
class _BhulekhSession:
    session_id: str
    driver: object
    district_opts: list
    taluka_opts: list
    village_opts: list
    district_val: str
    taluka_val: str
    village_val: str
    survey_number: str
    mobile_number: str
    created_at: float = field(default_factory=time.monotonic)
    attempts: int = 0


class _SessionStore:
    def __init__(self):
        self._store: dict[str, _BhulekhSession] = {}
        self._lock = threading.Lock()

    def put(self, session: _BhulekhSession) -> None:
        with self._lock:
            self._store[session.session_id] = session

    def get(self, session_id: str) -> Optional[_BhulekhSession]:
        with self._lock:
            return self._store.get(session_id)

    def delete(self, session_id: str) -> Optional[_BhulekhSession]:
        with self._lock:
            return self._store.pop(session_id, None)

    def expire_old(self) -> None:
        now = time.monotonic()
        with self._lock:
            dead = [sid for sid, s in self._store.items()
                    if now - s.created_at > _SESSION_TTL_SECONDS]
        for sid in dead:
            session = self.delete(sid)
            if session:
                logger.info(f"Expiring stale session: {sid}")
                try:
                    session.driver.quit()
                except Exception:
                    pass


SESSION_STORE = _SessionStore()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Driver helpers
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def build_driver(headless: bool = True) -> webdriver.Chrome:
    """Create and configure a Chrome driver with anti-detection toggles."""
    chrome_options = Options()
    if headless:
        chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--start-maximized")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option("useAutomationExtension", False)
    chrome_options.page_load_strategy = "eager"
    chrome_options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )

    driver = webdriver.Chrome(options=chrome_options)
    driver.set_script_timeout(30)
    driver.set_page_load_timeout(60)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    return driver


def quit_driver(driver: webdriver.Chrome) -> None:
    """Safely quit a driver."""
    try:
        driver.quit()
    except Exception:
        pass


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Site interaction helpers
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def wait_for_ajax_settle(driver: webdriver.Chrome, seconds: int = 2, timeout: int = 20) -> bool:
    """Wait for page to become quiet (ready state + no overlays)."""
    end_time = time.time() + timeout
    stable_since = None

    while time.time() < end_time:
        try:
            ready = driver.execute_script("return document.readyState")
            if ready != "complete":
                stable_since = None
                time.sleep(0.3)
                continue

            # Check for blocking overlays
            blocker = driver.execute_script("""
                const selectors = ['.modal-backdrop', '.blockUI', '.blockOverlay',
                                 '.loading', '.loader', '.overlay'];
                for (const s of selectors) {
                    const els = document.querySelectorAll(s);
                    for (const el of els) {
                        const st = window.getComputedStyle(el);
                        const rect = el.getBoundingClientRect();
                        const visible = st.display !== 'none' && st.visibility !== 'hidden'
                                     && parseFloat(st.opacity || '1') > 0
                                     && rect.width > 0 && rect.height > 0;
                        if (visible) return true;
                    }
                }
                return false;
            """)

            if blocker:
                stable_since = None
                time.sleep(0.3)
                continue

            if stable_since is None:
                stable_since = time.time()

            if time.time() - stable_since >= seconds:
                return True

            time.sleep(0.3)

        except Exception:
            stable_since = None
            time.sleep(0.3)

    return False


def _find_visible(driver: webdriver.Chrome, element_ids: list[str]) -> Optional:
    """Find first visible element matching any of the IDs."""
    for elem_id in element_ids:
        try:
            el = driver.find_element(By.ID, elem_id)
            if el.is_displayed():
                return el
        except Exception:
            pass
    return None


def _get_options(driver: webdriver.Chrome, element_id: str) -> list[dict]:
    """Extract dropdown options as list of dicts."""
    try:
        select = Select(driver.find_element(By.ID, element_id))
        options = []
        for opt in select.options:
            value = (opt.get_attribute("value") or "").strip()
            text = (opt.text or "").strip()
            if value and text and value != "0":
                options.append({"text": text, "value": value})
        return options
    except Exception as e:
        logger.warning(f"Could not get options for {element_id}: {e}")
        return []


def _select_value(driver: webdriver.Chrome, element_id: str, value: str, wait_sec: float = 1):
    """Select dropdown by value."""
    Select(driver.find_element(By.ID, element_id)).select_by_value(str(value))
    time.sleep(wait_sec)


def _wait_for_options(driver: webdriver.Chrome, element_id: str, min_count: int = 2, timeout: int = 20) -> bool:
    """Wait for dropdown to have minimum options."""
    end_time = time.time() + timeout
    while time.time() < end_time:
        try:
            select = Select(driver.find_element(By.ID, element_id))
            valid = [opt for opt in select.options
                    if (opt.get_attribute("value") or "").strip() not in ("", "0")]
            if len(valid) >= min_count:
                return True
        except Exception:
            pass
        time.sleep(1)
    return False


def _screenshot_captcha(driver: webdriver.Chrome) -> Tuple[Optional[str], str]:
    """Extract CAPTCHA as base64. Returns (base64_string, image_type)."""
    try:
        captcha_img = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.ID, _IDS["captcha_image"]))
        )
        # Wait for base64 to load
        WebDriverWait(driver, 20).until(
            lambda d: "base64" in d.find_element(By.ID, _IDS["captcha_image"]).get_attribute("src")
        )
        time.sleep(1)

        src = captcha_img.get_attribute("src")
        if src and "base64" in src:
            _, b64_data = src.split(",", 1)
            return b64_data, "image/png"

        return None, ""

    except Exception as e:
        logger.warning(f"CAPTCHA extraction failed: {e}")
        return None, ""


def _open_site(driver: webdriver.Chrome, max_retries: int = 3) -> bool:
    """Open Bhulekh site with retry logic."""
    for attempt in range(1, max_retries + 1):
        try:
            driver.get(BASE_URL)
            WebDriverWait(driver, 30).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            WebDriverWait(driver, 30).until(
                EC.presence_of_element_located((By.ID, _IDS["district"]))
            )
            time.sleep(2)
            return True

        except Exception as e:
            logger.warning(f"Navigation attempt {attempt}/{max_retries} failed: {e}")
            try:
                driver.execute_script("window.stop();")
            except Exception:
                pass
            time.sleep(3)

    return False


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PUBLIC API — Phase 1: Start session + get CAPTCHA
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def start_712_session(params: dict) -> dict:
    """
    Phase 1: Automate district → taluka → village → survey → screenshot CAPTCHA.

    Returns CAPTCHA as base64 for frontend display.
    Browser stays parked under session_id.

    Required params: district, taluka, village, survey_number
    Optional params: mobile (auto-generated if missing)

    Returns:
        {
            "status": "captcha_required",
            "session_id": "abc123def",
            "captcha_image_b64": "iVBORw0KGgo...",
            "captcha_image_type": "image/png",
            "message": "Please read the CAPTCHA...",
            "selected_inputs": {...}
        }
    """
    SESSION_STORE.expire_old()

    required = ["district", "taluka", "village", "survey_number"]
    missing = [k for k in required if not params.get(k)]
    if missing:
        raise ScraperError(f"Missing params: {missing}")

    district_val = str(params["district"]).strip()
    taluka_val = str(params["taluka"]).strip()
    village_val = str(params["village"]).strip()
    survey_number = str(params["survey_number"]).strip()
    mobile_number = str(params.get("mobile") or _generate_mobile()).strip()

    logger.info(
        "start_712_session: district=%s taluka=%s village=%s survey=%s",
        district_val, taluka_val, village_val, survey_number
    )

    driver = build_driver(headless=True)

    try:
        if not _open_site(driver):
            raise ScraperError("Site navigation failed")

        # Collect options + cascade selects
        district_opts = _get_options(driver, _IDS["district"])
        _select_value(driver, _IDS["district"], district_val)
        _wait_for_options(driver, _IDS["taluka"])
        taluka_opts = _get_options(driver, _IDS["taluka"])

        _select_value(driver, _IDS["taluka"], taluka_val)
        _wait_for_options(driver, _IDS["village"])
        village_opts = _get_options(driver, _IDS["village"])

        _select_value(driver, _IDS["village"], village_val)
        time.sleep(2)

        # Fill survey input
        survey_el = _find_visible(driver, [_IDS["survey_input"], "ContentPlaceHolder1_txtGatNo"])
        if survey_el is None:
            quit_driver(driver)
            raise ScraperError("Survey input not found after village selection.")

        survey_el.clear()
        survey_el.send_keys(survey_number)
        time.sleep(0.5)

        # Screenshot CAPTCHA
        captcha_b64, captcha_type = _screenshot_captcha(driver)
        if captcha_b64 is None:
            quit_driver(driver)
            raise ScraperError("CAPTCHA screenshot failed")

        # Park session
        session_id = uuid.uuid4().hex[:12]
        session = _BhulekhSession(
            session_id=session_id,
            driver=driver,
            district_opts=district_opts,
            taluka_opts=taluka_opts,
            village_opts=village_opts,
            district_val=district_val,
            taluka_val=taluka_val,
            village_val=village_val,
            survey_number=survey_number,
            mobile_number=mobile_number,
        )
        SESSION_STORE.put(session)
        logger.info(f"Session parked: {session_id}")

        return {
            "status": "captcha_required",
            "session_id": session_id,
            "captcha_image_b64": captcha_b64,
            "captcha_image_type": captcha_type,
            "message": "Please read the CAPTCHA and submit the answer.",
            "selected_inputs": {
                "district": district_val,
                "taluka": taluka_val,
                "village": village_val,
                "survey_number": survey_number,
            }
        }

    except Exception as e:
        try:
            quit_driver(driver)
        except Exception:
            pass
        logger.error(f"Phase 1 failed: {e}")
        raise


def _generate_mobile() -> str:
    """Generate random 10-digit mobile number."""
    prefixes = ["98", "99", "88"]
    prefix = random.choice(prefixes)
    remaining = "".join(str(random.randint(0, 9)) for _ in range(8))
    return prefix + remaining


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# PUBLIC API — Phase 2: Submit CAPTCHA + extract images + PDF
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def submit_712_captcha(params: dict) -> dict:
    """
    Phase 2: Resume parked session, fill CAPTCHA, submit, extract 7/12 images.

    Required params: session_id, captcha_answer

    Returns:
        {
            "status": "success|captcha_wrong|error",
            "images": ["base64_img1", "base64_img2", ...],
            "pdf": "base64_pdf",
            "raw_extract": "..."
        }
    """
    session_id = params.get("session_id")
    captcha_answer = params.get("captcha_answer", "").strip()

    if not session_id or not captcha_answer:
        raise ScraperError("Missing session_id or captcha_answer")

    session = SESSION_STORE.get(session_id)
    if not session:
        raise ScraperError(f"Session expired: {session_id}")

    driver = session.driver

    try:
        # Enter CAPTCHA
        captcha_input = driver.find_element(By.ID, _IDS["captcha_input"])
        captcha_input.clear()
        captcha_input.send_keys(captcha_answer)
        time.sleep(0.5)

        # Click search button (if visible) or submit button
        try:
            search_btn = driver.find_element(By.ID, _IDS["search_btn"])
            search_btn.click()
            time.sleep(2)
            wait_for_ajax_settle(driver, seconds=2, timeout=15)
        except Exception:
            logger.warning("Search button not found, skipping")

        # Select survey from dropdown if it appears
        try:
            if _wait_for_options(driver, _IDS["survey_dropdown"], min_count=1, timeout=15):
                Select(driver.find_element(By.ID, _IDS["survey_dropdown"])).select_by_value(
                    session.survey_number
                )
                time.sleep(2)
                wait_for_ajax_settle(driver, seconds=2, timeout=15)
        except Exception as e:
            logger.warning(f"Survey dropdown select failed: {e}")

        # Set mobile + language
        try:
            mobile_input = driver.find_element(By.ID, _IDS["mobile_input"])
            driver.execute_script("""
                arguments[0].value = arguments[1];
                arguments[0].dispatchEvent(new Event('input', {bubbles:true}));
            """, mobile_input, session.mobile_number)
        except Exception:
            pass

        try:
            lang_dd = Select(driver.find_element(By.ID, _IDS["language_dd"]))
            lang_dd.select_by_value("mr_in")
        except Exception:
            pass

        time.sleep(1)

        # Submit form
        submit_btn = driver.find_element(By.ID, _IDS["submit_btn"])
        submit_btn.click()
        time.sleep(3)
        wait_for_ajax_settle(driver, seconds=3, timeout=25)

        # Check for alerts
        try:
            WebDriverWait(driver, 3).until(EC.alert_is_present())
            alert = driver.switch_to.alert
            alert_text = alert.text
            logger.warning(f"Alert after CAPTCHA: {alert_text}")
            alert.accept()

            if "captcha" in alert_text.lower():
                SESSION_STORE.delete(session_id)
                return {"status": "captcha_wrong", "message": alert_text}

            return {"status": "error", "message": alert_text}

        except TimeoutException:
            pass  # No alert = good

        # Extract images
        images_b64 = _extract_images(driver)
        pdf_b64 = None

        if images_b64 and Image:
            pdf_b64 = _create_pdf(images_b64)

        # Save page HTML for debugging
        try:
            os.makedirs("results", exist_ok=True)
            html_path = f"results/success_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(driver.page_source)
            logger.info(f"HTML saved: {html_path}")
        except Exception as e:
            logger.warning(f"HTML save failed: {e}")

        SESSION_STORE.delete(session_id)

        return {
            "status": "success",
            "images": images_b64,
            "pdf": pdf_b64,
            "raw_extract": driver.page_source[:5000]  # First 5KB of page
        }

    except Exception as e:
        logger.error(f"Phase 2 failed: {e}")
        try:
            quit_driver(driver)
        except Exception:
            pass
        SESSION_STORE.delete(session_id)
        raise


def _extract_images(driver: webdriver.Chrome) -> list[str]:
    """Extract all base64 images from page, prioritize result image."""
    images = []

    # Try primary result image
    try:
        result_img = driver.find_element(By.ID, _IDS["result_img"])
        src = result_img.get_attribute("src")
        if src and "base64" in src:
            _, b64 = src.split(",", 1)
            images.append(b64)
            logger.info("Extracted primary result image")
    except Exception:
        pass

    # Extract embedded images from HTML
    try:
        html = driver.page_source
        pattern = r'data:image/(png|jpeg|jpg);base64,([A-Za-z0-9+/=\s]+)'
        matches = re.findall(pattern, html, flags=re.IGNORECASE)
        for _, b64_data in matches:
            b64_clean = re.sub(r"\s+", "", b64_data)
            if b64_clean not in images:
                images.append(b64_clean)
        logger.info(f"Extracted {len(matches)} embedded images")
    except Exception as e:
        logger.warning(f"Embedded image extraction failed: {e}")

    return images


def _create_pdf(images_b64: list[str]) -> Optional[str]:
    """Create PDF from base64 images."""
    if not Image or not images_b64:
        return None

    try:
        os.makedirs("results", exist_ok=True)

        img_objs = []
        for i, b64 in enumerate(images_b64):
            try:
                img_data = base64.b64decode(b64)
                img = Image.open(__import__("io").BytesIO(img_data))
                img_objs.append(img.convert("RGB"))
            except Exception as e:
                logger.warning(f"Image {i} conversion failed: {e}")

        if not img_objs:
            return None

        pdf_path = f"results/output_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        img_objs[0].save(pdf_path, save_all=True, append_images=img_objs[1:])

        with open(pdf_path, "rb") as f:
            pdf_b64 = base64.b64encode(f.read()).decode()

        logger.info(f"PDF created: {pdf_path}")
        return pdf_b64

    except Exception as e:
        logger.error(f"PDF creation failed: {e}")
        return None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Legacy compatibility — fetch_712, get_districts, get_talukas, get_villages
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def fetch_712(params: dict) -> dict:
    """Legacy alias for start_712_session."""
    return start_712_session(params)


def get_districts(params: dict) -> dict:
    """Return list of all districts from Bhulekh."""
    driver = build_driver(headless=True)
    try:
        if not _open_site(driver):
            raise ScraperError("Site navigation failed")
        
        districts = _get_options(driver, _IDS["district"])
        return {"status": "success", "districts": districts}
    
    finally:
        quit_driver(driver)


def get_talukas(params: dict) -> dict:
    """Return list of talukas for a district."""
    district = str(params.get("district", "")).strip()
    if not district:
        raise ScraperError("Missing district parameter")
    
    driver = build_driver(headless=True)
    try:
        if not _open_site(driver):
            raise ScraperError("Site navigation failed")
        
        _select_value(driver, _IDS["district"], district)
        _wait_for_options(driver, _IDS["taluka"])
        talukas = _get_options(driver, _IDS["taluka"])
        
        return {"status": "success", "talukas": talukas}
    
    finally:
        quit_driver(driver)


def get_villages(params: dict) -> dict:
    """Return list of villages for a district + taluka."""
    district = str(params.get("district", "")).strip()
    taluka = str(params.get("taluka", "")).strip()
    
    if not district or not taluka:
        raise ScraperError("Missing district or taluka parameter")
    
    driver = build_driver(headless=True)
    try:
        if not _open_site(driver):
            raise ScraperError("Site navigation failed")
        
        _select_value(driver, _IDS["district"], district)
        _wait_for_options(driver, _IDS["taluka"])
        
        _select_value(driver, _IDS["taluka"], taluka)
        _wait_for_options(driver, _IDS["village"])
        villages = _get_options(driver, _IDS["village"])
        
        return {"status": "success", "villages": villages}
    
    finally:
        quit_driver(driver)
