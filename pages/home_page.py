"""
pages/home_page.py
Home / landing page POM.
"""
import logging
from playwright.sync_api import Page, expect
from pages.base_page import BasePage

logger = logging.getLogger(__name__)


class HomePage(BasePage):

    HERO_SEARCH_INPUT   = "[data-testid='hero-search'], input[placeholder*='city'], input[placeholder*='university']"
    HERO_SEARCH_BTN     = "[data-testid='hero-search-btn'], .hero-search button[type='submit']"
    NAV_LOGO            = "[data-testid='nav-logo'], a.logo, header .logo"
    CURRENCY_TOGGLE     = "[data-testid='currency-toggle'], .currency-selector, .header-currency"
    LOCATION_BANNER     = "[data-testid='location-banner'], .geo-banner"
    COOKIE_ACCEPT_BTN   = "[data-testid='cookie-accept'], #cookie-accept, .cookie-btn-accept"

    def __init__(self, page: Page):
        super().__init__(page)

    def open(self) -> "HomePage":
        self.navigate("/")
        self._accept_cookies_if_present()
        return self

    def search_for(self, query: str) -> None:
        self.fill(self.HERO_SEARCH_INPUT, query)
        self.page.keyboard.press("Enter")
        self.page.wait_for_load_state("domcontentloaded")
        logger.info(f"Searched for: {query}")

    def get_currency_display(self) -> str:
        return self.page.locator(self.CURRENCY_TOGGLE).first.inner_text().strip()

    def assert_logo_visible(self) -> None:
        expect(self.page.locator(self.NAV_LOGO).first).to_be_visible()

    def _accept_cookies_if_present(self) -> None:
        try:
            btn = self.page.locator(self.COOKIE_ACCEPT_BTN).first
            if btn.is_visible(timeout=3000):
                btn.click()
                logger.info("Accepted cookie banner")
        except Exception:
            pass
