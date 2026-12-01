import asyncio
from typing import Callable
from winsdk.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionManager as MediaManager,
)
from models import Track

class MediaWatcher:
    def __init__(self, on_track: Callable[[Track], None], app_filter: str = ""):
        self._on_track = on_track
        self._filter = app_filter.lower()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._manager = None
        self._session = None
        self._token = None
        self._tasks: set[asyncio.Task] = set()

    async def start(self) -> None:
        self._loop = asyncio.get_running_loop()
        self._manager = await MediaManager.request_async()
        self._manager.add_sessions_changed(
            lambda s, a: self._loop.call_soon_threadsafe(self._attach)
        )
        self._attach()

    def _find_session(self):
        for session in self._manager.get_sessions():
            if self._filter in session.source_app_user_model_id.lower():
                return session
        return None

    def _detach(self) -> None:
        if self._session is not None and self._token is not None:
            self._session.remove_media_properties_changed(self._token)
        self._session = None
        self._token = None

    def _attach(self) -> None:
        self._detach()
        session = self._find_session()
        if session is None:
            return
        self._session = session
        self._token = session.add_media_properties_changed(self._on_props_changed)
        self._spawn(self._refresh())

    def _on_props_changed(self, sender, args) -> None:
        self._loop.call_soon_threadsafe(lambda: self._spawn(self._refresh()))

    def _spawn(self, coro) -> None:
        task = self._loop.create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _refresh(self) -> None:
        if self._session is None:
            return
        try:
            props = await self._session.try_get_media_properties_async()
        except Exception:
            return 
        if props is None or not props.title:
            return
        self._on_track(Track(props.title, props.artist, props.album_title))