"""Shared helpers for the FL Studio MCP bridge handlers."""

import math


def fl(name):
    """Import an FL Studio API module lazily (they only exist inside FL)."""
    return __import__(name)


_logger = print


def set_logger(fn):
    global _logger
    _logger = fn


def log(msg):
    _logger(str(msg))


class RpcError(Exception):
    pass


HANDLERS = {}

# Methods that change the project. A batch containing any of them gets one
# undo checkpoint.
WRITES = set()


def rpc(name, write=False):
    def deco(fn):
        HANDLERS[name] = fn
        if write:
            WRITES.add(name)
        return fn
    return deco


def call(method, params):
    fn = HANDLERS.get(method)
    if fn is None:
        raise RpcError("unknown method: %s" % method)
    return fn(params or {})


def color_to_hex(c):
    return "#%06X" % (c & 0xFFFFFF)


def hex_to_color(s):
    s = str(s).lstrip("#")
    if len(s) != 6:
        raise RpcError("color must be '#RRGGBB'")
    return int(s, 16)


def lin_to_db(v):
    return round(20 * math.log10(v), 2) if v > 1e-9 else -200.0


def solve_fader(set_fn, get_db, target_db, lo=0.0, hi=1.0):
    """Find the normalized fader value giving target_db by bisection.

    FL's fader curve is not documented, so ask FL itself: set a value, read
    back its dB, repeat. Runs inside one request on FL's main thread.
    """
    for _ in range(24):
        mid = (lo + hi) / 2
        set_fn(mid)
        if get_db() < target_db:
            lo = mid
        else:
            hi = mid
    set_fn(hi)
    return hi
