"""Offline observer for samples emitted by a future normal-frame probe."""
from collections import deque
from dataclasses import dataclass

from display_paths import verify_path


@dataclass(frozen=True)
class Frame:
    generation: int
    owner: int
    thread: int
    started: int
    cleanup_started: int
    ended: int
    path: tuple
    visibility_calls: int
    disposal_calls: int
    shroud_ticks: int
    taint_ticks: int


class Observer:
    """Keep recent complete samples and detect lost or inconsistent records."""

    def __init__(self, capacity=64):
        if type(capacity) is not int or not 1 <= capacity <= 1024:
            raise ValueError("capacity must be between 1 and 1024")
        self._frames = deque(maxlen=capacity)
        self.rejected = 0
        self.evicted = 0
        self.missing = 0
        self.max_cleanup = 0

    @property
    def frames(self):
        return tuple(self._frames)

    def record(self, frame):
        previous = self._frames[-1] if self._frames else None
        try:
            if not isinstance(frame, Frame):
                raise ValueError("expected frame")
            numbers = (frame.generation, frame.owner, frame.thread,
                       frame.started, frame.cleanup_started, frame.ended,
                       frame.visibility_calls, frame.disposal_calls,
                       frame.shroud_ticks, frame.taint_ticks)
            if any(type(n) is not int or not 0 <= n < 2**64 for n in numbers):
                raise ValueError("invalid sample counter")
            if not frame.generation or not frame.owner or frame.owner != frame.thread:
                raise ValueError("invalid frame ownership")
            if not frame.started <= frame.cleanup_started <= frame.ended:
                raise ValueError("invalid sample timing")
            if previous and (frame.generation <= previous.generation or
                             frame.started < previous.ended):
                raise ValueError("out-of-order sample")
            if (type(frame.path) is not tuple or not 2 <= len(frame.path) <= 32 or
                    any(type(event) is not str or len(event) > 24 for event in frame.path)):
                raise ValueError("invalid event sequence")
            verify_path(frame.path)
            if ((frame.shroud_ticks and "shroud" not in frame.path) or
                    (frame.taint_ticks and "taint" not in frame.path)):
                raise ValueError("terrain sample without wrapper")
        except ValueError:
            self.rejected += 1
            return False
        if previous:
            self.missing += frame.generation - previous.generation - 1
        self.evicted += len(self._frames) == self._frames.maxlen
        self.max_cleanup = max(self.max_cleanup, frame.ended - frame.cleanup_started)
        self._frames.append(frame)
        return True
