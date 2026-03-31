"""
config/test_data.py
Centralised test data — universities, cities, expected currencies.
Pure Python, no JS/TS anywhere.
"""
from dataclasses import dataclass, field
from typing import List


@dataclass
class UniversityData:
    name: str
    city: str
    country: str
    currency_symbol: str
    currency_code: str
    locale: str
    timezone: str
    latitude: float
    longitude: float


@dataclass
class PropertyData:
    name: str
    city: str
    expected_amenities: List[str] = field(default_factory=list)


# ── Universities ───────────────────────────────────────────────────────────────

US_UNIVERSITIES = [
    UniversityData(
        name="New York University",
        city="New York",
        country="US",
        currency_symbol="$",
        currency_code="USD",
        locale="en-US",
        timezone="America/New_York",
        latitude=40.7295,
        longitude=-73.9965,
    ),
    UniversityData(
        name="University of California Los Angeles",
        city="Los Angeles",
        country="US",
        currency_symbol="$",
        currency_code="USD",
        locale="en-US",
        timezone="America/Los_Angeles",
        latitude=34.0689,
        longitude=-118.4452,
    ),
]

UK_UNIVERSITIES = [
    UniversityData(
        name="University of London",
        city="London",
        country="UK",
        currency_symbol="£",
        currency_code="GBP",
        locale="en-GB",
        timezone="Europe/London",
        latitude=51.5246,
        longitude=-0.1340,
    ),
    UniversityData(
        name="University of Manchester",
        city="Manchester",
        country="UK",
        currency_symbol="£",
        currency_code="GBP",
        locale="en-GB",
        timezone="Europe/London",
        latitude=53.4668,
        longitude=-2.2339,
    ),
]

ALL_UNIVERSITIES = US_UNIVERSITIES + UK_UNIVERSITIES


# ── Search Cities ──────────────────────────────────────────────────────────────

SEARCH_CITIES = {
    "US": ["New York", "Los Angeles", "Boston", "Chicago"],
    "UK": ["London", "Manchester", "Edinburgh", "Birmingham"],
}


# ── Map Test Data ──────────────────────────────────────────────────────────────

# These would be populated from a real API call or seed data in a real project.
# Used in parametrized map pin tests.
SAMPLE_PROPERTY_IDS = [
    "prop-001",
    "prop-002",
    "prop-003",
]

EXPECTED_AMENITIES = ["WiFi", "Laundry", "Gym", "Common Room"]


# ── Currency Exchange (mocked values) ─────────────────────────────────────────

MOCK_EXCHANGE_RATES = {
    "USD": 1.0,
    "GBP": 0.79,
    "EUR": 0.92,
    "AUD": 1.53,
    "CAD": 1.36,
}
