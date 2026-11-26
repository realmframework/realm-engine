"""Admit bounded anonymous work independently of the paid model quota."""

from collections import OrderedDict
from collections.abc import Callable
from threading import Lock
from time import monotonic

_GLOBAL_BURST = 32
_GLOBAL_PER_SECOND = 16
_VISITOR_BURST = 12
_VISITOR_PER_SECOND = 2
_MAX_VISITORS = 4096


def make_work_limiter(clock: Callable[[], float] = monotonic) -> Callable[[str], bool]:
    """Use a shared token bucket and bounded LRU of visitor buckets in each server worker."""
    lock = Lock()
    visitors: OrderedDict[str, tuple[float, float]] = OrderedDict()
    global_tokens, global_updated = float(_GLOBAL_BURST), clock()

    def admit(visitor: str) -> bool:
        nonlocal global_tokens, global_updated
        with lock:
            now = clock()
            global_tokens = min(_GLOBAL_BURST, global_tokens + (now - global_updated) * _GLOBAL_PER_SECOND)
            global_updated = now
            if global_tokens < 1:
                return False
            tokens, updated = visitors.get(visitor, (float(_VISITOR_BURST), now))
            tokens = min(_VISITOR_BURST, tokens + (now - updated) * _VISITOR_PER_SECOND)
            if tokens < 1:
                return False
            visitors[visitor] = (tokens - 1, now)
            visitors.move_to_end(visitor)
            if len(visitors) > _MAX_VISITORS:
                visitors.popitem(last=False)
            global_tokens -= 1
            return True

    return admit
