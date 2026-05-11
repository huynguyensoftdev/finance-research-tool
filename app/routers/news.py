import feedparser
import yfinance as yf
from fastapi import APIRouter

router = APIRouter()

RSS_FEEDS = {
    "market": [
        "https://feeds.finance.yahoo.com/rss/2.0/headline?s=^GSPC&region=US&lang=en-US",
        "https://www.investing.com/rss/news.rss",
    ],
}


@router.get("/general")
async def general_news():
    articles = []
    for url in RSS_FEEDS["market"]:
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:10]:
                articles.append({
                    "title": entry.get("title", ""),
                    "link": entry.get("link", ""),
                    "published": entry.get("published", ""),
                    "source": feed.feed.get("title", "Unknown"),
                    "summary": entry.get("summary", "")[:200],
                })
        except Exception:
            continue

    return {"articles": articles[:20]}


@router.get("/ticker/{symbol}")
async def ticker_news(symbol: str):
    try:
        ticker = yf.Ticker(symbol.upper())
        news_items = ticker.news

        articles = []
        for item in (news_items or [])[:15]:
            articles.append({
                "title": item.get("title", ""),
                "link": item.get("link", ""),
                "publisher": item.get("publisher", ""),
                "published": item.get("providerPublishTime", ""),
                "type": item.get("type", ""),
            })

        return {"symbol": symbol.upper(), "articles": articles}
    except Exception:
        return {"symbol": symbol.upper(), "articles": []}
