"""
pages/search_page.py
Search page POM — covers map-pin interactions, filters, and results.
"""
import logging
import re
from typing import Optional
from playwright.sync_api import Page, Locator, expect, TimeoutError as PWTimeoutError
from pages.base_page import BasePage
from utils.retry_helper import with_retry

logger = logging.getLogger(__name__)


class SearchPage(BasePage):

    # ── Selectors ─────────────────────────────────────────────────────────────
    SEARCH_INPUT           = "[data-testid='search-input'], input[placeholder*='Search']"
    SEARCH_BUTTON          = "[data-testid='search-btn'], button[type='submit']"
    FILTER_PANEL           = "[data-testid='filter-panel'], .filter-sidebar"
    RESULT_CARDS           = "[data-testid='property-card'], .property-card"
    RESULT_COUNT           = "[data-testid='result-count'], .results-count"

    # Map selectors
    MAP_CONTAINER          = "[data-testid='map-container'], #map, .mapboxgl-map, .leaflet-container"
    MAP_CANVAS             = "canvas.mapboxgl-canvas, .leaflet-pane canvas, canvas[aria-label]"
    MAP_PIN_SVG            = "svg [data-testid^='map-pin'], svg .map-marker, svg circle[data-property-id]"
    MAP_PIN_BY_ID          = "svg [data-property-id='{property_id}'], [data-testid='map-pin-{property_id}']"
    MAP_PIN_POPUP          = "[data-testid='map-popup'], .mapboxgl-popup, .leaflet-popup"
    MAP_PIN_POPUP_TITLE    = "[data-testid='popup-title'], .popup-property-name, .mapboxgl-popup-content h3"
    MAP_PIN_POPUP_PRICE    = "[data-testid='popup-price'], .popup-price, .mapboxgl-popup-content .price"
    MAP_LOADING_INDICATOR  = ".map-loading, [data-testid='map-loading']"

    # Property detail selectors
    PROPERTY_DETAIL_TITLE  = "[data-testid='property-title'], h1.property-name"
    PROPERTY_DETAIL_PRICE  = "[data-testid='property-price'], .price-display"
    PROPERTY_DETAIL_ADDR   = "[data-testid='property-address'], .property-address"

    def __init__(self, page: Page):
        super().__init__(page)

    # ── Navigation ────────────────────────────────────────────────────────────

    def goto_search(self, city: str = "") -> "SearchPage":
        self.navigate(f"/search?location={city}" if city else "/search")
        self._wait_for_map_ready()
        return self

    def search_city(self, city: str) -> "SearchPage":
        self.fill(self.SEARCH_INPUT, city)
        self.page.keyboard.press("Enter")
        self._wait_for_map_ready()
        self._wait_for_results()
        return self

    # ── Map Interactions ──────────────────────────────────────────────────────

    def wait_for_map_pins(self, min_pins: int = 1, timeout: int = 15000) -> int:
        """Wait until at least `min_pins` map pins are visible."""
        logger.info(f"Waiting for ≥{min_pins} map pins…")
        try:
            self.page.wait_for_function(
                f"""() => {{
                    const pins = document.querySelectorAll(
                        'svg [data-property-id], [data-testid^="map-pin"], svg circle.map-pin'
                    );
                    return pins.length >= {min_pins};
                }}""",
                timeout=timeout
            )
        except PWTimeoutError:
            logger.warning("Timed out waiting for map pins — proceeding with what's available")
        count = self.page.locator("[data-property-id], [data-testid^='map-pin']").count()
        logger.info(f"Found {count} map pins")
        return count

    def click_map_pin_by_property_id(self, property_id: str) -> "SearchPage":
        """
        Strategy 1: Click a pin using its data-property-id attribute (most reliable).
        The map renders SVG pins with data-property-id attributes that we target directly.
        """
        selector = self.MAP_PIN_BY_ID.format(property_id=property_id)
        logger.info(f"Clicking map pin for property: {property_id}")

        @with_retry(max_attempts=3, delay=1.5)
        def _click():
            pin = self.page.locator(selector).first
            pin.wait_for(state="visible", timeout=8000)
            pin.scroll_into_view_if_needed()
            pin.click()

        _click()
        self._wait_for_popup()
        return self

    def click_map_pin_by_index(self, index: int = 0) -> "SearchPage":
        """
        Strategy 2: Click the Nth visible pin (by DOM order).
        Use when property IDs are unknown — good for smoke/exploratory tests.
        """
        logger.info(f"Clicking map pin at index {index}")
        pins = self.page.locator(
            "svg [data-property-id], [data-testid^='map-pin'], svg circle.map-pin"
        )
        pin = pins.nth(index)
        pin.wait_for(state="visible", timeout=8000)
        pin.click()
        self._wait_for_popup()
        return self

    def click_map_pin_by_coordinates(self, x: float, y: float, relative: bool = True) -> "SearchPage":
        """
        Strategy 3: Click at explicit (x, y) within the map canvas.
        Use for canvas-based maps (Mapbox/Google Maps) where pins are rasterized and
        have no accessible DOM nodes.

        Args:
            x, y: Pixel coordinates.
            relative: If True, x/y are fractions (0.0–1.0) of the map bounding box.
        """
        map_el = self.page.locator(self.MAP_CONTAINER).first
        map_el.wait_for(state="visible", timeout=10000)
        bbox = map_el.bounding_box()

        if relative:
            abs_x = bbox["x"] + bbox["width"] * x
            abs_y = bbox["y"] + bbox["height"] * y
        else:
            abs_x = bbox["x"] + x
            abs_y = bbox["y"] + y

        logger.info(f"Clicking map canvas at absolute ({abs_x:.1f}, {abs_y:.1f})")
        self.page.mouse.click(abs_x, abs_y)
        self._wait_for_popup()
        return self

    def click_map_pin_by_aria_label(self, label_fragment: str) -> "SearchPage":
        """
        Strategy 4: Accessibility-based click — best for Leaflet/SVG maps
        that expose aria-label on markers.
        """
        selector = f"[aria-label*='{label_fragment}']"
        logger.info(f"Clicking map pin with aria-label containing: {label_fragment}")
        self.page.locator(selector).first.click()
        self._wait_for_popup()
        return self

    def get_all_pin_property_ids(self) -> list[str]:
        """Return all property IDs currently visible on the map."""
        pins = self.page.locator("[data-property-id]").all()
        ids = [p.get_attribute("data-property-id") for p in pins if p.get_attribute("data-property-id")]
        logger.info(f"Collected {len(ids)} pin property IDs")
        return ids

    # ── Map Popup Assertions ──────────────────────────────────────────────────

    def get_popup_title(self) -> str:
        return self.page.locator(self.MAP_PIN_POPUP_TITLE).first.inner_text().strip()

    def get_popup_price(self) -> str:
        return self.page.locator(self.MAP_PIN_POPUP_PRICE).first.inner_text().strip()

    def assert_popup_visible(self) -> None:
        expect(self.page.locator(self.MAP_PIN_POPUP).first).to_be_visible()
        logger.info("Map popup is visible ✓")

    def assert_popup_contains_currency(self, symbol: str) -> None:
        price_text = self.get_popup_price()
        assert symbol in price_text, (
            f"Expected currency symbol '{symbol}' in popup price '{price_text}'"
        )
        logger.info(f"Popup price '{price_text}' contains '{symbol}' ✓")

    def click_popup_view_details(self) -> None:
        """Navigate from popup → property detail page."""
        self.page.locator(
            "[data-testid='popup-view-details'], .popup-cta a, .mapboxgl-popup-content a"
        ).first.click()
        self.page.wait_for_load_state("domcontentloaded")

    # ── Result List ───────────────────────────────────────────────────────────

    def get_result_count(self) -> int:
        text = self.page.locator(self.RESULT_COUNT).first.inner_text()
        numbers = re.findall(r"\d+", text)
        return int(numbers[0]) if numbers else 0

    def get_first_property_price(self) -> str:
        card = self.page.locator(self.RESULT_CARDS).first
        return card.locator(".price, [data-testid='card-price']").inner_text().strip()

    def get_all_visible_prices(self) -> list[str]:
        cards = self.page.locator(self.RESULT_CARDS).all()
        prices = []
        for card in cards:
            try:
                price = card.locator(".price, [data-testid='card-price']").inner_text().strip()
                prices.append(price)
            except Exception:
                pass
        return prices

    # ── Currency Assertions ───────────────────────────────────────────────────

    def assert_all_prices_in_currency(self, symbol: str) -> None:
        """Verify every visible price on the search results page shows correct currency."""
        prices = self.get_all_visible_prices()
        assert len(prices) > 0, "No prices found on search page"
        for price in prices:
            assert symbol in price, (
                f"Expected '{symbol}' in price '{price}' — currency mismatch!"
            )
        logger.info(f"All {len(prices)} prices show '{symbol}' ✓")

    def assert_currency_selector_shows(self, currency_code: str) -> None:
        selector = "[data-testid='currency-selector'], .currency-toggle, .currency-select"
        text = self.page.locator(selector).first.inner_text()
        assert currency_code in text, f"Expected currency '{currency_code}', got '{text}'"

    # ── Private Helpers ───────────────────────────────────────────────────────

    def _wait_for_map_ready(self, timeout: int = 20000) -> None:
        try:
            # Wait for any map loading spinner to disappear
            loader = self.page.locator(self.MAP_LOADING_INDICATOR)
            if loader.is_visible():
                loader.wait_for(state="hidden", timeout=timeout)
            # Wait for map canvas to be attached
            self.page.locator(f"{self.MAP_CONTAINER}, {self.MAP_CANVAS}").first.wait_for(
                state="attached", timeout=timeout
            )
        except PWTimeoutError:
            logger.warning("Map did not signal ready — proceeding")

    def _wait_for_results(self, timeout: int = 15000) -> None:
        try:
            self.page.locator(self.RESULT_CARDS).first.wait_for(state="visible", timeout=timeout)
        except PWTimeoutError:
            logger.warning("No result cards appeared within timeout")

    def _wait_for_popup(self, timeout: int = 8000) -> None:
        try:
            self.page.locator(self.MAP_PIN_POPUP).first.wait_for(state="visible", timeout=timeout)
            logger.info("Map popup appeared ✓")
        except PWTimeoutError:
            logger.warning("Map popup did not appear — pin click may have missed")
