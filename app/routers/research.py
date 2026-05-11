"""
Research module inspired by 666ghj/BettaFish and 666ghj/MiroFish.

- Sentiment Analysis: Inspired by BettaFish's InsightEngine and 5-level sentiment classification
- Report Generation: Inspired by BettaFish's ReportEngine multi-stage pipeline
- Technical Signals: Inspired by MiroFish's swarm intelligence prediction engine
"""

import re
from datetime import datetime

import pandas as pd
import yfinance as yf
from fastapi import APIRouter, HTTPException

router = APIRouter()

# --- Sentiment Analysis (inspired by BettaFish InsightEngine) ---

POSITIVE_WORDS = {
    "surge", "soar", "jump", "rally", "gain", "rise", "climb", "bull", "bullish",
    "upgrade", "beat", "exceed", "strong", "growth", "profit", "record", "high",
    "outperform", "optimistic", "boost", "positive", "upbeat", "breakout",
    "recovery", "momentum", "buy", "accumulate", "overweight", "upside",
    "innovation", "breakthrough", "dividend", "expansion", "partnership",
    "acquisition", "revenue", "earnings", "success", "opportunity", "advantage",
}

NEGATIVE_WORDS = {
    "crash", "plunge", "drop", "fall", "decline", "loss", "bear", "bearish",
    "downgrade", "miss", "weak", "risk", "concern", "warning", "sell", "fear",
    "recession", "inflation", "debt", "default", "bankrupt", "layoff", "cut",
    "underperform", "pessimistic", "negative", "downturn", "volatility",
    "overvalued", "underweight", "downside", "lawsuit", "investigation",
    "fraud", "scandal", "penalty", "fine", "tariff", "sanction", "shortage",
}

STRONG_POSITIVE = {"surge", "soar", "record", "breakout", "breakthrough", "beat"}
STRONG_NEGATIVE = {"crash", "plunge", "bankrupt", "fraud", "scandal", "default"}


def analyze_sentiment(text: str) -> dict:
    """5-level sentiment classification inspired by BettaFish's sentiment analysis."""
    if not text:
        return {"score": 0, "level": "neutral", "label": "Neutral"}

    words = set(re.findall(r"[a-z]+", text.lower()))

    pos_count = len(words & POSITIVE_WORDS)
    neg_count = len(words & NEGATIVE_WORDS)
    strong_pos = len(words & STRONG_POSITIVE)
    strong_neg = len(words & STRONG_NEGATIVE)

    raw_score = (pos_count + strong_pos * 2) - (neg_count + strong_neg * 2)
    total = max(pos_count + neg_count, 1)
    normalized = raw_score / total

    if normalized > 0.6 or strong_pos >= 2:
        return {"score": normalized, "level": "very_positive", "label": "Very Positive"}
    elif normalized > 0.2:
        return {"score": normalized, "level": "positive", "label": "Positive"}
    elif normalized < -0.6 or strong_neg >= 2:
        return {"score": normalized, "level": "very_negative", "label": "Very Negative"}
    elif normalized < -0.2:
        return {"score": normalized, "level": "negative", "label": "Negative"}
    else:
        return {"score": normalized, "level": "neutral", "label": "Neutral"}


@router.get("/sentiment/{symbol}")
async def ticker_sentiment(symbol: str):
    """
    Analyze sentiment for a ticker from recent news.
    Inspired by BettaFish's multi-agent sentiment analysis across 30+ sources.
    """
    try:
        ticker = yf.Ticker(symbol.upper())
        news_items = ticker.news or []

        articles = []
        overall_scores = []

        for item in news_items[:20]:
            title = item.get("title", "")
            sentiment = analyze_sentiment(title)
            overall_scores.append(sentiment["score"])
            articles.append({
                "title": title,
                "publisher": item.get("publisher", ""),
                "link": item.get("link", ""),
                "sentiment": sentiment,
            })

        if overall_scores:
            avg_score = sum(overall_scores) / len(overall_scores)
            if avg_score > 0.4:
                overall = {"score": avg_score, "level": "very_positive", "label": "Very Positive"}
            elif avg_score > 0.1:
                overall = {"score": avg_score, "level": "positive", "label": "Positive"}
            elif avg_score < -0.4:
                overall = {"score": avg_score, "level": "very_negative", "label": "Very Negative"}
            elif avg_score < -0.1:
                overall = {"score": avg_score, "level": "negative", "label": "Negative"}
            else:
                overall = {"score": avg_score, "level": "neutral", "label": "Neutral"}
        else:
            overall = {"score": 0, "level": "neutral", "label": "Neutral"}

        sentiment_dist = {
            "very_positive": sum(1 for a in articles if a["sentiment"]["level"] == "very_positive"),
            "positive": sum(1 for a in articles if a["sentiment"]["level"] == "positive"),
            "neutral": sum(1 for a in articles if a["sentiment"]["level"] == "neutral"),
            "negative": sum(1 for a in articles if a["sentiment"]["level"] == "negative"),
            "very_negative": sum(
                1 for a in articles if a["sentiment"]["level"] == "very_negative"
            ),
        }

        return {
            "symbol": symbol.upper(),
            "overall_sentiment": overall,
            "distribution": sentiment_dist,
            "article_count": len(articles),
            "articles": articles,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- Technical Analysis Signals (inspired by MiroFish prediction engine) ---


def compute_rsi(prices: pd.Series, period: int = 14) -> pd.Series:
    delta = prices.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.rolling(window=period, min_periods=period).mean()
    avg_loss = loss.rolling(window=period, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0, float("inf"))
    return 100 - (100 / (1 + rs))


def compute_macd(
    prices: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9
) -> tuple[pd.Series, pd.Series, pd.Series]:
    ema_fast = prices.ewm(span=fast, adjust=False).mean()
    ema_slow = prices.ewm(span=slow, adjust=False).mean()
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    histogram = macd_line - signal_line
    return macd_line, signal_line, histogram


def compute_bollinger(
    prices: pd.Series, period: int = 20, std_dev: float = 2.0
) -> tuple[pd.Series, pd.Series, pd.Series]:
    sma = prices.rolling(window=period).mean()
    std = prices.rolling(window=period).std()
    upper = sma + std_dev * std
    lower = sma - std_dev * std
    return upper, sma, lower


@router.get("/signals/{symbol}")
async def technical_signals(symbol: str):
    """
    Technical analysis signals inspired by MiroFish's swarm intelligence.
    Computes RSI, MACD, Bollinger Bands, moving averages, and generates signals.
    """
    try:
        ticker = yf.Ticker(symbol.upper())
        hist = ticker.history(period="6mo", interval="1d")

        if hist.empty or len(hist) < 30:
            raise HTTPException(status_code=404, detail="Insufficient data")

        close = hist["Close"]
        current_price = float(close.iloc[-1])

        # Moving Averages
        sma_20 = float(close.rolling(20).mean().iloc[-1])
        sma_50 = float(close.rolling(50).mean().iloc[-1]) if len(close) >= 50 else None
        ema_12 = float(close.ewm(span=12, adjust=False).mean().iloc[-1])
        ema_26 = float(close.ewm(span=26, adjust=False).mean().iloc[-1])

        # RSI
        rsi = compute_rsi(close)
        current_rsi = float(rsi.iloc[-1]) if not pd.isna(rsi.iloc[-1]) else None

        # MACD
        macd_line, signal_line, histogram = compute_macd(close)
        current_macd = float(macd_line.iloc[-1]) if not pd.isna(macd_line.iloc[-1]) else None
        current_signal = (
            float(signal_line.iloc[-1]) if not pd.isna(signal_line.iloc[-1]) else None
        )
        current_hist = float(histogram.iloc[-1]) if not pd.isna(histogram.iloc[-1]) else None

        # Bollinger Bands
        bb_upper, bb_middle, bb_lower = compute_bollinger(close)
        current_bb_upper = (
            float(bb_upper.iloc[-1]) if not pd.isna(bb_upper.iloc[-1]) else None
        )
        current_bb_lower = (
            float(bb_lower.iloc[-1]) if not pd.isna(bb_lower.iloc[-1]) else None
        )

        # Volume analysis
        avg_volume = float(hist["Volume"].rolling(20).mean().iloc[-1])
        current_volume = float(hist["Volume"].iloc[-1])
        volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1.0

        # Generate signals
        signals = []

        # RSI signals
        if current_rsi is not None:
            if current_rsi > 70:
                signals.append({
                    "indicator": "RSI",
                    "signal": "SELL",
                    "strength": "strong" if current_rsi > 80 else "moderate",
                    "detail": f"RSI at {current_rsi:.1f} (overbought >70)",
                })
            elif current_rsi < 30:
                signals.append({
                    "indicator": "RSI",
                    "signal": "BUY",
                    "strength": "strong" if current_rsi < 20 else "moderate",
                    "detail": f"RSI at {current_rsi:.1f} (oversold <30)",
                })
            else:
                signals.append({
                    "indicator": "RSI",
                    "signal": "HOLD",
                    "strength": "neutral",
                    "detail": f"RSI at {current_rsi:.1f} (neutral zone)",
                })

        # MACD signals
        if current_macd is not None and current_signal is not None:
            if current_macd > current_signal and current_hist > 0:
                signals.append({
                    "indicator": "MACD",
                    "signal": "BUY",
                    "strength": "moderate",
                    "detail": "MACD line above signal line (bullish crossover)",
                })
            elif current_macd < current_signal and current_hist < 0:
                signals.append({
                    "indicator": "MACD",
                    "signal": "SELL",
                    "strength": "moderate",
                    "detail": "MACD line below signal line (bearish crossover)",
                })

        # Moving Average signals
        if sma_50 is not None:
            if current_price > sma_50 and sma_20 > sma_50:
                signals.append({
                    "indicator": "Moving Averages",
                    "signal": "BUY",
                    "strength": "moderate",
                    "detail": f"Price ${current_price:.2f} above SMA50 ${sma_50:.2f}",
                })
            elif current_price < sma_50 and sma_20 < sma_50:
                signals.append({
                    "indicator": "Moving Averages",
                    "signal": "SELL",
                    "strength": "moderate",
                    "detail": f"Price ${current_price:.2f} below SMA50 ${sma_50:.2f}",
                })

        # Bollinger Band signals
        if current_bb_upper is not None and current_bb_lower is not None:
            if current_price > current_bb_upper:
                signals.append({
                    "indicator": "Bollinger Bands",
                    "signal": "SELL",
                    "strength": "moderate",
                    "detail": "Price above upper Bollinger Band (potential reversal)",
                })
            elif current_price < current_bb_lower:
                signals.append({
                    "indicator": "Bollinger Bands",
                    "signal": "BUY",
                    "strength": "moderate",
                    "detail": "Price below lower Bollinger Band (potential bounce)",
                })

        # Volume signal
        if volume_ratio > 2.0:
            signals.append({
                "indicator": "Volume",
                "signal": "ALERT",
                "strength": "strong",
                "detail": f"Volume {volume_ratio:.1f}x above 20-day average",
            })

        # Overall recommendation
        buy_signals = sum(1 for s in signals if s["signal"] == "BUY")
        sell_signals = sum(1 for s in signals if s["signal"] == "SELL")
        if buy_signals > sell_signals:
            overall = "BULLISH"
        elif sell_signals > buy_signals:
            overall = "BEARISH"
        else:
            overall = "NEUTRAL"

        # Historical indicator data for charts
        rsi_data = []
        macd_data = []
        for i in range(-min(60, len(close)), 0):
            date_str = hist.index[i].strftime("%Y-%m-%d")
            if not pd.isna(rsi.iloc[i]):
                rsi_data.append({"date": date_str, "value": round(float(rsi.iloc[i]), 2)})
            if not pd.isna(macd_line.iloc[i]):
                macd_data.append({
                    "date": date_str,
                    "macd": round(float(macd_line.iloc[i]), 4),
                    "signal": round(float(signal_line.iloc[i]), 4),
                    "histogram": round(float(histogram.iloc[i]), 4),
                })

        return {
            "symbol": symbol.upper(),
            "price": round(current_price, 2),
            "overall": overall,
            "indicators": {
                "rsi": round(current_rsi, 2) if current_rsi else None,
                "macd": round(current_macd, 4) if current_macd else None,
                "macd_signal": round(current_signal, 4) if current_signal else None,
                "macd_histogram": round(current_hist, 4) if current_hist else None,
                "sma_20": round(sma_20, 2),
                "sma_50": round(sma_50, 2) if sma_50 else None,
                "ema_12": round(ema_12, 2),
                "ema_26": round(ema_26, 2),
                "bb_upper": round(current_bb_upper, 2) if current_bb_upper else None,
                "bb_lower": round(current_bb_lower, 2) if current_bb_lower else None,
                "volume_ratio": round(volume_ratio, 2),
            },
            "signals": signals,
            "rsi_history": rsi_data,
            "macd_history": macd_data,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- Research Report Generation (inspired by BettaFish ReportEngine) ---


@router.get("/report/{symbol}")
async def generate_report(symbol: str):
    """
    Generate a structured research report for a ticker.
    Inspired by BettaFish's ReportEngine multi-stage pipeline:
    template selection -> layout -> chapter generation -> rendering.
    """
    try:
        ticker = yf.Ticker(symbol.upper())
        info = ticker.info or {}

        if not info.get("regularMarketPrice"):
            raise HTTPException(status_code=404, detail=f"Ticker '{symbol}' not found")

        # Gather data from multiple sources (inspired by BettaFish's multi-agent approach)
        hist_1y = ticker.history(period="1y", interval="1d")
        hist_3mo = ticker.history(period="3mo", interval="1d")

        current_price = info.get("regularMarketPrice", 0)
        prev_close = info.get("regularMarketPreviousClose", 0)

        # Performance calculations
        perf = {}
        if not hist_1y.empty:
            close_1y = hist_1y["Close"]
            if len(close_1y) >= 5:
                perf["1w"] = round(
                    ((current_price - float(close_1y.iloc[-5])) / float(close_1y.iloc[-5])) * 100,
                    2,
                )
            if len(close_1y) >= 21:
                perf["1m"] = round(
                    ((current_price - float(close_1y.iloc[-21])) / float(close_1y.iloc[-21]))
                    * 100,
                    2,
                )
            if len(close_1y) >= 63:
                perf["3m"] = round(
                    ((current_price - float(close_1y.iloc[-63])) / float(close_1y.iloc[-63]))
                    * 100,
                    2,
                )
            if len(close_1y) >= 126:
                perf["6m"] = round(
                    ((current_price - float(close_1y.iloc[-126])) / float(close_1y.iloc[-126]))
                    * 100,
                    2,
                )
            if len(close_1y) >= 252:
                perf["1y"] = round(
                    ((current_price - float(close_1y.iloc[0])) / float(close_1y.iloc[0])) * 100,
                    2,
                )

        # Volatility
        if not hist_3mo.empty and len(hist_3mo) > 5:
            returns = hist_3mo["Close"].pct_change().dropna()
            volatility = float(returns.std() * (252**0.5) * 100)
            avg_daily_return = float(returns.mean() * 100)
        else:
            volatility = None
            avg_daily_return = None

        # Technical indicators for report
        rsi_val = None
        if not hist_3mo.empty and len(hist_3mo) >= 14:
            rsi_series = compute_rsi(hist_3mo["Close"])
            rsi_val = float(rsi_series.iloc[-1]) if not pd.isna(rsi_series.iloc[-1]) else None

        # Valuation metrics
        valuation = {
            "pe_ratio": info.get("trailingPE"),
            "forward_pe": info.get("forwardPE"),
            "peg_ratio": info.get("pegRatio"),
            "price_to_book": info.get("priceToBook"),
            "price_to_sales": info.get("priceToSalesTrailing12Months"),
            "ev_to_ebitda": info.get("enterpriseToEbitda"),
            "ev_to_revenue": info.get("enterpriseToRevenue"),
        }

        # Growth metrics
        growth = {
            "revenue_growth": info.get("revenueGrowth"),
            "earnings_growth": info.get("earningsGrowth"),
            "earnings_quarterly_growth": info.get("earningsQuarterlyGrowth"),
        }

        # Profitability
        profitability = {
            "profit_margin": info.get("profitMargins"),
            "operating_margin": info.get("operatingMargins"),
            "gross_margin": info.get("grossMargins"),
            "return_on_equity": info.get("returnOnEquity"),
            "return_on_assets": info.get("returnOnAssets"),
        }

        # Analyst data
        analyst = {
            "target_mean": info.get("targetMeanPrice"),
            "target_high": info.get("targetHighPrice"),
            "target_low": info.get("targetLowPrice"),
            "recommendation": info.get("recommendationKey"),
            "num_analysts": info.get("numberOfAnalystOpinions"),
        }

        # Risk assessment
        risk_factors = []
        beta = info.get("beta")
        if beta is not None:
            if beta > 1.5:
                risk_factors.append("High beta indicates above-average market sensitivity")
            elif beta < 0.5:
                risk_factors.append("Low beta suggests defensive characteristics")

        if volatility and volatility > 40:
            risk_factors.append(f"High annualized volatility ({volatility:.1f}%)")

        pe = info.get("trailingPE")
        if pe and pe > 50:
            risk_factors.append(f"Elevated P/E ratio ({pe:.1f}x)")

        debt_equity = info.get("debtToEquity")
        if debt_equity and debt_equity > 200:
            risk_factors.append(f"High debt-to-equity ratio ({debt_equity:.0f}%)")

        return {
            "symbol": symbol.upper(),
            "name": info.get("longName", info.get("shortName", symbol.upper())),
            "sector": info.get("sector", "N/A"),
            "industry": info.get("industry", "N/A"),
            "generated_at": datetime.utcnow().isoformat(),
            "price": {
                "current": current_price,
                "previous_close": prev_close,
                "change": round(current_price - prev_close, 2) if prev_close else 0,
                "change_pct": round(
                    ((current_price - prev_close) / prev_close * 100) if prev_close else 0, 2
                ),
            },
            "performance": perf,
            "volatility": round(volatility, 2) if volatility else None,
            "avg_daily_return": round(avg_daily_return, 4) if avg_daily_return else None,
            "rsi": round(rsi_val, 2) if rsi_val else None,
            "valuation": valuation,
            "growth": growth,
            "profitability": profitability,
            "analyst": analyst,
            "market_cap": info.get("marketCap"),
            "enterprise_value": info.get("enterpriseValue"),
            "risk_factors": risk_factors,
            "description": info.get("longBusinessSummary", ""),
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
