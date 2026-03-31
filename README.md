# 🏠 Amber Student — Playwright E2E Test Framework

**Python · pytest · Playwright · Page Object Model · GitHub Actions CI/CD**
---

## 🗂 Project Structure

```
amber-playwright/
├── .github/
│   └── workflows/
│       └── playwright.yml        # CI/CD: smoke → regression → Allure report
│
├── config/
│   └── config.py                 # Config-driven: all settings via env vars / .env
│
├── pages/                        # Page Object Model
│   ├── base_page.py              # BasePage: smart waits, retry wrappers, assertions
│   ├── home_page.py
│   ├── search_page.py            # Map pin strategies (4 approaches)
│   └── property_detail_page.py
│
├── tests/
│   ├── fixtures/
│   │   └── page_fixtures.py      # Reusable pytest fixtures (US/UK contexts)
│   └── e2e/
│       ├── test_map_pins.py      # The "Map Problem" — 4 pin-click strategies
│       └── test_currency_geographic.py  # The "Currency Problem" — geo → price
│
├── utils/
│   ├── retry_helper.py           # @with_retry decorator + RetryContext + retry_assertion
│   └── network_helper.py         # Stub APIs, block analytics, capture requests
│
├── conftest.py                   # Root fixtures: browser, context, geo-contexts
├── pytest.ini                    # Markers, HTML report, reruns config
├── requirements.txt
└── .env.example
```

---

## ⚡ Quick Start

```bash
# 1. Clone & install
git clone https://github.com/your-org/amber-playwright.git
cd amber-playwright
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium --with-deps

# 2. Configure
cp .env.example .env
# Edit BASE_URL, ENV, etc.

# 3. Run smoke tests
pytest tests/e2e/ -m smoke -v


# 4. Run full regression (parallel, 4 workers)
pytest tests/e2e/ -m regression -n 4

# 5. Run specific problem tests
pytest tests/e2e/test_map_pins.py -v
pytest tests/e2e/test_currency_geographic.py -v

# 6. Run on a different browser
BROWSER=firefox pytest tests/e2e/ -m smoke
```

---

## 🗺 The "Map Problem" — Four Strategies

Located in `tests/e2e/test_map_pins.py` and `pages/search_page.py`.

### Strategy 1: `data-property-id` Attribute *(most reliable)*
```python
# SVG pins rendered with data-property-id — target directly
search.click_map_pin_by_property_id("prop-12345")
```
Best for: Mapbox/Leaflet SVG-based maps where pins have DOM attributes.

### Strategy 2: N-th DOM Pin
```python
search.click_map_pin_by_index(0)   # First visible pin
```
Best for: Smoke/exploratory tests when IDs are unknown.

### Strategy 3: Canvas Coordinates *(raster maps)*
```python
# Relative coords (fraction of map bounding box)
search.click_map_pin_by_coordinates(x=0.5, y=0.4, relative=True)
```
Best for: Rasterized canvas maps (Google Maps embed, tiled Mapbox). Identify coordinates by inspecting the map's bounding box and the pixel position of known pins.

### Strategy 4: `aria-label` *(accessibility-first)*
```python
search.click_map_pin_by_aria_label("Harbour View Student Housing")
```
Best for: Leaflet maps or any map library that exposes accessible labels.

---

## 💱 The "Currency / Geographic Problem"

Located in `tests/e2e/test_currency_geographic.py`.

**How it works:**
1. Two separate `BrowserContext`s are created — one US, one UK
2. Each context has `locale`, `timezone_id`, and `geolocation` set at the Playwright API level
3. The exchange-rate API is mocked (`NetworkHelper.mock_currency_rates`) so tests are deterministic regardless of live rates
4. Tests assert the `$` / `£` symbol appears in **every** price element on the page

```python
# US context fixture (from conftest.py)
ctx = browser.new_context(
    locale="en-US",
    timezone_id="America/New_York",
    geolocation={"latitude": 40.7128, "longitude": -74.0060},
    permissions=["geolocation"],
)

# UK context fixture
ctx = browser.new_context(
    locale="en-GB",
    timezone_id="Europe/London",
    geolocation={"latitude": 51.5074, "longitude": -0.1278},
    permissions=["geolocation"],
)
```

---

## 🔄 Retry & Flaky Test Handling

Three-layer approach in `utils/retry_helper.py`:

| Layer | Mechanism | Use Case |
|---|---|---|
| **Outer** | `pytest-rerunfailures` (`--reruns=2`) | Entire test retry on infra flakiness |
| **Inner decorator** | `@with_retry(max_attempts=3)` | Specific flaky action (click, assertion) |
| **Polling** | `retry_assertion(lambda: ..., max_attempts=5)` | Eventually-consistent UI states |

```python
# Decorator
@with_retry(max_attempts=3, delay=1.5)
def click_stubborn_pin():
    page.locator("[data-property-id='123']").click()

# Polling assertion — retries until currency symbol appears
retry_assertion(
    lambda: search.assert_all_prices_in_currency("$"),
    max_attempts=5, delay=1.5
)
```

---

## 🌐 Network Interception

`utils/network_helper.py` wraps Playwright's routing API:

```python
# Mock an API response
network.stub_json("**/currency**", {"rates": {"USD": 1.0, "GBP": 0.79}})

# Block analytics (speeds up tests ~30%)
network.block_analytics()

# Simulate slow network
network.simulate_slow_network("**/properties**", delay_ms=3000)

# Capture outgoing request bodies
network.capture_requests("**/api/search**")
# ... run test ...
calls = network.get_captured()
```

---

## 🧪 CI/CD Pipeline

```
push / PR
    │
    ▼
[lint]  ─── black, isort, flake8
    │
    ▼
[smoke]  ─── chromium only, fast (~3 min)
    │
    ▼
[regression]  ─── chromium + firefox + webkit, parallel (-n 4)
    │
    ▼
[Allure report]  ─── published to GitHub Pages (main branch only)
    │
    ▼
[Slack notify]  ─── on failure, main branch only
```

**Key CI features:**
- Matrix strategy for cross-browser (`chromium`, `firefox`, `webkit`)
- `fail-fast: false` — all browsers complete even if one fails
- Artifacts: HTML report, JSON report, videos, traces, screenshots
- `workflow_dispatch` — manually trigger with custom environment/browser/suite
- Nightly cron regression at 02:00 UTC

---

## 📊 Reports

After a test run:
```
reports/
├── report.html           # pytest-html standalone report
├── report.json           # Machine-readable JSON (for dashboards)
├── screenshots/          # Only-on-failure screenshots
├── videos/               # Retain-on-failure videos
└── traces/               # Playwright traces (open with: playwright show-trace)
```

Open a trace:
```bash
playwright show-trace reports/traces/test_name.zip
```

---

## 🏷 Test Markers

```bash
pytest -m smoke         # ~5 tests, fast CI gate
pytest -m regression    # Full suite
pytest -m map           # Map pin tests only
pytest -m currency      # Geo/currency tests only
pytest -m "not flaky"   # Exclude known flaky tests
```

---

## 🔧 Environment Variables

See `.env.example` for the full list. Key ones:

| Variable | Default | Description |
|---|---|---|
| `BROWSER` | `chromium` | `chromium \| firefox \| webkit` |
| `HEADLESS` | `true` | Set `false` for local debugging |
| `BASE_URL` | `https://amberstudent.com` | Target environment URL |
| `MAX_RETRIES` | `2` | Test-level retry count |
| `WORKERS` | `4` | Parallel workers (`-n` flag) |
| `VIDEO` | `retain-on-failure` | `off \| on \| retain-on-failure` |
| `TRACE` | `retain-on-failure` | `off \| on \| retain-on-failure` |
