import yfinance as yf
from fastapi import APIRouter, Query

router = APIRouter()


@router.get("/ticker")
async def search_ticker(q: str = Query(..., min_length=1, description="Search query")):
    try:
        results = []
        query = q.upper().strip()

        ticker = yf.Ticker(query)
        info = ticker.info

        if info and info.get("regularMarketPrice") is not None:
            results.append({
                "symbol": query,
                "name": info.get("longName", info.get("shortName", query)),
                "exchange": info.get("exchange", "N/A"),
                "type": info.get("quoteType", "N/A"),
            })

        return {"query": q, "results": results}
    except Exception:
        return {"query": q, "results": []}
