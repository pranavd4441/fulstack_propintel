"""
modules/scraper/igr_scraper.py

IGR Free Search Scraper — Maharashtra property registration records.
Site: https://freesearchigrservice.maharashtra.gov.in/

Approach: requests + BeautifulSoup + ASP.NET AJAX session management
+ Tesseract OCR CAPTCHA solving.

This is NOT Selenium — the IGR site works through HTTP POSTs that mimic
the browser's ASP.NET ScriptManager/UpdatePanel AJAX calls, so pure
requests is faster, more reliable, and headless by default.

Architecture
-----------
scrape_igr_year()       — search one calendar year
fetch_igr()             — search across a year range (main entry point)
search_igr_document()   — search by document number

CAPTCHA strategy
----------------
1. Download the CAPTCHA image from the session
2. Preprocess with PIL (grayscale → contrast enhance → threshold → median filter)
3. Run Tesseract OCR with multiple PSM/OEM configs
4. If CAPTCHA is rejected, refresh and retry (up to 3 attempts per year)
"""
from __future__ import annotations

import io
import importlib.util
import logging
import os
import re
import shutil
import time
from typing import Optional

import requests
from bs4 import BeautifulSoup

from core.exceptions import ScraperError

logger = logging.getLogger("propintel.scraper.igr")

BASE_URL = "https://freesearchigrservice.maharashtra.gov.in/"

_DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Origin": BASE_URL.rstrip("/"),
    "Referer": BASE_URL,
}

_AJAX_HEADERS = {
    **_DEFAULT_HEADERS,
    "X-Requested-With": "XMLHttpRequest",
    "X-MicrosoftAjax": "Delta=true",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
}

_DEFAULT_TESSERACT_PATHS = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
]
_EXTERNAL_TESTED_IGR_SCRIPT = r"D:\propintel\igr_scraper\igr_scraper\captcha_auto_FIXED.py"
_external_igr_module = None
_external_igr_module_loaded = False


# ─── Public entry points ──────────────────────────────────────────────────────

def fetch_igr(params: dict) -> dict:
    """
    Search IGR registration records across a year range.

    Expected params
    ---------------
    district        : int   — district code (e.g. 1 = Pune)
    taluka          : int   — taluka/tahsil code
    village         : str   — village name (Marathi) or numeric code
    property_no     : int   — survey / property number
    year_start      : int   — start year (default: current year)
    year_end        : int   — end year inclusive (default: year_start - 4)

    Returns
    -------
    {
        "years_searched": [...],
        "total_records": int,
        "results_by_year": { "2024": [...], "2023": [...], ... },
        "failed_years": [...],
        "no_data_years": [...]
    }
    """
    required = ["district", "taluka", "village", "property_no"]
    missing = [k for k in required if params.get(k) is None]
    if missing:
        raise ScraperError(f"Missing required params for fetch_igr: {missing}")

    district    = int(params["district"])
    taluka      = int(params["taluka"])
    village     = str(params["village"]).strip()
    property_no = int(params["property_no"])

    import datetime
    current_year = datetime.date.today().year
    year_start   = int(params.get("year_start", current_year))
    year_end     = int(params.get("year_end", year_start - 4))

    years = list(range(max(year_start, year_end), min(year_start, year_end) - 1, -1))

    logger.info(
        "fetch_igr: district=%s taluka=%s village=%s property_no=%s years=%s",
        district, taluka, village, property_no, years,
    )

    results_by_year: dict[str, list] = {}
    failed_years:    list[int]       = []
    no_data_years:   list[int]       = []
    total_records = 0

    for year in years:
        try:
            records = scrape_igr_year(
                year=year,
                district=district,
                taluka=taluka,
                village=village,
                property_no=property_no,
            )
            if records is None:
                logger.warning("fetch_igr: year %s failed after all retries", year)
                failed_years.append(year)
                results_by_year[str(year)] = []
            elif len(records) == 0:
                no_data_years.append(year)
                results_by_year[str(year)] = []
            else:
                logger.info("fetch_igr: year %s — %d records", year, len(records))
                results_by_year[str(year)] = records
                total_records += len(records)
        except Exception as exc:
            logger.exception("fetch_igr: unexpected error for year %s: %s", year, exc)
            failed_years.append(year)
            results_by_year[str(year)] = []

        if year != years[-1]:
            time.sleep(2)

    return {
        "years_searched":  years,
        "total_records":   total_records,
        "results_by_year": results_by_year,
        "failed_years":    failed_years,
        "no_data_years":   no_data_years,
    }


def search_igr_document(params: dict) -> dict:
    """
    Search for a specific registered document by document number.
    Expected params: district (int), document_number (str), year (int)
    """
    if not all([params.get("district"), params.get("document_number"), params.get("year")]):
        raise ScraperError("district, document_number, and year are required")

    # The IGR site has a separate Document Number search tab.
    # Wire this using the same session pattern once property search is confirmed.
    return {
        "status": "not_implemented",
        "message": "Document number search not yet implemented. Use fetch_igr with property_no.",
    }


# ─── Core year scraper ────────────────────────────────────────────────────────

def scrape_igr_year(
    year: int,
    district: int,
    taluka: int,
    village: str,
    property_no: int,
    max_captcha_retries: int = 3,
) -> Optional[list]:
    """
    Scrape IGR records for a single year.

    Returns
    -------
    list of record dicts   — records found
    []                     — explicitly "no records" (valid, not an error)
    None                   — all CAPTCHA retries exhausted (error state)
    """
    external_records = _try_external_tested_scraper(
        year=year,
        district=district,
        taluka=taluka,
        village=village,
        property_no=property_no,
    )
    if external_records is not None:
        return external_records

    session = requests.Session()
    session.headers.update(_DEFAULT_HEADERS)

    # ── Step 1: Initial page → grab ViewState ─────────────────────────────────
    logger.debug("IGR year=%s step1: loading initial page", year)
    try:
        resp = session.get(BASE_URL, timeout=30)
        resp.raise_for_status()
    except requests.RequestException as exc:
        raise ScraperError(f"Could not reach IGR site: {exc}") from exc

    soup = BeautifulSoup(resp.text, "html.parser")
    form_data = _extract_hidden_fields(soup)

    # ── Step 2: "Rest of Maharashtra" ─────────────────────────────────────────
    logger.debug("IGR year=%s step2: Rest of Maharashtra", year)
    form_data.update({
        "btnOtherdistrictSearch": "Rest of Maharashtra / उर्वरित महाराष्ट्र",
        "ScriptManager1":         "UpdatePanel1|btnOtherdistrictSearch",
        "__ASYNCPOST":            "true",
    })
    ajax_data = _ajax_post(session, form_data)
    form_data.update(ajax_data["fields"])
    _update_fields_from_panels(form_data, ajax_data["panels"])
    time.sleep(1)

    # ── Step 3: District ──────────────────────────────────────────────────────
    logger.debug("IGR year=%s step3: district=%s", year, district)
    form_data.update({
        "ddlDistrict1":    str(district),
        "ScriptManager1":  "UpMain|ddlDistrict1",
        "__EVENTTARGET":   "ddlDistrict1",
        "__EVENTARGUMENT": "",
    })
    ajax_data = _ajax_post(session, form_data)
    form_data.update(ajax_data["fields"])
    _update_fields_from_panels(form_data, ajax_data["panels"])
    time.sleep(1)

    # ── Step 4: Taluka ────────────────────────────────────────────────────────
    logger.debug("IGR year=%s step4: taluka=%s", year, taluka)
    form_data.update({
        "ddltahsil":       str(taluka),
        "ScriptManager1":  "UpMain|ddltahsil",
        "__EVENTTARGET":   "ddltahsil",
        "__EVENTARGUMENT": "",
    })
    ajax_data = _ajax_post(session, form_data)
    form_data.update(ajax_data["fields"])
    _update_fields_from_panels(form_data, ajax_data["panels"])
    time.sleep(1)

    # ── Resolve village code ──────────────────────────────────────────────────
    village_code = _resolve_village_code(village, ajax_data["panels"])
    if village_code is None:
        logger.warning("IGR year=%s: village '%s' not in dropdown", year, village)
        return []
    logger.debug("IGR year=%s: village '%s' -> code '%s'", year, village, village_code)
    form_data["ddlvillage"] = village_code

    # ── Steps 5–7: CAPTCHA loop ───────────────────────────────────────────────
    for attempt in range(max_captcha_retries):
        logger.debug("IGR year=%s: CAPTCHA attempt %d/%d", year, attempt + 1, max_captcha_retries)

        if attempt > 0:
            ajax_data = _refresh_captcha(session, form_data)
            form_data.update(ajax_data["fields"])

        captcha_text = _download_and_solve_captcha(session, ajax_data["panels"])
        if captcha_text is None:
            logger.warning("IGR year=%s: CAPTCHA unsolvable attempt %d", year, attempt + 1)
            time.sleep(1)
            continue

        logger.debug("IGR year=%s: CAPTCHA='%s'", year, captcha_text)

        # ── Submit search ─────────────────────────────────────────────────────
        search_data = {
            "__VIEWSTATE": form_data.get("__VIEWSTATE", ""),
            "__VIEWSTATEGENERATOR": form_data.get("__VIEWSTATEGENERATOR", "BE9F1233"),
            "__EVENTVALIDATION": form_data.get("__EVENTVALIDATION", ""),
            "ScriptManager1":   "upRegistrationGrid|btnSearch_RestMaha",
            "ddlFromYear1":     str(year),
            "ddlDistrict1":     str(district),
            "ddltahsil":        str(taluka),
            "ddlvillage":       village_code,
            "txtAttributeValue1": str(property_no),
            "txtImg1":          captcha_text,
            "FS_PropertyNumber": "",
            "FS_IGR_FLAG":      "",
            "__EVENTTARGET":    "",
            "__EVENTARGUMENT":  "",
            "__LASTFOCUS":      "",
            "__ASYNCPOST":      "true",
            "btnSearch_RestMaha": "शोध / Search",
            "ctl00$ContentPlaceHolder1$rblSearchType": "2",
        }

        try:
            resp = session.post(BASE_URL, data=search_data, headers=_AJAX_HEADERS, timeout=30)
            resp.raise_for_status()
        except requests.RequestException as exc:
            logger.warning("IGR year=%s: search POST failed: %s", year, exc)
            time.sleep(2)
            continue

        result_ajax = _parse_ajax_response(resp.text)
        form_data.update(result_ajax["fields"])

        # ── Parse result ──────────────────────────────────────────────────────
        records    = None
        no_records = False
        captcha_wrong = False

        for panel_id, content in result_ajax["panels"].items():
            if "RegistrationGrid" in content:
                records = _extract_table_data(content)
                break

            if _extract_no_records_message(content) == "NO_RECORDS":
                no_records = True
                break

            content_lower = content.lower()
            if "captcha" in content_lower and any(
                kw in content_lower for kw in ("invalid", "wrong", "error")
            ):
                captcha_wrong = True
                break

        if records is not None and len(records) > 0:
            return records

        if no_records:
            return []

        if captcha_wrong:
            logger.info("IGR year=%s: CAPTCHA rejected, retrying...", year)
            time.sleep(2)
            continue

        # Unexpected empty response
        logger.warning(
            "IGR year=%s: no grid, no 'no records', no CAPTCHA error. panels=%s response_snippet=%r",
            year,
            list(result_ajax["panels"].keys()),
            resp.text[:300],
        )
        if attempt < max_captcha_retries - 1:
            time.sleep(2)
        else:
            return None

    return None


def _load_external_tested_igr_module():
    global _external_igr_module_loaded, _external_igr_module

    if _external_igr_module_loaded:
        return _external_igr_module

    _external_igr_module_loaded = True

    if not os.path.exists(_EXTERNAL_TESTED_IGR_SCRIPT):
        logger.info("External tested IGR script not found at %s", _EXTERNAL_TESTED_IGR_SCRIPT)
        return None

    try:
        spec = importlib.util.spec_from_file_location(
            "external_tested_igr_scraper",
            _EXTERNAL_TESTED_IGR_SCRIPT,
        )
        if spec is None or spec.loader is None:
            logger.warning("Could not load external tested IGR script spec")
            return None

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _external_igr_module = module
        logger.info("Loaded external tested IGR script: %s", _EXTERNAL_TESTED_IGR_SCRIPT)
        return _external_igr_module
    except Exception as exc:
        logger.warning("Failed to load external tested IGR script: %s", exc)
        return None


def _try_external_tested_scraper(
    year: int,
    district: int,
    taluka: int,
    village: str,
    property_no: int,
) -> Optional[list]:
    module = _load_external_tested_igr_module()
    if module is None:
        return None

    scrape_fn = getattr(module, "scrape_igr", None)
    if not callable(scrape_fn):
        logger.warning("External tested IGR script does not expose scrape_igr()")
        return None

    try:
        logger.info(
            "Using external tested IGR scraper for year=%s district=%s taluka=%s village=%s property_no=%s",
            year,
            district,
            taluka,
            village,
            property_no,
        )
        return scrape_fn(year, district, taluka, village, property_no)
    except Exception as exc:
        logger.warning("External tested IGR scraper failed, falling back to built-in scraper: %s", exc)
        return None


# ─── CAPTCHA helpers ──────────────────────────────────────────────────────────

def _download_and_solve_captcha(
    session: requests.Session,
    panels: dict[str, str],
) -> Optional[str]:
    """Find the CAPTCHA image in AJAX panels, download it, solve via OCR."""
    for content in panels.values():
        if "imgCaptcha_new" not in content:
            continue

        soup = BeautifulSoup(content, "html.parser")
        img_tag = soup.find("img", {"id": "imgCaptcha_new"})
        if not img_tag:
            continue

        src = img_tag.get("src", "")
        if not src:
            continue

        if src.startswith("http"):
            captcha_url = src
        elif src.startswith("/"):
            captcha_url = "https://freesearchigrservice.maharashtra.gov.in" + src
        else:
            captcha_url = "https://freesearchigrservice.maharashtra.gov.in/" + src.lstrip("/")

        logger.debug("Downloading CAPTCHA: %s", captcha_url)
        try:
            r = session.get(captcha_url, timeout=15)
            r.raise_for_status()
            return _solve_captcha_bytes(r.content)
        except requests.RequestException as exc:
            logger.warning("CAPTCHA download failed: %s", exc)
            return None

    logger.warning("imgCaptcha_new not found in any panel")
    return None


def _solve_captcha_bytes(image_bytes: bytes) -> Optional[str]:
    """
    Solve a CAPTCHA image (bytes) using Tesseract OCR.
    Tries 3 preprocessing variants × multiple PSM configs = up to 5 attempts.
    """
    try:
        from PIL import Image, ImageFilter, ImageEnhance
        import pytesseract
    except ImportError:
        logger.error("Pillow or pytesseract not installed. pip install Pillow pytesseract")
        return None

    configured_tesseract = os.getenv("TESSERACT_CMD")
    resolved_tesseract = None

    if configured_tesseract and os.path.exists(configured_tesseract):
        resolved_tesseract = configured_tesseract
    else:
        for candidate in _DEFAULT_TESSERACT_PATHS:
            if os.path.exists(candidate):
                resolved_tesseract = candidate
                break

    if resolved_tesseract is None:
        resolved_tesseract = shutil.which("tesseract")

    if not resolved_tesseract:
        logger.error(
            "Tesseract executable not found. Set TESSERACT_CMD or install to C:\\Program Files\\Tesseract-OCR\\tesseract.exe"
        )
        return None

    pytesseract.pytesseract.tesseract_cmd = resolved_tesseract

    base = Image.open(io.BytesIO(image_bytes))
    if base.mode != "L":
        base = base.convert("L")

    def _preprocess(contrast: float, threshold: int) -> "Image.Image":
        v = ImageEnhance.Contrast(base.copy()).enhance(contrast)
        v = v.point(lambda px: 0 if px < threshold else 255)
        return v.filter(ImageFilter.MedianFilter(size=3))

    variants = [
        _preprocess(2.0, 128),
        _preprocess(3.0, 140),
        _preprocess(2.5, 100),
    ]

    configs = [
        "--psm 8  --oem 3 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
        "--psm 10 --oem 3 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
        "--psm 6  --oem 3 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
        "--psm 8  --oem 1 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
    ]

    for i in range(5):
        try:
            text = pytesseract.image_to_string(
                variants[i % len(variants)],
                config=configs[i % len(configs)],
            )
            text = re.sub(r"[^A-Z0-9]", "", text.strip().upper())
            logger.debug("OCR attempt %d: '%s'", i + 1, text)
            if 4 <= len(text) <= 8 and text.isalnum():
                return text
        except Exception as exc:
            logger.debug("OCR attempt %d error: %s", i + 1, exc)

    logger.warning("CAPTCHA OCR failed after all attempts")
    return None


def _refresh_captcha(session: requests.Session, form_data: dict) -> dict:
    """Trigger CAPTCHA refresh and return new ajax_data."""
    data = {
        **form_data,
        "ScriptManager1":  "UpMain|imgCaptcha_new",
        "__EVENTTARGET":   "imgCaptcha_new",
        "__EVENTARGUMENT": "",
        "__ASYNCPOST":     "true",
    }
    try:
        resp = session.post(BASE_URL, data=data, headers=_AJAX_HEADERS, timeout=15)
        resp.raise_for_status()
        return _parse_ajax_response(resp.text)
    except Exception as exc:
        logger.warning("CAPTCHA refresh failed: %s", exc)
        return {"panels": {}, "fields": {}}


# ─── ASP.NET AJAX helpers ─────────────────────────────────────────────────────

def _ajax_post(session: requests.Session, form_data: dict) -> dict:
    try:
        resp = session.post(BASE_URL, data=form_data, headers=_AJAX_HEADERS, timeout=30)
        resp.raise_for_status()
        return _parse_ajax_response(resp.text)
    except requests.RequestException as exc:
        raise ScraperError(f"AJAX POST failed: {exc}") from exc


def _parse_ajax_response(text: str) -> dict:
    """
    Parse ASP.NET pipe-delimited AJAX response.
    Format:  length|type|id|content|...
    """
    _BOUNDARY_TOKENS = {
        "updatePanel", "hiddenField", "asyncPostBackControlIDs",
        "postBackControlIDs", "scriptBlock", "expando", "error", "pageTitle",
    }
    result: dict = {"panels": {}, "fields": {}}
    parts = text.split("|")
    i = 0

    while i < len(parts):
        if parts[i] == "updatePanel" and i + 2 < len(parts):
            panel_id = parts[i + 1]
            j = i + 2
            while j < len(parts) and parts[j] not in _BOUNDARY_TOKENS:
                j += 1
            result["panels"][panel_id] = "|".join(parts[i + 2: j])
            i = j

        elif parts[i] == "hiddenField" and i + 2 < len(parts):
            result["fields"][parts[i + 1]] = parts[i + 2]
            i += 3

        else:
            i += 1

    if result["panels"] or result["fields"]:
        return result

    stripped = text.strip()
    if not stripped:
        return result

    html_markers = ("<html", "<!doctype", "<form", "<table", "<span", "<img", "<div", "<input", "<script")
    if any(marker in stripped.lower() for marker in html_markers):
        soup = BeautifulSoup(text, "html.parser")
        result["panels"]["__full_html__"] = text
        result["fields"] = _extract_hidden_fields(soup)
        return result

    # Some IGR responses come back as raw HTML fragments or other non-delta text.
    # Preserve the whole body so downstream parsing can still inspect it for
    # RegistrationGrid, captcha markup, or "no records" messages.
    result["panels"]["__raw_response__"] = text
    return result


def _extract_hidden_fields(soup: BeautifulSoup) -> dict:
    return {
        inp["name"]: inp.get("value", "")
        for inp in soup.find_all("input", type="hidden")
        if inp.get("name")
    }


def _update_fields_from_panels(form_data: dict, panels: dict[str, str]) -> None:
    """Parse hidden fields out of each panel and merge into form_data."""
    for content in panels.values():
        soup = BeautifulSoup(content, "html.parser")
        for inp in soup.find_all("input", type="hidden"):
            name = inp.get("name")
            if name:
                form_data[name] = inp.get("value", "")


def _resolve_village_code(village: str, panels: dict[str, str]) -> Optional[str]:
    """Return the numeric code for a village name, or the value itself if already numeric."""
    if village.isdigit():
        return village

    for content in panels.values():
        if "ddlvillage" not in content:
            continue
        soup = BeautifulSoup(content, "html.parser")
        select = soup.find("select", {"id": "ddlvillage"})
        if not select:
            continue
        for option in select.find_all("option"):
            if option.text.strip() == village.strip():
                return option.get("value")

    return None


# ─── Data extraction ──────────────────────────────────────────────────────────

def _extract_table_data(html: str) -> list[dict]:
    soup  = BeautifulSoup(html, "html.parser")
    table = soup.find("table", {"id": "RegistrationGrid"})
    if not table:
        return []

    records = []
    for row in table.find_all("tr")[1:]:   # skip header
        cells = row.find_all("td")
        if len(cells) >= 9:
            records.append({
                "doc_no":               cells[0].text.strip(),
                "deed_name":            cells[1].text.strip(),
                "registration_date":    cells[2].text.strip(),
                "sro_name":             cells[3].text.strip(),
                "seller_name":          cells[4].text.strip(),
                "purchaser_name":       cells[5].text.strip(),
                "property_description": cells[6].text.strip(),
                "sro_code":             cells[7].text.strip(),
                "status":               cells[8].text.strip(),
            })
    return records


def _extract_no_records_message(html: str) -> Optional[str]:
    soup = BeautifulSoup(html, "html.parser")
    span = soup.find("span", {"id": "lblMsgCTS1"})
    if span:
        text = span.get_text(strip=True)
        if any(kw in text for kw in ["नाही", "नहीं", "आढळून आलेली नाही", "not found", "no records"]):
            return "NO_RECORDS"
    return None
