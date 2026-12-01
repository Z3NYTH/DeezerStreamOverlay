import asyncio
import json
from pathlib import Path
from aiohttp import web
from track_store import TrackStore
from models import Track

STATIC = Path(__file__).parent / "static"

async def now_playing_page(request):
    path = STATIC / "theme.html"
    if not path.is_file():
        return web.Response(status=404, text=f"Fichier introuvable : {path}")
    return web.Response(
        text=path.read_text(encoding="utf-8"),
        content_type="text/html",
    )

async def api_now_playing(request):
    track = request.app["store"].current
    return web.json_response(track.to_dict() if track else None)

async def _send(resp: web.StreamResponse, track: Track) -> None:
    data = json.dumps(track.to_dict())
    await resp.write(f"event: track\ndata: {data}\n\n".encode())

async def api_stream(request):
    store: TrackStore = request.app["store"]
    resp = web.StreamResponse(headers={
        "Content-Type": "text/event-stream",
        "Cache-Control": "no-cache",
    })
    await resp.prepare(request)
    queue = store.subscribe()
    try:
        if store.current:
            await _send(resp, store.current)
        while True:
            try:
                track = await asyncio.wait_for(queue.get(), timeout=15)
                await _send(resp, track)
            except asyncio.TimeoutError:
                await resp.write(b": ping\n\n")
    except ConnectionResetError:
        pass
    finally:
        store.unsubscribe(queue)
    return resp

def create_app(store: TrackStore) -> web.Application:
    app = web.Application()
    app["store"] = store
    app.router.add_get("/now-playing", now_playing_page)
    app.router.add_get("/api/now-playing", api_now_playing)
    app.router.add_get("/api/stream", api_stream)
    return app