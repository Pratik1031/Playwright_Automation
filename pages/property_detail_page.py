"""
pages/property_detail_page.py
Property detail page POM.
"""
import logging
import re
from playwright.sync_api import Page, expect
from pages.base_page import BasePage

logger = logging.getLogger(__name__)


class PropertyDetailPage(BasePage):

    PROPERTY_TITLE     = "[data-testid='property-title'], h1.property-name, h1"
    PROPERTY_PRICE     = "[data-testid='property-price'], .price-amount, .price"
    PROPERTY_ADDRESS   = "[data-testid='property-address'], .property-address"
    PROPERTY_RATING    = "[data-testid='property-rating'], .rating-score"
    AMENITY_LIST       = "[data-testid='amenity-item'], .amenity-item, .amenities li"
    BOOK_NOW_BTN       = "[data-testid='book-now'], button.book-now, .cta-book"
    GALLERY_IMAGES     = "[data-testid='gallery-image'], .property-gallery img"
    UNIVERSITY_BADGE   = "[data-testid='nearby-university'], .university-tag"
    BREADCRUMB         = "nav[aria-label='breadcrumb'], .breadcrumbs"
    CURRENCY_LABEL     = "[data-testid='currency-label'], .price-currency"

    def __init__(self, page: Page):
        super().__init__(page)

    def get_title(self) -> str:
        return self.page.locator(self.PROPERTY_TITLE).first.inner_text().strip()

    def get_price_text(self) -> str:
        return self.page.locator(self.PROPERTY_PRICE).first.inner_text().strip()

    def get_price_numeric(self) -> float:
        price_text = self.get_price_text()
        nums = re.findall(r"[\d,]+\.?\d*", price_text.replace(",", ""))
        return float(nums[0]) if nums else 0.0

    def get_currency_symbol(self) -> str:
        price_text = self.get_price_text()
        if "$" in price_text:
            return "$"
        if "£" in price_text:
            return "£"
        if "€" in price_text:
            return "€"
        return ""

    def get_address(self) -> str:
        return self.page.locator(self.PROPERTY_ADDRESS).first.inner_text().strip()

    def assert_title_not_empty(self) -> None:
        title = self.get_title()
        assert len(title) > 0, "Property title is empty"
        logger.info(f"Property title: '{title}' ✓")

    def assert_price_currency(self, expected_symbol: str) -> None:
        symbol = self.get_currency_symbol()
        assert symbol == expected_symbol, (
            f"Expected currency '{expected_symbol}', got '{symbol}' in '{self.get_price_text()}'"
        )
        logger.info(f"Price currency '{symbol}' matches expected ✓")

    def assert_book_button_visible(self) -> None:
        expect(self.page.locator(self.BOOK_NOW_BTN).first).to_be_visible()

    def assert_details_complete(self, currency_symbol: str = "") -> None:
        """One-shot assertion: all key detail sections are present."""
        self.assert_title_not_empty()
        self.assert_book_button_visible()
        if currency_symbol:
            self.assert_price_currency(currency_symbol)
        logger.info("Property detail page: all assertions passed ✓")
