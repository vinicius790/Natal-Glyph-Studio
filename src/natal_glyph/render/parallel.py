"""Parallel frame streaming using ThreadPoolExecutor (NumPy & Pillow release the GIL without Windows spawn overhead)."""
from __future__ import annotations

from concurrent.futures import Future, ThreadPoolExecutor
import os
from typing import Callable, Iterator
from PIL import Image


def render_frames_parallel(
    total_frames: int,
    render_fn: Callable[[int], Image.Image],
    max_workers: int | None = None,
) -> Iterator[bytes]:
    """Yield ordered raw RGB24 frame bytes using a bounded sliding window of worker threads."""
    if total_frames <= 0:
        return
    workers = max_workers or min(8, max(2, (os.cpu_count() or 4)))
    if total_frames == 1 or workers <= 1:
        for idx in range(total_frames):
            yield render_fn(idx).tobytes()
        return

    window = workers * 2
    with ThreadPoolExecutor(max_workers=workers) as pool:
        pending: dict[int, Future[bytes]] = {}
        next_submit = 0

        def _task(frame_idx: int) -> bytes:
            return render_fn(frame_idx).tobytes()

        while next_submit < min(total_frames, window):
            pending[next_submit] = pool.submit(_task, next_submit)
            next_submit += 1

        for out_idx in range(total_frames):
            fut = pending.pop(out_idx)
            data = fut.result()
            if next_submit < total_frames:
                pending[next_submit] = pool.submit(_task, next_submit)
                next_submit += 1
            yield data
