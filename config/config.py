"""
config/config.py
Config-driven framework — all environment/browser/feature settings in one place.
"""
import os
from dataclasses import dataclass, field
from typing import Optional
from dotenv import load_dotenv

load_dotenv()


@dataclass
class BrowserConfig:
    browser_type: str = os.getenv("BROWSER", "chromium")          # chromium | firefox | webkit
    headless: bool = os.getenv("HEADLESS", "true").lower() == "true"
    slow_mo: int = int(os.getenv("SLOW_MO", "0"))
    viewport_width: int = int(os.getenv("VIEWPORT_W", "1280"))
    viewport_height: int = int(os.getenv("VIEWPORT_H", "720"))
    timeout: int = int(os.getenv("DEFAULT_TIMEOUT", "30000"))      # ms
    navigation_timeout: int = int(os.getenv("NAV_TIMEOUT", "60000"))
    video: str = os.getenv("VIDEO", "retain-on-failure")           # off | on | retain-on-failure
    screenshot: str = os.getenv("SCREENSHOT", "only-on-failure")   # off | on | only-on-failure
    trace: str = os.getenv("TRACE", "retain-on-failure")           # off | on | retain-on-failure


@dataclass
class RetryConfig:
    max_retries: int = int(os.getenv("MAX_RETRIES", "2"))
    retry_delay: float = float(os.getenv("RETRY_DELAY", "2.0"))
    flaky_retries: int = int(os.getenv("FLAKY_RETRIES", "3"))      # extra retries for @flaky tests
    network_retries: int = int(os.getenv("NETWORK_RETRIES", "3"))


@dataclass
class GeoConfig:
    """Geographic / currency configs for multi-region testing."""
    US_BASE_URL: str = os.getenv("US_BASE_URL", "https://amberstudent.com")
    UK_BASE_URL: str = os.getenv("UK_BASE_URL", "https://amberstudent.com")

    US_CURRENCY_SYMBOL: str = "$"
    UK_CURRENCY_SYMBOL: str = "£"
    US_CURRENCY_CODE: str = "USD"
    UK_CURRENCY_CODE: str = "GBP"

    US_LOCALE: str = "en-US"
    UK_LOCALE: str = "en-GB"

    # Geo-coordinates for Playwright geolocation emulation
    US_LATITUDE: float = 40.7128
    US_LONGITUDE: float = -74.0060

    UK_LATITUDE: float = 51.5074
    UK_LONGITUDE: float = -0.1278

    US_UNIVERSITY: str = "New York University"
    UK_UNIVERSITY: str = "University of London"

    US_SEARCH_CITY: str = "New York"
    UK_SEARCH_CITY: str = "London"


@dataclass
class AppConfig:
    base_url: str = os.getenv("BASE_URL", "https://amberstudent.com")
    api_base_url: str = os.getenv("API_BASE_URL", "https://api.amberstudent.com")
    environment: str = os.getenv("ENV", "staging")                 # staging | production
    parallel_workers: int = int(os.getenv("WORKERS", "4"))
    browser: BrowserConfig = field(default_factory=BrowserConfig)
    retry: RetryConfig = field(default_factory=RetryConfig)
    geo: GeoConfig = field(default_factory=GeoConfig)


# Singleton — imported everywhere
config = AppConfig()
