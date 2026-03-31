"""
conftest.py
Root-level fixtures: browser, page, network interception, geo-context, auth.
All fixtures are config-driven via config/config.py.
"""
import os
import pytest
import logging
from typing import Generator
from playwright.sync_api import (
    Browser, BrowserContext, Page, Playwright,
    sync_playwright, Route, Request as PWRequest
)
from config.config import config
from utils.network_helper import NetworkHelper
from utils.retry_helper import with_retry

logger = logging.getLogger(__name__)


# ─── Browser / Context Lifecycle ──────────────────────────────────────────────

@pytest.fixture(scope="session")
def playwright_instance() -> Generator[Playwright, None, None]:
    with sync_playwright() as pw:
        yield pw


@pytest.fixture(scope="session")
def browser(playwright_instance: Playwright) -> Generator[Browser, None, None]:
    browser_type = getattr(playwright_instance, config.browser.browser_type)
    b = browser_type.launch(
        headless=config.browser.headless,
        slow_mo=config.browser.slow_mo,
        args=["--disable-dev-shm-usage", "--no-sandbox"],
    )
    logger.info(f"Launched {config.browser.browser_type} | headless={config.browser.headless}")
    yield b
    b.close()


@pytest.fixture(scope="function")
def context(browser: Browser) -> Generator[BrowserContext, None, None]:
    """Default context with video/trace/screenshot recording."""
    ctx = browser.new_context(
        viewport={"width": config.browser.viewport_width, "height": config.browser.viewport_height},
        base_url=config.base_url,
        record_video_dir="reports/videos/" if config.browser.video != "off" else None,
        record_video_size={"width": config.browser.viewport_width, "height": config.browser.viewport_height},
    )
    ctx.set_default_timeout(config.browser.timeout)
    ctx.set_default_navigation_timeout(config.browser.navigation_timeout)

    if config.browser.trace != "off":
        ctx.tracing.start(screenshots=True, snapshots=True, sources=True)

    yield ctx

    # ── Teardown ──
    _handle_trace(ctx)
    ctx.close()


@pytest.fixture(scope="function")
def page(context: BrowserContext) -> Generator[Page, None, None]:
    p = context.new_page()
    p.set_default_timeout(config.browser.timeout)

    # Attach console error listener
    p.on("console", lambda msg: logger.warning(f"[BROWSER CONSOLE] {msg.type}: {msg.text}") if msg.type == "error" else None)
    p.on("pageerror", lambda err: logger.error(f"[PAGE ERROR] {err}"))

    yield p
    _handle_screenshot(p)
    p.close()


# ─── Geo / Currency Fixtures ───────────────────────────────────────────────────

@pytest.fixture(scope="function")
def us_context(browser: Browser) -> Generator[BrowserContext, None, None]:
    """Context emulating a US-based user (geolocation + locale + timezone)."""
    ctx = browser.new_context(
        viewport={"width": 1280, "height": 720},
        base_url=config.geo.US_BASE_URL,
        locale=config.geo.US_LOCALE,
        timezone_id="America/New_York",
        geolocation={"latitude": config.geo.US_LATITUDE, "longitude": config.geo.US_LONGITUDE},
        permissions=["geolocation"],
    )
    ctx.set_default_timeout(config.browser.timeout)
    yield ctx
    ctx.close()


@pytest.fixture(scope="function")
def uk_context(browser: Browser) -> Generator[BrowserContext, None, None]:
    """Context emulating a UK-based user (geolocation + locale + timezone)."""
    ctx = browser.new_context(
        viewport={"width": 1280, "height": 720},
        base_url=config.geo.UK_BASE_URL,
        locale=config.geo.UK_LOCALE,
        timezone_id="Europe/London",
        geolocation={"latitude": config.geo.UK_LATITUDE, "longitude": config.geo.UK_LONGITUDE},
        permissions=["geolocation"],
    )
    ctx.set_default_timeout(config.browser.timeout)
    yield ctx
    ctx.close()


@pytest.fixture(scope="function")
def us_page(us_context: BrowserContext) -> Generator[Page, None, None]:
    p = us_context.new_page()
    p.set_default_timeout(config.browser.timeout)
    yield p
    p.close()


@pytest.fixture(scope="function")
def uk_page(uk_context: BrowserContext) -> Generator[Page, None, None]:
    p = uk_context.new_page()
    p.set_default_timeout(config.browser.timeout)
    yield p
    p.close()


# ─── Network Intercept Fixtures ────────────────────────────────────────────────

@pytest.fixture(scope="function")
def network_helper(page: Page) -> NetworkHelper:
    return NetworkHelper(page)


@pytest.fixture(scope="function")
def mock_currency_api(context: BrowserContext):
    """
    Intercepts currency/rate API calls so tests run deterministically
    without depending on live exchange rates.
    """
    def handle_route(route: Route, request: PWRequest):
        if "currency" in request.url or "exchange" in request.url:
            route.fulfill(
                status=200,
                content_type="application/json",
                body='{"USD": 1.0, "GBP": 0.79, "EUR": 0.92}'
            )
        else:
            route.continue_()

    context.route("**/*", handle_route)
    yield
    context.unroute("**/*")


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _handle_trace(ctx: BrowserContext):
    mode = config.browser.trace
    if mode == "on" or (mode == "retain-on-failure" and _current_test_failed()):
        os.makedirs("reports/traces", exist_ok=True)
        test_name = os.environ.get("PYTEST_CURRENT_TEST", "unknown").replace("/", "_").replace("::", "__")
        ctx.tracing.stop(path=f"reports/traces/{test_name}.zip")
    elif mode != "off":
        ctx.tracing.stop()


def _handle_screenshot(page: Page):
    mode = config.browser.screenshot
    if mode == "on" or (mode == "only-on-failure" and _current_test_failed()):
        os.makedirs("reports/screenshots", exist_ok=True)
        test_name = os.environ.get("PYTEST_CURRENT_TEST", "unknown").replace("/", "_").replace("::", "__")
        page.screenshot(path=f"reports/screenshots/{test_name}.png", full_page=True)


def _current_test_failed() -> bool:
    """Checks if the currently running test has failed (used in teardown)."""
    import sys
    return hasattr(sys, "_pytest_failed") and sys._pytest_failed
