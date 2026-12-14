"""
Простейший сайт-обёртка для радио.

Отдаёт HTML-страницу с плеером, который слушает поток Icecast (/radio),
и проксирует запросы к статусу Icecast, чтобы показывать "сейчас играет".
"""

import os
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

# Адрес Icecast внутри docker-сети и снаружи (для браузера).
# Внутри compose ходим по имени сервиса "icecast".
ICECAST_INTERNAL = os.getenv("ICECAST_INTERNAL", "http://icecast:8000")
# То, что подставится в браузерный <audio src=...>. По умолчанию тот же хост,
# что открыл пользователь, но порт 8000.
STREAM_PUBLIC_PATH = os.getenv("STREAM_PUBLIC_PATH", "/radio")
STREAM_PUBLIC_PORT = os.getenv("STREAM_PUBLIC_PORT", "8000")

app = FastAPI(title="Prototype Radio")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

static_dir = os.path.join(BASE_DIR, "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "stream_path": STREAM_PUBLIC_PATH,
            "stream_port": STREAM_PUBLIC_PORT,
        },
    )


@app.get("/api/nowplaying")
async def nowplaying():
    """Возвращает метаданные из Icecast (что сейчас играет)."""
    url = f"{ICECAST_INTERNAL}/status-json.xsl"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()
    except Exception as exc:  # noqa: BLE001 - для прототипа достаточно
        return JSONResponse(
            {"online": False, "error": str(exc)}, status_code=200
        )

    # Структура status-json.xsl: icestats.source может быть dict или list.
    source = data.get("icestats", {}).get("source")
    if source is None:
        return {"online": False, "title": None, "listeners": 0}
    if isinstance(source, list):
        source = source[0] if source else {}

    return {
        "online": True,
        "title": source.get("title") or source.get("server_name"),
        "listeners": source.get("listeners", 0),
    }


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}
