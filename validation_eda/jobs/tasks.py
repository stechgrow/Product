"""Job runners. Validation runs as a background job with status queued -> processing -> done | failed.

InlineJobRunner (tests/dev) and ThreadJobRunner are provided. A Redis-backed runner (for example RQ) is the
production target but is NOT implemented or tested here: implement `submit(fn, *args)` to enqueue the call.
"""
from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Protocol

log = logging.getLogger("validation_eda.jobs")


class JobRunner(Protocol):
    def submit(self, fn: Callable[..., Any], *args: Any) -> None: ...


class InlineJobRunner:
    def submit(self, fn, *args):
        fn(*args)


class ThreadJobRunner:
    def __init__(self, max_workers: int = 2):
        self._pool = ThreadPoolExecutor(max_workers=max_workers)

    def submit(self, fn, *args):
        self._pool.submit(fn, *args)
