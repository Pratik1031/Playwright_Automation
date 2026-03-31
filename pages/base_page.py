"""
pages/base_page.py
All page objects inherit from BasePage.
Wraps Playwright's Page with retry logic, smart waits, and helpers.
"""
import logging
from typing import Optional
from playwright.sync_api import Page, Locator, expect, TimeoutError as PWTimeoutError
from config.config import config
from utils.retry_helper import with_retry

logger = logging.getLogger(__name__)


class BasePage:
    def __init__(self, page: Page):
        self.page = page
        self.base_url = config.base_url
        self.timeout = config.browser.timeout

    # ─── Navigation ───────────────────────────────────────────────────────────

    def navigate(self, path: str = "") -> None:
        url = f"{self.base_url}{path}"
        logger.info(f"Navigating → {url}")
        self.page.goto(url, wait_until="domcontentloaded")
        self.wait_for_page_stable()

    def wait_for_page_stable(self) -> None:
        """Wait for network idle + no spinning loaders."""
        try:
            self.page.wait_for_load_state("networkidle", timeout=15000)
        except PWTimeoutError:
            logger.warning("Network did not reach idle — continuing anyway")

    # ─── Smart Element Interactions ───────────────────────────────────────────

    def click(self, selector: str, timeout: Optional[int] = None) -> None:
        loc = self._locator(selector, timeout)
        loc.wait_for(state="visible", timeout=timeout or self.timeout)
        loc.scroll_into_view_if_needed()
        loc.click()
        logger.debug(f"Clicked: {selector}")

    def fill(self, selector: str, value: str, timeout: Optional[int] = None) -> None:
        loc = self._locator(selector, timeout)
        loc.wait_for(state="visible", timeout=timeout or self.timeout)
        loc.clear()
        loc.fill(value)
        logger.debug(f"Filled '{selector}' with '{value}'")

    def get_text(self, selector: str) -> str:
        return self._locator(selector).inner_text().strip()

    def is_visible(self, selector: str, timeout: int = 5000) -> bool:
        try:
            self._locator(selector).wait_for(state="visible", timeout=timeout)
            return True
        except PWTimeoutError:
            return False

    def hover(self, selector: str) -> None:
        self._locator(selector).hover()

    def select_option(self, selector: str, value: str) -> None:
        self._locator(selector).select_option(value=value)

    def wait_for_selector(self, selector: str, timeout: Optional[int] = None) -> Locator:
        loc = self._locator(selector)
        loc.wait_for(state="visible", timeout=timeout or self.timeout)
        return loc

    # ─── Assertions (wrapped for better logging) ──────────────────────────────

    def assert_visible(self, selector: str, message: str = "") -> None:
        logger.info(f"Asserting visible: {selector} {message}")
        expect(self._locator(selector)).to_be_visible()

    def assert_text(self, selector: str, expected: str) -> None:
        logger.info(f"Asserting text on {selector} == '{expected}'")
        expect(self._locator(selector)).to_have_text(expected)

    def assert_url_contains(self, fragment: str) -> None:
        expect(self.page).to_have_url(f".*{fragment}.*")

    # ─── Screenshot / Debug ───────────────────────────────────────────────────

    def take_screenshot(self, name: str) -> None:
        import os
        os.makedirs("reports/screenshots", exist_ok=True)
        path = f"reports/screenshots/{name}.png"
        self.page.screenshot(path=path, full_page=True)
        logger.info(f"Screenshot saved: {path}")

    # ─── Internals ────────────────────────────────────────────────────────────

    def _locator(self, selector: str, timeout: Optional[int] = None) -> Locator:
        return self.page.locator(selector)
