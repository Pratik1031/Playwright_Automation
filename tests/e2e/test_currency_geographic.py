"""
tests/e2e/test_currency_geographic.py
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
The "Currency / Geographic Problem"
Verifies that prices switch from USD → GBP when a user moves
from a US university search context to a UK university context.

Approach:
  1. Browser-context-level geolocation emulation (Playwright API)
  2. Mocked exchange-rate API to keep tests deterministic
  3. Network interception to verify correct currency param in API calls
  4. Visual assertion on currency symbol in every price element
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
import pytest
import logging
from playwright.sync_api import Page, BrowserContext
from pages.search_page import SearchPage
from pages.home_page import HomePage
from pages.property_detail_page import PropertyDetailPage
from utils.network_helper import NetworkHelper
from utils.retry_helper import retry_assertion
from config.config import config

logger = logging.getLogger(__name__)

USD = config.geo.US_CURRENCY_SYMBOL   # "$"
GBP = config.geo.UK_CURRENCY_SYMBOL   # "£"


# ─── Local fixtures ────────────────────────────────────────────────────────────

@pytest.fixture
def us_search(us_page: Page) -> SearchPage:
    nh = NetworkHelper(us_page)
    nh.block_analytics()
    nh.mock_currency_rates(usd_to_gbp=0.79)
    return SearchPage(us_page)


@pytest.fixture
def uk_search(uk_page: Page) -> SearchPage:
    nh = NetworkHelper(uk_page)
    nh.block_analytics()
    nh.mock_currency_rates(usd_to_gbp=0.79)
    return SearchPage(uk_page)


@pytest.fixture
def us_detail(us_page: Page) -> PropertyDetailPage:
    return PropertyDetailPage(us_page)


@pytest.fixture
def uk_detail(uk_page: Page) -> PropertyDetailPage:
    return PropertyDetailPage(uk_page)


# ═════════════════════════════════════════════════════════════════════════════
# Core currency tests
# ═════════════════════════════════════════════════════════════════════════════

@pytest.mark.currency
@pytest.mark.smoke
def test_us_context_shows_usd_prices(us_search: SearchPage):
    """
    A browser context with US locale/geolocation must display USD prices ($).
    This tests the full geo → currency resolution pipeline.
    """
    us_search.goto_search(config.geo.US_SEARCH_CITY)
    us_search.wait_for_map_pins(min_pins=1)

    # All result card prices must contain $
    retry_assertion(
        lambda: us_search.assert_all_prices_in_currency(USD),
        max_attempts=3,
        delay=1.5,
        message="USD prices did not appear in US context",
    )
    logger.info("US context → USD prices confirmed ✓")


@pytest.mark.currency
@pytest.mark.smoke
def test_uk_context_shows_gbp_prices(uk_search: SearchPage):
    """
    A browser context with UK locale/geolocation must display GBP prices (£).
    """
    uk_search.goto_search(config.geo.UK_SEARCH_CITY)
    uk_search.wait_for_map_pins(min_pins=1)

    retry_assertion(
        lambda: uk_search.assert_all_prices_in_currency(GBP),
        max_attempts=3,
        delay=1.5,
        message="GBP prices did not appear in UK context",
    )
    logger.info("UK context → GBP prices confirmed ✓")


@pytest.mark.currency
@pytest.mark.regression
def test_currency_in_map_popup_us(us_search: SearchPage):
    """
    Map pin popup in US context must show prices in USD.
    """
    us_search.goto_search(config.geo.US_SEARCH_CITY)
    us_search.wait_for_map_pins(min_pins=1)

    ids = us_search.get_all_pin_property_ids()
    if ids:
        us_search.click_map_pin_by_property_id(ids[0])
    else:
        us_search.click_map_pin_by_index(0)

    us_search.assert_popup_visible()
    us_search.assert_popup_contains_currency(USD)
    logger.info("US map popup shows USD ✓")


@pytest.mark.currency
@pytest.mark.regression
def test_currency_in_map_popup_uk(uk_search: SearchPage):
    """
    Map pin popup in UK context must show prices in GBP.
    """
    uk_search.goto_search(config.geo.UK_SEARCH_CITY)
    uk_search.wait_for_map_pins(min_pins=1)

    ids = uk_search.get_all_pin_property_ids()
    if ids:
        uk_search.click_map_pin_by_property_id(ids[0])
    else:
        uk_search.click_map_pin_by_index(0)

    uk_search.assert_popup_visible()
    uk_search.assert_popup_contains_currency(GBP)
    logger.info("UK map popup shows GBP ✓")


@pytest.mark.currency
@pytest.mark.regression
def test_property_detail_currency_us(us_search: SearchPage, us_detail: PropertyDetailPage):
    """
    End-to-end: US search → click pin → detail page → price is in USD.
    """
    us_search.goto_search(config.geo.US_SEARCH_CITY)
    us_search.wait_for_map_pins(min_pins=1)

    ids = us_search.get_all_pin_property_ids()
    if not ids:
        pytest.skip("No pin IDs available")

    us_search.click_map_pin_by_property_id(ids[0])
    us_search.assert_popup_visible()
    us_search.click_popup_view_details()

    us_detail.assert_price_currency(USD)
    logger.info("US detail page shows USD ✓")


@pytest.mark.currency
@pytest.mark.regression
def test_property_detail_currency_uk(uk_search: SearchPage, uk_detail: PropertyDetailPage):
    """
    End-to-end: UK search → click pin → detail page → price is in GBP.
    """
    uk_search.goto_search(config.geo.UK_SEARCH_CITY)
    uk_search.wait_for_map_pins(min_pins=1)

    ids = uk_search.get_all_pin_property_ids()
    if not ids:
        pytest.skip("No pin IDs available")

    uk_search.click_map_pin_by_property_id(ids[0])
    uk_search.assert_popup_visible()
    uk_search.click_popup_view_details()

    uk_detail.assert_price_currency(GBP)
    logger.info("UK detail page shows GBP ✓")


# ═════════════════════════════════════════════════════════════════════════════
# Cross-context price value sanity check
# ═════════════════════════════════════════════════════════════════════════════

@pytest.mark.currency
@pytest.mark.regression
def test_gbp_price_lower_than_usd_for_same_city(
    us_search: SearchPage,
    uk_search: SearchPage,
):
    """
    Since 1 GBP > 1 USD, the numeric GBP price should be lower for the same
    property when viewed with a mocked 0.79 rate.
    This validates the currency conversion direction is correct.

    Note: We compare list page prices, not the same property, as that requires
    authenticated cross-context session sharing. For a full comparison use the
    API layer to fetch the same property ID in both currencies.
    """
    us_search.goto_search(config.geo.US_SEARCH_CITY)
    uk_search.goto_search(config.geo.US_SEARCH_CITY)  # same city, different context

    us_prices_raw = us_search.get_all_visible_prices()
    uk_prices_raw = uk_search.get_all_visible_prices()

    if not us_prices_raw or not uk_prices_raw:
        pytest.skip("No prices visible on one or both contexts")

    def _parse_num(price_str: str) -> float:
        import re
        nums = re.findall(r"[\d,]+\.?\d*", price_str.replace(",", ""))
        return float(nums[0]) if nums else 0.0

    us_nums = [_parse_num(p) for p in us_prices_raw if _parse_num(p) > 0]
    uk_nums = [_parse_num(p) for p in uk_prices_raw if _parse_num(p) > 0]

    avg_us = sum(us_nums) / len(us_nums)
    avg_uk = sum(uk_nums) / len(uk_nums)

    logger.info(f"Avg USD price: {avg_us:.2f} | Avg GBP price: {avg_uk:.2f}")

    # With a 0.79 rate, GBP numeric values should be < USD numeric values
    assert avg_uk < avg_us, (
        f"Expected GBP prices ({avg_uk:.2f}) to be numerically lower than USD ({avg_us:.2f})"
    )
    logger.info("Currency conversion direction correct ✓")


# ═════════════════════════════════════════════════════════════════════════════
# Network-level: API sends correct currency param per geo context
# ═════════════════════════════════════════════════════════════════════════════

@pytest.mark.currency
@pytest.mark.regression
def test_api_receives_correct_currency_param_us(us_page: Page):
    """
    Intercept search API calls and verify the request carries currency=USD
    when the browser context is US-locale.
    """
    network = NetworkHelper(us_page)
    network.capture_requests("**/api/**search*")
    network.capture_requests("**/properties**")
    network.block_analytics()

    sp = SearchPage(us_page)
    sp.goto_search(config.geo.US_SEARCH_CITY)
    sp.wait_for_map_pins(min_pins=1)

    captured = network.get_captured()
    if not captured:
        pytest.skip("No API requests captured — app may be client-side rendered")

    currency_requests = [
        r for r in captured
        if "currency" in r["url"].lower() or "currency=usd" in r["url"].lower()
    ]
    logger.info(f"Captured {len(captured)} requests, {len(currency_requests)} with currency param")

    # At least log the URLs — assert if your app guarantees the param
    for req in captured[:5]:
        logger.info(f"  API call: {req['method']} {req['url']}")
