"""Bounded reuse of results over two observed comparison ranges."""

from bisect import bisect_right
from itertools import accumulate
from random import Random


def label():
    return (
        "Paginate a paragraph while resizing its frame",
        "Select jobs within compute and memory budgets",
        "Find pulse starts while tuning a hysteresis detector",
        "Select jobs under widely changing resource budgets",
    )


def _pages(data, width, height):
    advance, words = data
    pages, page = [], []
    used = start = 0
    for i, word in enumerate(words):
        if i != start and not width >= used + word:
            page.append(i)
            if not height >= (len(page) + 1) * advance:
                pages.append(tuple(page))
                page = []
            used = 0
            start = i
        used += word
    if words:
        page.append(len(words))
        pages.append(tuple(page))
    return tuple(pages)


def _jobs(data, cpu, memory):
    taken = []
    used = size = 0
    for i, (work, space) in enumerate(data):
        if cpu >= used + work and memory >= size + space:
            taken.append(i)
            used += work
            size += space
    return tuple(taken)


def _pulses(data, reset, trigger):
    starts = []
    armed = True
    for i, level in enumerate(data):
        if armed:
            if not trigger >= level:
                starts.append(i)
                armed = False
        elif reset >= level:
            armed = True
    return tuple(starts)


def _kernel(op):
    if op == "pages":
        return _pages
    if op == "jobs":
        return _jobs
    if op == "pulses":
        return _pulses
    raise ValueError(op)


def direct(payload):
    op, data, requests = payload
    run = _kernel(op)
    return tuple(run(data, x, y) for x, y in requests)


def _prepare_pages(data):
    advance, words = data
    ends = tuple(accumulate(words, initial=0))
    n = len(words)

    def solve(width, height):
        per_page = max(1, height // advance)
        lines = []
        start = 0
        while start < n:
            # Force one word even if it is too wide.
            start = bisect_right(ends, ends[start] + width, start + 2) - 1
            lines.append(start)
        return tuple(tuple(lines[i:i + per_page]) for i in range(0, len(lines), per_page))
    return solve


def _prepare_jobs(data):
    work = tuple(accumulate(w for w, _ in data))
    space = tuple(accumulate(s for _, s in data))
    n = len(data)
    if not n:
        return lambda cpu, memory: ()
    floor_w = min(w for w, _ in data)
    floor_s = min(s for _, s in data)

    def solve(cpu, memory):
        k = min(bisect_right(work, cpu), bisect_right(space, memory))
        if k:
            cpu -= work[k - 1]
            memory -= space[k - 1]
        if k == n or cpu < floor_w or memory < floor_s:
            return tuple(range(k))
        taken = list(range(k))
        # The first job after the maximal prefix could not fit.
        for i in range(k + 1, n):
            w, s = data[i]
            if w <= cpu and s <= memory:
                taken.append(i)
                cpu -= w
                memory -= s
                if cpu < floor_w or memory < floor_s:
                    break
        return tuple(taken)
    return solve


def _prepare_pulses(data):
    levels = sorted(set(data))
    cache = {}

    def solve(reset, trigger):
        key = (bisect_right(levels, reset), bisect_right(levels, trigger))
        found = cache.get(key)
        if found is None:
            found = _pulses(data, reset, trigger)
            cache[key] = found
        return found
    return solve


def _prepare(op, data):
    if op == "pages":
        return _prepare_pages(data)
    if op == "jobs":
        return _prepare_jobs(data)
    if op == "pulses":
        return _prepare_pulses(data)
    raise ValueError(op)


def strong(payload):
    op, data, requests = payload
    solve = _prepare(op, data)
    return tuple(solve(x, y) for x, y in requests)


class _Limit:
    """Capture just the tightest successful and failed >= tests."""
    __slots__ = ("value", "low", "stop")

    def __init__(self, value):
        self.value = value
        self.low = 0
        self.stop = 1 << 256

    def __ge__(self, need):
        if self.value >= need:
            if self.low < need:
                self.low = need
            return True
        if need < self.stop:
            self.stop = need
        return False


def optimized(payload):
    op, data, requests = payload
    run = _kernel(op)
    remaining = iter(requests)
    answers = []
    credit = 3
    bands = []
    for x, y in remaining:
        for i, (left, right, bottom, top, reply) in enumerate(bands):
            if left <= x < right and bottom <= y < top:
                if i:
                    bands.insert(0, bands.pop(i))
                if credit < 6:
                    credit += 1
                break
        else:
            if credit == 0:
                solve = _prepare(op, data)
                answers.append(solve(x, y))
                answers.extend(solve(u, v) for u, v in remaining)
                return tuple(answers)
            a, b = _Limit(x), _Limit(y)
            reply = run(data, a, b)
            if len(bands) == 4:
                bands.pop()
            bands.insert(0, (a.low, a.stop, b.low, b.stop, reply))
            credit -= 1
        answers.append(reply)
    return tuple(answers)


def cases(seed):
    rng = Random(seed)

    def pick(stop):
        return int(rng.random() * stop)

    def drag(centers, span):
        return tuple((x + i - span // 2, y + pick(span) - span // 2)
                     for x, y in centers for i in range(span))

    words = tuple(500 + pick(3200) for _ in range(84))
    frames = drag(((14600 + pick(800), 5300 + pick(400)),
                   (20900 + pick(800), 7700 + pick(400)),
                   (17600 + pick(800), 6400 + pick(400))), 24)
    jobs = tuple((240 + pick(3000), 110 + pick(1500)) for _ in range(80))
    budgets = drag(((28000 + pick(900), 19000 + pick(400)),
                    (62500 + pick(900), 27000 + pick(400)),
                    (48000 + pick(900), 36000 + pick(400))), 24)
    series = []
    for _ in range(7):
        series.append(195 + pick(60))
        series.extend(130 + pick(78) for _ in range(7))
        series.append(5 + pick(30))
        series.extend(38 + pick(70) for _ in range(7))
    tuning = drag(((56, 158), (80, 180), (62, 214)), 24)
    churn = tuple((pick(110000), pick(56000)) for _ in range(72))
    return {
        "first": ("pages", (1152, words), frames),
        "second": ("jobs", jobs, budgets),
        "third": ("pulses", tuple(series), tuning),
        "adverse": ("jobs", jobs, churn),
    }
