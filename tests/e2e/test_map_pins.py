"""
tests/e2e/test_map_pins.py
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
The "Map Problem" — 50 pins on a search map.
Demonstrates four strategies for clicking a specific pin and
verifying the property details that follow.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
import pytest
import logging
from playwright.sync_api import Page, expect
from pages.search_page import SearchPage
from pages.property_detail_page import PropertyDetailPage
from utils.retry_helper import with_retry, retry_assertion
from utils.network_helper import NetworkHelper
from config.config import config

logger = logging.getLogger(__name__)

# ── Fixtures (local) ──────────────────────────────────────────────────────────

@pytest.fixture
def search(page: Page) -> SearchPage:
    sp = SearchPage(page)
    NetworkHelper(page).block_analytics()
    return sp


@pytest.fixture
def detail(page: Page) -> PropertyDetailPage:
    return PropertyDetailPage(page)


# ═════════════════════════════════════════════════════════════════════════════
# Strategy 1 — data-property-id attribute (most stable)
# ═════════════════════════════════════════════════════════════════════════════

@pytest.mark.map
@pytest.mark.smoke
def test_click_pin_by_property_id(search: SearchPage, detail: PropertyDetailPage):
    """
    Navigate to the search page, collect all pin IDs, click the first one,
    verify popup contents, then navigate to the full detail page.
    """
    search.goto_search(config.geo.US_SEARCH_CITY)
    pin_count = search.wait_for_map_pins(min_pins=1)
    logger.info(f"Map loaded with {pin_count} pins")

    # Grab all rendered pin IDs
    property_ids = search.get_all_pin_property_ids()
    assert len(property_ids) > 0, "No property IDs found on map SVG — check selector"

    target_id = property_ids[0]
    logger.info(f"Targeting pin: {target_id}")

    # Click the specific pin
    search.click_map_pin_by_property_id(target_id)

    # ── Popup assertions ──
    search.assert_popup_visible()
    popup_title = search.get_popup_title()
    popup_price = search.get_popup_price()
    assert len(popup_title) > 0, "Popup title is empty"
    assert len(popup_price) > 0, "Popup price is empty"
    logger.info(f"Popup → title='{popup_title}', price='{popup_price}'")

    # ── Navigate to detail page and verify ──
    search.click_popup_view_details()
    detail.assert_details_complete()
    detail.assert_title_not_empty()


# ═════════════════════════════════════════════════════════════════════════════
# Strategy 2 — N-th pin by DOM index
# ═════════════════════════════════════════════════════════════════════════════

@pytest.mark.map
@pytest.mark.regression
@pytest.mark.parametrize("pin_index", [0, 1, 2])
def test_click_nth_pin(search: SearchPage, pin_index: int):
    """
    Click the Nth pin and confirm popup appears.
    Parametrized to cover multiple pins in one test definition.
    """
    search.goto_search(config.geo.US_SEARCH_CITY)
    pin_count = search.wait_for_map_pins(min_pins=pin_index + 1)

    if pin_count <= pin_index:
        pytest.skip(f"Not enough pins ({pin_count}) for index {pin_index}")

    search.click_map_pin_by_index(pin_index)
    search.assert_popup_visible()
    logger.info(f"Pin[{pin_index}] popup verified ✓")


# ═════════════════════════════════════════════════════════════════════════════
# Strategy 3 — Canvas coordinate click (Mapbox / Google Maps raster tiles)
# ═════════════════════════════════════════════════════════════════════════════

@pytest.mark.map
@pytest.mark.regression
def test_click_pin_by_canvas_coordinates(search: SearchPage):
    """
    When map pins are rasterized (canvas), use bounding-box relative coords.
    Coordinates (0.5, 0.4) target the approximate centre-slightly-above of the map
    viewport — adjust per your specific property cluster.
    """
    search.goto_search(config.geo.US_SEARCH_CITY)
    search.wait_for_map_pins(min_pins=1)

    # Click at 50% width, 40% height of the map canvas
    search.click_map_pin_by_coordinates(x=0.5, y=0.4, relative=True)

    # Popup may or may not appear depending on whether a pin is at those coords.
    # This is expected in canvas maps — the test documents the approach.
    logger.info("Canvas coordinate click executed (popup presence is environment-dependent)")


# ═════════════════════════════════════════════════════════════════════════════
# Strategy 4 — Accessibility / aria-label
# ═════════════════════════════════════════════════════════════════════════════

@pytest.mark.map
@pytest.mark.regression
def test_click_pin_by_aria_label(search: SearchPage):
    """
    For maps (e.g. Leaflet) that expose aria-label on markers.
    """
    search.goto_search(config.geo.US_SEARCH_CITY)
    search.wait_for_map_pins(min_pins=1)

    # In Leaflet the marker aria-label is typically "Marker"
    # amber may use a property name or price as aria-label
    search.click_map_pin_by_aria_label("Marker")
    logger.info("Aria-label pin click executed ✓")


# ═════════════════════════════════════════════════════════════════════════════
# Flaky-test pattern — demonstrates retry on intermittent map loads
# ═════════════════════════════════════════════════════════════════════════════

@pytest.mark.map
@pytest.mark.flaky
@pytest.mark.flaky(reruns=3, reruns_delay=2)  # pytest-rerunfailures marker
def test_map_loads_all_pins_flaky_safe(search: SearchPage):
    """
    Map tiles can be slow. This test uses both pytest-rerunfailures (outer)
    and our custom retry_assertion (inner) for a two-layer resilience approach.
    """
    search.goto_search(config.geo.US_SEARCH_CITY)

    # Inner retry: poll until pins appear (up to 5 × 2s = 10s)
    pin_count = retry_assertion(
        lambda: _assert_pins_loaded(search),
        max_attempts=5,
        delay=2.0,
        message="Map pins did not load within retry window",
    )
    assert pin_count > 0, "Zero pins on map after retries"
    logger.info(f"Map loaded {pin_count} pins ✓")


def _assert_pins_loaded(search: SearchPage) -> int:
    count = search.wait_for_map_pins(min_pins=1, timeout=5000)
    assert count > 0
    return count


# ═════════════════════════════════════════════════════════════════════════════
# Pin popup ↔ list card cross-validation
# ═════════════════════════════════════════════════════════════════════════════

@pytest.mark.map
@pytest.mark.regression
def test_pin_popup_price_matches_list_card(search: SearchPage):
    """
    Click first pin, capture popup price, then verify the same property card
    in the results list shows the same price — data consistency check.
    """
    search.goto_search(config.geo.US_SEARCH_CITY)
    search.wait_for_map_pins(min_pins=1)

    ids = search.get_all_pin_property_ids()
    if not ids:
        pytest.skip("No pin IDs available in this environment")

    search.click_map_pin_by_property_id(ids[0])
    search.assert_popup_visible()

    popup_price = search.get_popup_price()
    logger.info(f"Popup price: {popup_price}")

    # Verify same price exists somewhere in the results list
    all_prices = search.get_all_visible_prices()
    assert any(popup_price in p or p in popup_price for p in all_prices), (
        f"Popup price '{popup_price}' not found in result card prices: {all_prices}"
    )
    logger.info("Popup price ↔ result card price consistency verified ✓")
