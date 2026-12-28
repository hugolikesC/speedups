"""Replay queued setting changes, sharing pure previews by observed reads."""

from heapq import heapreplace
from random import Random


def _wrap(words, s):
    # Pick a page width, then resolve the optional list indentation.
    width = s[1 + s[0]]
    style = s[4]
    indent = s[4 + style] if style else 0
    ends = []
    used = 0
    for pos, length in enumerate(words):
        if used + 1 + length > width:
            ends.append(pos)
            used = indent + length
        else:
            used += length + (used != 0)
    ends.append(len(words))
    return tuple(ends)


def _dispatch(jobs, s):
    # Earliest-free server, with staggered starts for the optional extra crew.
    pool = s[0]
    workers = s[1 + pool]
    servers = [(0, i) for i in range(workers)]
    if s[4]:
        servers.append((s[5 + pool], workers))
    plan = []
    for arrival, duration in jobs:
        ready, server = servers[0]
        finish = max(ready, arrival) + duration
        heapreplace(servers, (finish, server))
        plan.append((server, finish))
    return tuple(plan)


def _palette(pixels, s):
    # Quantize a grayscale strip with optional offset and error feedback.
    depth = s[0]
    levels = s[1 + depth]
    offset = s[5] if s[4] else 0
    feedback = s[7] if s[6] else 0
    error = 0
    result = bytearray()
    for x in pixels:
        adjusted = x + offset + error
        index = min(levels, max(0, (adjusted * levels + 127) // 255))
        value = (255 * index + levels // 2) // levels
        result.append(value)
        error = (adjusted - value) * feedback // 8
    return bytes(result)


def _view(kind):
    if kind == "lines":
        return _wrap
    if kind == "servers":
        return _dispatch
    if kind == "gray":
        return _palette
    raise ValueError(kind)


def direct(payload):
    kind, data, initial, edits = payload
    view = _view(kind)
    state = list(initial)
    return _finish(view, data, state, edits, [])


def _finish(view, data, state, edits, out):
    for field, value in edits:
        state[field] = value
        out.append(view(data, state))
    return tuple(out), tuple(state)


class _Watch:
    __slots__ = ("state", "seen")

    def __init__(self, state):
        self.state = state
        self.seen = 0

    def __getitem__(self, field):
        self.seen |= 1 << field
        return self.state[field]


def strong(payload):
    """Skip irrelevant writes and memoize every evaluated full snapshot."""
    kind, data, initial, edits = payload
    view = _view(kind)
    state = list(initial)
    watch = _Watch(state)
    cache = {}
    out = []
    for field, value in edits:
        changed = state[field] != value
        state[field] = value
        if not out or (changed and seen & (1 << field)):
            key = tuple(state)
            saved = cache.get(key)
            if saved is None:
                watch.seen = 0
                reply = view(data, watch)
                seen = watch.seen
                cache[key] = reply, seen
                if len(out) == 11 and len(cache) == 12:
                    out.append(reply)
                    return _finish(view, data, state, edits[12:], out)
            else:
                reply, seen = saved
        out.append(reply)
    return tuple(out), tuple(state)


class _Trace:
    __slots__ = ("state", "node", "seen")

    def __init__(self, state):
        self.state = state

    def __getitem__(self, field):
        self.seen |= 1 << field
        value = self.state[field]
        node = self.node
        if node[0] is None:
            node[0], node[1] = field, {}
        child = node[1].get(value)
        if child is None:
            child = node[1][value] = [None, None]
        self.node = child
        return value


def optimized(payload):
    """Learn a decision tree of reads for this job alone."""
    kind, data, initial, edits = payload
    view = _view(kind)
    state = list(initial)
    trace = _Trace(state)
    root = [None, None]
    out = []
    misses = 0
    for field, value in edits:
        changed = state[field] != value
        state[field] = value
        if not out or (changed and seen & (1 << field)):
            node = root
            while node is not None and node[0] is not None and node[0] >= 0:
                node = node[1].get(state[node[0]])
            if node is not None and node[0] == -1:
                reply, seen = node[1]
            else:
                trace.node = root
                trace.seen = 0
                reply = view(data, trace)
                seen = trace.seen
                trace.node[:] = -1, (reply, seen)
                misses += 1
                if len(out) == 11 and misses == 12:
                    out.append(reply)
                    return _finish(view, data, state, edits[12:], out)
        out.append(reply)
    return tuple(out), tuple(state)


def label():
    return ("Reflow text while editing page and list styles",
            "Preview job assignments under changing crew schedules",
            "Adjust gray levels, brightness and dithering for a pixel strip",
            "Reflow text at a succession of distinct page widths")


def cases(seed):
    r = Random(seed)

    def pick(n):
        return int(n * r.random())

    def changes(initial, options, controls):
        values = list(initial)
        result = []
        for _ in range(192):
            key = controls[pick(len(controls))]
            choices = options[key]
            other = tuple(x for x in choices if x != values[key])
            value = other[pick(len(other))]
            values[key] = value
            result.append((key, value))
        return tuple(result)

    words = tuple(1 + pick(11) for _ in range(64))
    page = (0, 29, 44, 63, 0, 2, 5)
    widths = ((0, 1, 2), (26, 29), (40, 44), (59, 63),
              (0, 1, 2), (2, 3), (5, 7))
    pages = changes(page, widths, (0, 0, 0, 0, 1, 2, 3, 4, 4, 5, 6))

    arrival = 0
    jobs = []
    for _ in range(44):
        arrival += pick(4)
        jobs.append((arrival, 2 + pick(12)))
    shifts = (0, 2, 3, 4, 0, 9, 13, 17)
    plans = ((0, 1, 2), (2, 3), (3, 4), (4, 5), (0, 1),
             (9, 15), (13, 21), (17, 30))
    staffing = changes(shifts, plans, (0, 0, 0, 1, 2, 3, 4, 4, 5, 6, 7))

    pixels = bytes(pick(256) for _ in range(36))
    gray = (0, 1, 3, 7, 0, -8, 0, 4)
    tones = ((0, 1, 2), (1, 2), (3, 4), (7, 15), (0, 1),
             (-8, 12), (0, 1), (4, 7))
    grading = changes(gray, tones, (0, 0, 0, 1, 2, 3, 4, 5, 6, 7))
    start = 14 + pick(6)
    sweep = tuple((1, start + i) for i in range(96))
    return {"first": ("lines", words, page, pages),
            "second": ("servers", tuple(jobs), shifts, staffing),
            "third": ("gray", pixels, gray, grading),
            "adverse": ("lines", words, page, sweep)}
