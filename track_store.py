import asyncio
from models import Track

class TrackStore:
    def __init__(self):
        self._current: Track | None = None
        self._subscribers: set[asyncio.Queue] = set()

    @property
    def current(self) -> Track | None:
        return self._current

    def update(self, track: Track) -> None:
        if track == self._current:
            return
        self._current = track
        for queue in self._subscribers:
            try:
                queue.put_nowait(track)
            except asyncio.QueueFull:
                pass

    def subscribe(self) -> asyncio.Queue:
        queue = asyncio.Queue(maxsize=10)
        self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        self._subscribers.discard(queue)