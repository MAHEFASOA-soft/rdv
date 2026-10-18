"""Limiteur de débit simple (fenêtre glissante), sans dépendance : anti-spam et anti-force-brute."""
import time
from collections import deque


class Limiter:
    def __init__(self, limit: int, window_s: float):
        self.limit, self.window_s, self._hits = limit, window_s, deque()

    def allow(self, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        while self._hits and now - self._hits[0] > self.window_s:
            self._hits.popleft()
        if len(self._hits) >= self.limit:
            return False
        self._hits.append(now)
        return True
