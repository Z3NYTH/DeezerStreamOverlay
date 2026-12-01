import asyncio
from aiohttp import web
from track_store import TrackStore
from media_watcher import MediaWatcher
from server import create_app

async def main():
    store = TrackStore()

    watcher = MediaWatcher(on_track=store.update, app_filter="deezer")
    await watcher.start()

    runner = web.AppRunner(create_app(store))
    await runner.setup()
    await web.TCPSite(runner, "localhost", 4242).start()

    print("Overlay : http://localhost:4242/now-playing")
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())