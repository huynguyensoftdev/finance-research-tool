import pandas as pd
import yfinance as yf
from fastapi import APIRouter, HTTPException, Query

router = APIRouter()

MAJOR_INDICES = {
    "^GSPC": "S&P 500",
    "^DJI": "Dow Jones",
    "^IXIC": "NASDAQ",
    "^RUT": "Russell 2000",
    "^VIX": "VIX",
    "^FTSE": "FTSE 100",
    "^N225": "Nikkei 225",
    "^HSI": "Hang Seng",
}

SECTOR_ETFS = {
    "XLK": "Technology",
    "XLF": "Financials",
    "XLV": "Health Care",
    "XLE": "Energy",
    "XLY": "Consumer Discretionary",
    "XLP": "Consumer Staples",
    "XLI": "Industrials",
    "XLU": "Utilities",
    "XLB": "Materials",
    "XLRE": "Real Estate",
    "XLC": "Communication Services",
}


def _safe_get(info: dict, key: str, default=None):
    val = info.get(key, default)
    if val is None:
        return default
    return val


@router.get("/overview")
async def market_overview():
    results = []
    tickers = list(MAJOR_INDICES.keys())
    data = yf.download(tickers, period="2d", group_by="ticker", progress=False, threads=True)

    for symbol, name in MAJOR_INDICES.items():
        try:
            if len(tickers) == 1:
                ticker_data = data
            else:
                ticker_data = data[symbol] if symbol in data.columns.get_level_values(0) else None

            if ticker_data is None or ticker_data.empty:
                continue

            ticker_data = ticker_data.dropna(subset=["Close"])
            if len(ticker_data) < 1:
                continue

            current = float(ticker_data["Close"].iloc[-1])
            if len(ticker_data) >= 2:
                prev = float(ticker_data["Close"].iloc[-2])
            else:
                prev = current

            change = current - prev
            change_pct = (change / prev * 100) if prev != 0 else 0

            results.append({
                "symbol": symbol,
                "name": name,
                "price": round(current, 2),
                "change": round(change, 2),
                "change_percent": round(change_pct, 2),
            })
        except Exception:
            continue

    return {"indices": results}


@router.get("/sectors")
async def sector_performance():
    results = []
    tickers = list(SECTOR_ETFS.keys())
    data = yf.download(tickers, period="2d", group_by="ticker", progress=False, threads=True)

    for symbol, name in SECTOR_ETFS.items():
        try:
            ticker_data = data[symbol] if symbol in data.columns.get_level_values(0) else None
            if ticker_data is None or ticker_data.empty:
                continue

            ticker_data = ticker_data.dropna(subset=["Close"])
            if len(ticker_data) < 1:
                continue

            current = float(ticker_data["Close"].iloc[-1])
            if len(ticker_data) >= 2:
                prev = float(ticker_data["Close"].iloc[-2])
            else:
                prev = current

            change_pct = ((current - prev) / prev * 100) if prev != 0 else 0

            results.append({
                "symbol": symbol,
                "name": name,
                "price": round(current, 2),
                "change_percent": round(change_pct, 2),
            })
        except Exception:
            continue

    results.sort(key=lambda x: x["change_percent"], reverse=True)
    return {"sectors": results}


@router.get("/quote/{symbol}")
async def get_quote(symbol: str):
    try:
        ticker = yf.Ticker(symbol.upper())
        info = ticker.info

        if not info or info.get("regularMarketPrice") is None:
            raise HTTPException(status_code=404, detail=f"Ticker '{symbol}' not found")

        return {
            "symbol": symbol.upper(),
            "name": _safe_get(info, "longName", _safe_get(info, "shortName", symbol.upper())),
            "price": _safe_get(info, "regularMarketPrice", 0),
            "previous_close": _safe_get(info, "regularMarketPreviousClose", 0),
            "open": _safe_get(info, "regularMarketOpen", 0),
            "day_high": _safe_get(info, "regularMarketDayHigh", 0),
            "day_low": _safe_get(info, "regularMarketDayLow", 0),
            "volume": _safe_get(info, "regularMarketVolume", 0),
            "avg_volume": _safe_get(info, "averageVolume", 0),
            "market_cap": _safe_get(info, "marketCap", 0),
            "pe_ratio": _safe_get(info, "trailingPE", 0),
            "forward_pe": _safe_get(info, "forwardPE", 0),
            "eps": _safe_get(info, "trailingEps", 0),
            "dividend_yield": _safe_get(info, "dividendYield", 0),
            "52w_high": _safe_get(info, "fiftyTwoWeekHigh", 0),
            "52w_low": _safe_get(info, "fiftyTwoWeekLow", 0),
            "50d_avg": _safe_get(info, "fiftyDayAverage", 0),
            "200d_avg": _safe_get(info, "twoHundredDayAverage", 0),
            "beta": _safe_get(info, "beta", 0),
            "sector": _safe_get(info, "sector", "N/A"),
            "industry": _safe_get(info, "industry", "N/A"),
            "description": _safe_get(info, "longBusinessSummary", ""),
            "currency": _safe_get(info, "currency", "USD"),
            "exchange": _safe_get(info, "exchange", "N/A"),
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history/{symbol}")
async def get_history(
    symbol: str,
    period: str = Query(default="1mo", pattern="^(1d|5d|1mo|3mo|6mo|1y|2y|5y|10y|ytd|max)$"),
    interval: str = Query(
        default="1d", pattern="^(1m|2m|5m|15m|30m|60m|90m|1h|1d|5d|1wk|1mo|3mo)$"
    ),
):
    try:
        ticker = yf.Ticker(symbol.upper())
        hist = ticker.history(period=period, interval=interval)

        if hist.empty:
            raise HTTPException(status_code=404, detail=f"No history for '{symbol}'")

        records = []
        for date, row in hist.iterrows():
            records.append({
                "date": date.strftime("%Y-%m-%d %H:%M")
                if interval in ("1m", "2m", "5m", "15m", "30m", "60m", "90m", "1h")
                else date.strftime("%Y-%m-%d"),
                "open": round(float(row["Open"]), 2),
                "high": round(float(row["High"]), 2),
                "low": round(float(row["Low"]), 2),
                "close": round(float(row["Close"]), 2),
                "volume": int(row["Volume"]),
            })

        return {"symbol": symbol.upper(), "period": period, "interval": interval, "data": records}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/financials/{symbol}")
async def get_financials(symbol: str):
    try:
        ticker = yf.Ticker(symbol.upper())

        def df_to_records(df: pd.DataFrame) -> list[dict]:
            if df is None or df.empty:
                return []
            records = []
            for col in df.columns:
                entry = {"date": col.strftime("%Y-%m-%d") if hasattr(col, "strftime") else str(col)}
                for idx in df.index:
                    val = df.loc[idx, col]
                    if pd.isna(val):
                        entry[str(idx)] = None
                    else:
                        entry[str(idx)] = float(val)
                records.append(entry)
            return records

        return {
            "symbol": symbol.upper(),
            "income_statement": df_to_records(ticker.financials),
            "balance_sheet": df_to_records(ticker.balance_sheet),
            "cash_flow": df_to_records(ticker.cashflow),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/top-movers")
async def top_movers():
    popular = [
        "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "JPM",
        "V", "JNJ", "WMT", "PG", "UNH", "HD", "MA", "BAC", "XOM", "PFE",
        "KO", "PEP", "ABBV", "CVX", "MRK", "LLY", "AVGO", "COST", "TMO",
        "ADBE", "CRM", "NFLX",
    ]

    data = yf.download(popular, period="2d", group_by="ticker", progress=False, threads=True)

    results = []
    for symbol in popular:
        try:
            ticker_data = data[symbol] if symbol in data.columns.get_level_values(0) else None
            if ticker_data is None or ticker_data.empty:
                continue
            ticker_data = ticker_data.dropna(subset=["Close"])
            if len(ticker_data) < 2:
                continue

            current = float(ticker_data["Close"].iloc[-1])
            prev = float(ticker_data["Close"].iloc[-2])
            change = current - prev
            change_pct = (change / prev * 100) if prev != 0 else 0

            results.append({
                "symbol": symbol,
                "price": round(current, 2),
                "change": round(change, 2),
                "change_percent": round(change_pct, 2),
            })
        except Exception:
            continue

    gainers = sorted(results, key=lambda x: x["change_percent"], reverse=True)[:10]
    losers = sorted(results, key=lambda x: x["change_percent"])[:10]

    return {"gainers": gainers, "losers": losers}
