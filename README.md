# Finance Research Tool

A general market analysis and financial research tool built with FastAPI and vanilla JavaScript.

## Features

- **Market Overview**: Real-time data for major indices (S&P 500, Dow Jones, NASDAQ, etc.)
- **Sector Performance**: Track performance across all 11 GICS sectors
- **Top Movers**: Daily top gainers and losers from popular stocks
- **Ticker Research**: Detailed stock quotes with key financial metrics
- **Interactive Charts**: Price history charts with multiple timeframes (1D to MAX)
- **Financial Statements**: Income statement, balance sheet, and cash flow data
- **Market News**: General market news and ticker-specific news feeds
- **Search**: Ticker search with auto-complete

## Tech Stack

- **Backend**: Python 3.10+, FastAPI, yfinance
- **Frontend**: Vanilla HTML/CSS/JS, Chart.js
- **Data**: Yahoo Finance (via yfinance library)

## Quick Start

### Prerequisites

- Python 3.10+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip

### Install & Run

```bash
# Clone the repository
git clone <repo-url>
cd finance-research-tool

# Install dependencies
uv sync

# Run the server
uv run python -m app.main
```

The app will be available at `http://localhost:8000`.

### Alternative (pip)

```bash
pip install -e .
python -m app.main
```

## API Endpoints

| Endpoint | Description |
|---|---|
| `GET /` | Dashboard UI |
| `GET /api/market/overview` | Major market indices |
| `GET /api/market/sectors` | Sector ETF performance |
| `GET /api/market/top-movers` | Top gainers and losers |
| `GET /api/market/quote/{symbol}` | Detailed stock quote |
| `GET /api/market/history/{symbol}` | Historical price data |
| `GET /api/market/financials/{symbol}` | Financial statements |
| `GET /api/search/ticker?q=...` | Search for tickers |
| `GET /api/news/general` | General market news |
| `GET /api/news/ticker/{symbol}` | Ticker-specific news |

## Development

```bash
# Lint
uv run ruff check app/

# Format
uv run ruff format app/
```

## License

MIT
