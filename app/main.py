import asyncio
import json
import logging
import os
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timezone
from pathlib import Path

import httpx
from bs4 import BeautifulSoup
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles


logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)

SOURCE_URL = os.getenv(
    "SOURCE_URL",
    "https://www.ege.spb.ru/result/index.php?mode=ege2026&wave=1",
)
CHECK_INTERVAL_SECONDS = max(10, int(os.getenv("CHECK_INTERVAL_SECONDS", "300")))
REQUEST_TIMEOUT_SECONDS = max(1, int(os.getenv("REQUEST_TIMEOUT_SECONDS", "20")))
STATE_FILE = Path(os.getenv("STATE_FILE", "/data/status.json"))
SUBJECT = "Физика"
PUBLISHED_TEXT = "Результаты размещены"

state: dict = {
    "released": None,
    "checked_at": None,
    "published_at": None,
    "error": None,
}
state_lock = asyncio.Lock()


def parse_status(html: bytes) -> tuple[bool, str | None]:
    """Return publication status and the date shown by the source site."""
    # The source explicitly declares windows-1251 and occasionally sends an
    # incomplete HTTP charset, so decode it deterministically.
    text = html.decode("windows-1251")
    soup = BeautifulSoup(text, "html.parser")
    main_period = soup.select_one("#w2")
    if main_period is None:
        raise ValueError("Не найдена панель основного периода (#w2)")

    for row in main_period.select(".row"):
        columns = row.find_all("div", recursive=False)
        if len(columns) < 2:
            continue
        subject = columns[0].get_text(" ", strip=True)
        publication = columns[1].get_text(" ", strip=True)
        if subject == SUBJECT:
            # A subject can occur more than once in the main period (reserve
            # days, for example).  An unpublished occurrence must not hide a
            # later occurrence whose results have already been published.
            if PUBLISHED_TEXT in publication:
                published_at = publication.replace(PUBLISHED_TEXT, "", 1).strip()
                return True, published_at or None

    return False, None


def load_state() -> None:
    try:
        saved = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("Не удалось прочитать сохранённый статус: %s", exc)
        return

    for key in state:
        if key in saved:
            state[key] = saved[key]


def save_state() -> None:
    try:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        temporary = STATE_FILE.with_suffix(".tmp")
        temporary.write_text(
            json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        temporary.replace(STATE_FILE)
    except OSError as exc:
        logger.error("Не удалось сохранить статус: %s", exc)


async def check_source(client: httpx.AsyncClient) -> None:
    checked_at = datetime.now(timezone.utc).isoformat()
    try:
        response = await client.get(SOURCE_URL)
        response.raise_for_status()
        released, published_at = parse_status(response.content)
    except Exception as exc:
        logger.exception("Проверка страницы ЕГЭ завершилась ошибкой")
        async with state_lock:
            # A failed request must not turn a previously known "yes" into "no".
            state["error"] = str(exc)
            save_state()
        return

    async with state_lock:
        state.update(
            released=released,
            checked_at=checked_at,
            published_at=published_at,
            error=None,
        )
        save_state()
    logger.info("Проверка завершена: released=%s", released)


async def monitor() -> None:
    headers = {"User-Agent": "physics-EGE-results-monitor/1.0"}
    timeout = httpx.Timeout(REQUEST_TIMEOUT_SECONDS)
    async with httpx.AsyncClient(headers=headers, timeout=timeout, follow_redirects=True) as client:
        while True:
            await check_source(client)
            await asyncio.sleep(CHECK_INTERVAL_SECONDS)


@asynccontextmanager
async def lifespan(_: FastAPI):
    load_state()
    task = asyncio.create_task(monitor())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


app = FastAPI(title="Статус результатов ЕГЭ по физике", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/api/status")
async def get_status() -> dict:
    async with state_lock:
        return {**state, "interval_seconds": CHECK_INTERVAL_SECONDS}


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse("app/static/index.html")
