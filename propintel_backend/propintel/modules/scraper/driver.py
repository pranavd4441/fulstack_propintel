"""
modules/scraper/driver.py

Selenium WebDriver factory.

All scrapers must obtain their driver through `build_driver()` rather
than instantiating webdriver.Chrome() directly.  This gives us a single
place to control Chrome flags, headless mode, timeouts, and
anti-detection options — and makes testing easier (swap the factory).

Usage
-----
from modules.scraper.driver import build_driver, quit_driver

driver = build_driver()
try:
    driver.get("https://...")
    ...
finally:
    quit_driver(driver)

Or use the context manager:

    from modules.scraper.driver import managed_driver
    with managed_driver() as driver:
        driver.get("https://...")
"""
from __future__ import annotations

import logging
from contextlib import contextmanager

from django.conf import settings
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

logger = logging.getLogger("propintel.scraper.driver")

# Pull config from settings.SCRAPER (set in propintel/settings.py)
_SCRAPER_CONF = getattr(settings, "SCRAPER", {})


def _build_options(headless: bool | None = None) -> Options:
    options = Options()

    use_headless = headless if headless is not None else _SCRAPER_CONF.get("HEADLESS", True)
    if use_headless:
        options.add_argument("--headless=new")          # Chrome 112+ headless flag

    # Anti-detection
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)

    # Stability on Linux servers / Docker
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-extensions")
    options.add_argument("--start-maximized")

    # Important: lets us interact with dropdowns before full page load
    options.page_load_strategy = "eager"

    return options


def build_driver(headless: bool | None = None) -> webdriver.Chrome:
    """
    Build and return a configured Chrome WebDriver instance.

    Parameters
    ----------
    headless : override the SCRAPER.HEADLESS setting for this driver instance.
    """
    options = _build_options(headless=headless)

    try:
        # Try to use webdriver-manager for automatic chromedriver resolution
        from webdriver_manager.chrome import ChromeDriverManager
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
    except ImportError:
        # Fall back to system chromedriver if webdriver-manager is not installed
        driver = webdriver.Chrome(options=options)

    page_load_timeout = _SCRAPER_CONF.get("PAGE_LOAD_TIMEOUT", 60)
    script_timeout = _SCRAPER_CONF.get("REQUEST_TIMEOUT", 30)

    driver.set_page_load_timeout(page_load_timeout)
    driver.set_script_timeout(script_timeout)

    logger.debug(
        "Driver created: headless=%s page_load_timeout=%s",
        headless, page_load_timeout,
    )
    return driver


def quit_driver(driver: webdriver.Chrome) -> None:
    """Safely quit a driver, swallowing errors if it's already closed."""
    try:
        driver.quit()
        logger.debug("Driver quit cleanly.")
    except Exception as exc:
        logger.warning("Error while quitting driver: %s", exc)


@contextmanager
def managed_driver(headless: bool | None = None):
    """
    Context manager that builds a driver and guarantees quit() on exit.

    Usage
    -----
    with managed_driver() as driver:
        driver.get("https://...")
    """
    driver = build_driver(headless=headless)
    try:
        yield driver
    finally:
        quit_driver(driver)
