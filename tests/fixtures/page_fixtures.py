"""
tests/fixtures/page_fixtures.py
Pytest fixtures that wire page objects to browser pages.
Import these in your test files or add to conftest.py.
"""
import pytest
from playwright.sync_api import Page, BrowserContext
from pages.home_page import HomePage
from pages.search_page import SearchPage
from pages.property_detail_page import PropertyDetailPage
from utils.network_helper import NetworkHelper
from config.config import config


# ── Standard (default locale) ─────────────────────────────────────────────────

@pytest.fixture
def home_page(page: Page) -> HomePage:
    return HomePage(page)


@pytest.fixture
def search_page(page: Page) -> SearchPage:
    return SearchPage(page)


@pytest.fixture
def property_detail_page(page: Page) -> PropertyDetailPage:
    return PropertyDetailPage(page)


# ── US context fixtures ────────────────────────────────────────────────────────

@pytest.fixture
def us_search_page(us_page: Page) -> SearchPage:
    """SearchPage wired to a US-locale browser context."""
    return SearchPage(us_page)


@pytest.fixture
def us_home_page(us_page: Page) -> HomePage:
    return HomePage(us_page)


@pytest.fixture
def us_property_detail_page(us_page: Page) -> PropertyDetailPage:
    return PropertyDetailPage(us_page)


# ── UK context fixtures ────────────────────────────────────────────────────────

@pytest.fixture
def uk_search_page(uk_page: Page) -> SearchPage:
    """SearchPage wired to a UK-locale browser context."""
    return SearchPage(uk_page)


@pytest.fixture
def uk_home_page(uk_page: Page) -> HomePage:
    return HomePage(uk_page)


@pytest.fixture
def uk_property_detail_page(uk_page: Page) -> PropertyDetailPage:
    return PropertyDetailPage(uk_page)


# ── Network helpers ────────────────────────────────────────────────────────────

@pytest.fixture
def us_network(us_page: Page) -> NetworkHelper:
    nh = NetworkHelper(us_page)
    nh.block_analytics()
    return nh


@pytest.fixture
def uk_network(uk_page: Page) -> NetworkHelper:
    nh = NetworkHelper(uk_page)
    nh.block_analytics()
    return nh


# ── Pre-warmed search fixture ──────────────────────────────────────────────────

@pytest.fixture
def us_search_results(us_search_page: SearchPage) -> SearchPage:
    """SearchPage already navigated to US city search results."""
    us_search_page.goto_search(config.geo.US_SEARCH_CITY)
    return us_search_page


@pytest.fixture
def uk_search_results(uk_search_page: SearchPage) -> SearchPage:
    """SearchPage already navigated to UK city search results."""
    uk_search_page.goto_search(config.geo.UK_SEARCH_CITY)
    return uk_search_page
