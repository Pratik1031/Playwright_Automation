"""
utils/network_helper.py
Playwright network interception utilities — stub APIs, wait for responses, capture requests.
"""
import json
import logging
from typing import Callable, Optional
from playwright.sync_api import Page, Route, Request, Response

logger = logging.getLogger(__name__)


class NetworkHelper:

    def __init__(self, page: Page):
        self.page = page
        self._captured: list[dict] = []

    # ── Intercept / Mock ──────────────────────────────────────────────────────

    def stub_json(self, url_pattern: str, body: dict, status: int = 200) -> None:
        """Replace matching network requests with a static JSON payload."""
        def handler(route: Route, _: Request):
            logger.debug(f"[STUB] {route.request.url} → {status}")
            route.fulfill(
                status=status,
                content_type="application/json",
                body=json.dumps(body),
            )
        self.page.route(url_pattern, handler)
        logger.info(f"Stub registered for pattern: {url_pattern}")

    def block_requests(self, *url_patterns: str) -> None:
        """Block (abort) requests matching patterns — speed up tests by blocking analytics/ads."""
        for pattern in url_patterns:
            self.page.route(pattern, lambda route, _: route.abort())
            logger.debug(f"Blocking requests matching: {pattern}")

    def add_request_header(self, url_pattern: str, headers: dict) -> None:
        """Inject extra headers into outgoing requests (e.g., auth tokens)."""
        def handler(route: Route, request: Request):
            route.continue_(headers={**request.headers, **headers})
        self.page.route(url_pattern, handler)

    def simulate_slow_network(self, url_pattern: str, delay_ms: int = 3000) -> None:
        """Inject artificial latency — tests that UI handles slow API gracefully."""
        import time

        def handler(route: Route, _: Request):
            time.sleep(delay_ms / 1000)
            route.continue_()
        self.page.route(url_pattern, handler)

    def simulate_network_error(self, url_pattern: str) -> None:
        """Simulate a network failure for a given URL pattern."""
        self.page.route(url_pattern, lambda route, _: route.abort("failed"))

    # ── Capture / Wait ─────────────────────────────────────────────────────────

    def wait_for_response(self, url_fragment: str, timeout: int = 15000) -> Response:
        """Wait for the next response whose URL contains `url_fragment`."""
        logger.info(f"Waiting for response: *{url_fragment}*")
        with self.page.expect_response(
            lambda r: url_fragment in r.url, timeout=timeout
        ) as resp_info:
            pass
        return resp_info.value

    def capture_requests(self, url_pattern: str) -> None:
        """Start capturing request bodies for `url_pattern`."""
        def handler(route: Route, request: Request):
            self._captured.append({
                "url": request.url,
                "method": request.method,
                "body": request.post_data,
                "headers": dict(request.headers),
            })
            route.continue_()
        self.page.route(url_pattern, handler)

    def get_captured(self) -> list[dict]:
        return list(self._captured)

    def clear_captured(self) -> None:
        self._captured.clear()

    # ── Currency API Helpers ──────────────────────────────────────────────────

    def mock_currency_rates(self, usd_to_gbp: float = 0.79) -> None:
        """Mock exchange-rate endpoint so currency tests are deterministic."""
        self.stub_json(
            "**/currency**",
            {"rates": {"USD": 1.0, "GBP": usd_to_gbp, "EUR": 0.92}, "base": "USD"},
        )
        self.stub_json(
            "**/exchange**",
            {"USD": 1.0, "GBP": usd_to_gbp},
        )
        logger.info(f"Currency mock: 1 USD = {usd_to_gbp} GBP")

    def block_analytics(self) -> None:
        """Block common analytics/tracking to speed up test runs."""
        patterns = [
            "*google-analytics*", "*gtag*", "*hotjar*",
            "*segment.io*", "*amplitude*", "*mixpanel*",
            "*facebook.net*", "*doubleclick*",
        ]
        self.block_requests(*patterns)
