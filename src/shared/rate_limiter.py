import threading
from contextlib import contextmanager

from fastapi import HTTPException


class RateLimiter:
    def __init__(self, max_calls: int) -> None:
        self._semaphore = threading.Semaphore(max_calls)

    @contextmanager
    def acquire(self):
        acquired = self._semaphore.acquire(blocking=False)
        if not acquired:
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
        try:
            yield
        finally:
            self._semaphore.release()
