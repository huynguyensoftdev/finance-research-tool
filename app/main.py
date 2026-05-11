from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.routers import market, news, research, search

BASE_DIR = Path(__file__).resolve().parent.parent

app = FastAPI(title="Finance Research Tool", version="0.1.0")

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app.include_router(market.router, prefix="/api/market", tags=["market"])
app.include_router(search.router, prefix="/api/search", tags=["search"])
app.include_router(news.router, prefix="/api/news", tags=["news"])
app.include_router(research.router, prefix="/api/research", tags=["research"])


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


def start():
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    start()
