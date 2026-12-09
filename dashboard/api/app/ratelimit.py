"""Rate limit in-memory per kunci (02 7)."""
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException

_hits: dict[tuple[str, str], deque] = defaultdict(deque)
_lock = threading.Lock()  # ponytail: satu lock global; cukup untuk satu proses demo


def hit(bucket: str, key: str, limit: int, window_s: int = 3600) -> None:
    now = time.monotonic()
    with _lock:
        q = _hits[(bucket, key)]
        while q and now - q[0] > window_s:
            q.popleft()
        if len(q) >= limit:
            raise HTTPException(429, detail={"code": "rate_limited", "message": {
                "id": "Terlalu banyak permintaan. Coba lagi nanti.",
                "en": "Too many requests. Please try again later."}})
        q.append(now)
