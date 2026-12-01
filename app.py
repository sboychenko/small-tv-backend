import asyncio
import json
import logging
import os
import time
from contextlib import asynccontextmanager, suppress
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware

logger = logging.getLogger("uvicorn.error")
MAX_AGE = 86400
UNAVAILABLE = b'{"error":"unavailable"}'


def fetch_youtube(channel_id: str, api_key: str) -> bytes:
    query = urlencode({
        "part": "statistics",
        "id": channel_id,
        "fields": "items(statistics(hiddenSubscriberCount,subscriberCount,viewCount))",
    })
    request = Request(
        f"https://www.googleapis.com/youtube/v3/channels?{query}",
        headers={"X-Goog-Api-Key": api_key},
    )
    with urlopen(request, timeout=5) as response:
        payload = json.load(response)
    stats = payload["items"][0]["statistics"]
    subscribers = None if stats["hiddenSubscriberCount"] else int(stats["subscriberCount"])
    return json.dumps(
        {"youtube": {"subscribers": subscribers, "views": int(stats["viewCount"])}},
        separators=(",", ":"),
    ).encode()


async def refresh(app: FastAPI, channel_id: str, api_key: str, interval: int) -> None:
    while True:
        try:
            body = await asyncio.to_thread(fetch_youtube, channel_id, api_key)
            app.state.snapshot = (time.monotonic(), body)
        except (OSError, ValueError, KeyError, IndexError, TypeError) as error:
            logger.warning(
                "YouTube refresh failed (%s, HTTP status %s)",
                type(error).__name__,
                getattr(error, "code", None),
            )
        await asyncio.sleep(interval)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.snapshot = None
    channel_id = os.getenv("YOUTUBE_CHANNEL_ID")
    api_key = os.getenv("YOUTUBE_API_KEY")
    if not channel_id or not api_key:
        logger.warning("Set YOUTUBE_CHANNEL_ID and YOUTUBE_API_KEY to enable YouTube updates")
        yield
        return

    interval = int(os.getenv("YOUTUBE_REFRESH_SECONDS", "300"))
    if interval < 1:
        raise ValueError("YOUTUBE_REFRESH_SECONDS must be positive")
    task = asyncio.create_task(refresh(app, channel_id, api_key, interval))
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
)


@app.get("/healthz")
async def health():
    return Response(status_code=204)


@app.get("/small-tv")
async def small_tv():
    snapshot = app.state.snapshot
    headers = {"Cache-Control": "no-store"}
    if snapshot is None or time.monotonic() - snapshot[0] >= MAX_AGE:
        return Response(UNAVAILABLE, 503, headers=headers, media_type="application/json")
    return Response(snapshot[1], headers=headers, media_type="application/json")
