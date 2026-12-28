"""Bounded reuse across the rows and revisions of a staged computation."""

from collections import OrderedDict
from collections.abc import Callable
from dataclasses import asdict, dataclass
from random import Random
import csv
import re
import sys


@dataclass(frozen=True)
class Plan:
    select: Callable[[int, int], int]
    prepare: Callable[[int], bytes]
    stages: tuple[Callable[[bytes], bytes], ...]


@dataclass
class Work:
    index_edges: int = 0
    updates: int = 0
    edges: int = 0
    selects: int = 0
    requests: int = 0
    prepares: int = 0
    prepared_bytes: int = 0
    stages: int = 0
    stage_bytes: int = 0
    output_refs: int = 0
    probes: int = 0
    byte_key_volume: int = 0
    hits: int = 0
    admissions: int = 0
    evictions: int = 0
    touches: int = 0
    protected: int = 0
    link_checks: int = 0
    link_stores: int = 0
    link_drops: int = 0
    stale: int = 0
    borrowed: int = 0
    promotions: int = 0
    oversize: int = 0
    bypass: int = 0
    retained_bytes: int = 0
    peak_bytes: int = 0

    def store(self, added, removed=None):
        if removed is not None:
            self.evictions += 1
            self.retained_bytes -= removed
        self.admissions += 1
        self.retained_bytes += added
        self.peak_bytes = max(self.peak_bytes, self.retained_bytes)


class Chance:
    """Inspect one FIFO victim per miss. A hit protects it against one eviction."""

    def __init__(self, compute, work, capacity, limit, live, gate, retry=True):
        self.compute, self.work = compute, work
        self.entries = OrderedDict()
        self.capacity = capacity
        self.live = live
        self.retry = retry
        self.links = OrderedDict()
        self.limit = limit
        self.period = 2 * capacity if gate else 0
        self.misses = self.rest = 0

    def __call__(self, code, row):
        w = self.work
        w.probes += 1
        prior = self.entries.get(code)
        if prior is not None:
            self.misses = self.rest = 0
            prior[1] = True
            w.hits += 1
            w.touches += 1
            return prior[0]

        # A denied insertion may still be held by a current output row.
        # A link alone cannot establish that the row still has this code.
        result = None
        repeated = False
        if self.links:
            w.link_checks += 1
            owner = self.links.pop(code, None)
            if owner is not None:
                codes, values = self.live
                if codes[owner] == code:
                    result = values[owner]
                    w.hits += 1
                    w.borrowed += 1
                    self.misses = self.rest = 0
                else:
                    w.stale += 1
                    # The bytes have gone, but this is a second request
                    # for a key that was turned away. Prefer it on retry.
                    repeated = self.retry
        if result is None:
            # Pause only admissions. Resident values and live rows remain
            # readable, and a hit ends the pause immediately.
            if self.rest:
                self.rest -= 1
                w.bypass += 1
                return self.compute(code)
            if self.period:
                self.misses += 1
                if self.misses == self.period:
                    self.misses = 0
                    self.rest = self.period
            result = self.compute(code)
        if len(result) > self.limit:
            w.oversize += 1
            return result
        removed = None
        if len(self.entries) == self.capacity:
            tag, victim = self.entries.popitem(last=False)
            if victim[1] and not repeated:
                victim[1] = False
                self.entries[tag] = victim
                w.protected += 1
                if self.live is not None:
                    if len(self.links) == self.capacity:
                        self.links.popitem(last=False)
                        w.link_drops += 1
                    self.links[code] = row
                    w.link_stores += 1
                return result
            if victim[1]:
                w.promotions += 1
            removed = len(victim[0])
        w.store(len(result), removed)
        self.entries[code] = [result, False]
        return result


def _key_size(key):
    return len(key) if type(key) is bytes else 0


def lru(compute, work, capacity, limit):
    """Conventional fully associative LRU with the same per-entry byte limit."""
    saved = OrderedDict()

    def fetch(key):
        work.probes += 1
        work.byte_key_volume += _key_size(key)
        value = saved.get(key)
        if value is not None:
            work.hits += 1
            saved.move_to_end(key)
            work.touches += 1
            return value
        value = compute(key)
        cost = len(value) + _key_size(key)
        if cost > limit:
            work.oversize += 1
            return value
        removed = None
        if len(saved) == capacity:
            k, v = saved.popitem(last=False)
            removed = _key_size(k) + len(v)
        saved[key] = value
        work.store(cost, removed)
        return value

    return fetch


def current_rows(compute, work, capacity, live):
    """A control holding only row numbers, with twice the usual tag budget."""
    owners = OrderedDict()
    codes, values = live

    def fetch(code, row):
        work.probes += 1
        work.link_checks += 1
        owner = owners.pop(code, None)
        if owner is not None and codes[owner] == code:
            work.hits += 1
            work.borrowed += 1
            value = values[owner]
        else:
            work.stale += int(owner is not None)
            value = compute(code)
        if len(owners) == 2 * capacity:
            owners.popitem(last=False)
            work.link_drops += 1
        owners[code] = row
        work.link_stores += 1
        return value

    return fetch


def evaluator(plan, method, work, capacity, limit, live):
    def prepare(code):
        data = plan.prepare(code)
        work.prepares += 1
        work.prepared_bytes += len(data)
        return data

    def finish(data):
        for stage in plan.stages:
            data = stage(data)
            work.stages += 1
            work.stage_bytes += len(data)
        return data

    def direct(code, row=None):
        return finish(prepare(code))

    if method in ("full", "delta"):
        return direct
    if method == "late":
        lookup = lru(finish, work, capacity, limit)
        return lambda code, row: lookup(prepare(code))
    if method in ("early", "double"):
        lookup = lru(direct, work, capacity * (2 if method == "double" else 1), limit)
        return lambda code, row: lookup(code)
    if method == "current":
        return current_rows(direct, work, capacity, live)
    if method in ("chance", "links", "retry", "bounded"):
        return Chance(direct, work, capacity, limit,
                      None if method == "chance" else live, gate=method == "bounded",
                      retry=method in ("retry", "bounded"))
    raise ValueError(method)


def outputs(plan, initial, jobs, frames, method="bounded", *, capacity=17,
            limit=512, work=None):
    """Yield a fresh ordered list for the initial sources and every patch batch.

    Each job selects from two source indices. Each frame contains (index,
    replacement) pairs. Callbacks must be fixed, pure and total for this run.
    """
    if capacity < 1 or limit < 0:
        raise ValueError("expected positive capacity and nonnegative byte limit")
    w = Work() if work is None else work
    src = list(initial)
    codes, values = [], []
    evaluate = evaluator(plan, method, w, capacity, limit, (codes, values))
    select = plan.select
    width = len(jobs)
    if method == "full":
        def render():
            w.selects += width
            w.requests += width
            w.output_refs += width
            return [evaluate(select(src[a], src[b]), None) for a, b in jobs]

        yield render()
        for frame in frames:
            for index, value in frame:
                src[index] = value
                w.updates += 1
            yield render()
        return

    users = [[] for _ in src]
    for j, (a, b) in enumerate(jobs):
        users[a].append(j)
        users[b].append(j)
    w.index_edges += 2 * width
    queued = bytearray(width)
    for j, (a, b) in enumerate(jobs):
        code = select(src[a], src[b])
        values.append(evaluate(code, j))
        codes.append(code)
    w.selects += width
    w.requests += width
    w.output_refs += width
    yield values.copy()

    for frame in frames:
        dirty = []
        for index, value in frame:
            w.updates += 1
            if src[index] == value:
                continue
            src[index] = value
            for j in users[index]:
                w.edges += 1
                if not queued[j]:
                    dirty.append(j)
                    queued[j] = 1
        for j in dirty:
            queued[j] = 0
            a, b = jobs[j]
            code = select(src[a], src[b])
            w.selects += 1
            if code != codes[j]:
                w.requests += 1
                values[j] = evaluate(code, j)
                codes[j] = code
        w.output_refs += width
        yield values.copy()


# Three pipelines with different intermediate data and output formats.

def _code(quantity, variant):
    return quantity * 2 + variant


def _notice(code):
    days, french = divmod(code, 2)
    title = b"Retours & echanges" if french else b"Returns & exchanges"
    unit = b"jours" if french else b"days"
    line = b"Delai < *%d %s*" if french else b"Window < *%d %s*"
    return title + b"\r\n\r\n " + (line % (days, unit)) + b" \r\n"


def _escape(text):
    return text.replace(b"&", b"&amp;").replace(b"<", b"&lt;").replace(b">", b"&gt;")


def _sections(text):
    title, body = text.split(b"\n\n", 1)
    return b"<h3>" + title + b"</h3><p>" + body + b"</p>"


def _gauge(code):
    level, reverse = divmod(code, 2)
    row = bytes(min(255, max(0, 16 * level - x * 255)) for x in range(16))
    return (row[::-1] if reverse else row) * 8


def _frame(image):
    border = b"\x80" * 16
    middle = (b"\x80" + image[i + 1:i + 15] + b"\x80" for i in range(16, 112, 16))
    return border + b"".join(middle) + border


def _dither(image):
    thresholds = (32, 160, 224, 96)
    return bytes(int(v < thresholds[2 * ((i // 16) % 2) + i % 2])
                 for i, v in enumerate(image))


def _pack(bits):
    return bytes(sum(bits[i + j] << (7 - j) for j in range(8))
                 for i in range(0, len(bits), 8))


def _demand(code):
    peak, late = divmod(code, 2)
    profile = (2, 2, 1, 1, 2, 3, 5, 7, 8, 9, 10, 9, 6, 7, 8, 9, 7, 6, 5, 4, 4, 3, 3, 2)
    if late:
        profile = profile[-4:] + profile[:-4]
    return bytes((peak * percent + 9) // 10 for percent in profile)


def _bridge(staff):
    return staff[:1] + bytes(max(b, min(a, c)) for a, b, c in
                             zip(staff, staff[1:], staff[2:])) + staff[-1:]


_PLANS = {
    "notice": Plan(_code, _notice, (
        lambda x: x.replace(b"\r\n", b"\n"),
        lambda x: b"\n".join(line.strip() for line in x.splitlines()),
        _escape,
        lambda x: re.sub(rb"\*([^*]+)\*", rb"<strong>\1</strong>", x),
        _sections,
        lambda x: b"<aside>" + x + b"</aside>",
    )),
    "gauge": Plan(_code, _gauge, (
        _frame,
        lambda x: x.translate(_LIGHT),
        _dither,
        _pack,
        lambda x: b"P4\n16 8\n" + x,
    )),
    "staff": Plan(_code, _demand, (
        lambda x: bytes((n * 11 + 99) // 100 for n in x),
        _bridge,
        lambda x: bytes(max(now, nxt) for now, nxt in zip(x, x[1:] + x[-1:])),
        lambda x: bytes(max(x[i:i + 4]) for i in range(0, 24, 4)),
        lambda x: b",".join(str(n).encode("ascii") for n in x),
        lambda x: b"00,04,08,12,16,20\n" + x + b"\n",
    )),
}
_LIGHT = bytes(round(255 * (i / 255) ** 0.5) for i in range(256))


def trace(name):
    width = 96
    jobs = tuple((i, width) for i in range(width))
    if name == "fanout":
        return list(range(width)) + [0], jobs, [[(width, i % 2)] for i in range(1, 13)]
    if name == "undo":
        return [12] * width + [0], jobs, [[(0, 30 + 12 * (i % 2))] for i in range(48)]
    if name == "mixed":
        common = [12 * (i + 1) for i in range(8)]
        rows = common * 12
        changes = []
        for start in (128, 148, 168):
            changes.extend(range(start, start + 20))
            changes.extend((common * 2)[:12])
    elif name == "conflict":
        rows = [12 + 17 * (i % 5) for i in range(width)]
        changes = [12 + 17 * ((i + 1) % 5) for i in range(width)]
    elif name == "switch":
        rows = [i % 17 for i in range(width)]
        changes = [100 + i % 17 for i in range(width)]
    elif name in ("cohorts", "combined"):
        rows = [(i + 1) % 17 for i in range(width)]
        changes = [(0 if (i // 17) % 2 else 100) + i % 17 for i in range(width)]
    elif name in ("revisit", "arrival"):
        base = 17 if name == "revisit" else 64
        rows = list(range(34)) + [base + i % 17 for i in range(width - 34)]
        changes = [base + (i + 1) % 17 for i in range(width)]
    else:
        raise ValueError(name)
    frames = [[(i, changes[i]), (i + 1, changes[i + 1])] for i in range(0, width, 2)]
    if name == "combined":
        frames.extend([[(0, 30 + 12 * (i % 2))] for i in range(48)])
    return rows + [0], jobs, frames


def traffic(name):
    """An additional application-specific distribution with shared switches."""
    draw = Random(37).random

    def pick(n):
        return int(draw() * n)

    def level():
        if name == "notice":
            return (7, 14, 30, 45, 60, 90)[pick(6)] if pick(5) else 1 + pick(180)
        if name == "staff":
            return 4 * (5 + pick(44))
        return pick(256)

    initial = [level() for _ in range(96)] + [0] * 6
    jobs = [(i, 96 + i // 16) for i in range(96)]
    frames = []
    for i in range(48):
        a = pick(96)
        frame = [(a, level()), ((a + 1 + pick(95)) % 96, level())]
        if i % 12 == 11:
            frame.append((96 + i // 12, 1))
        frames.append(frame)
    return initial, jobs, frames


METHODS = ("full", "delta", "late", "early", "double", "current",
           "chance", "links", "retry", "bounded")


def demonstrate(raw=False):
    writer = csv.writer(sys.stdout, lineterminator="\n")
    if raw:
        writer.writerow(["plan", "trace", "method", "phase", *asdict(Work())])
    else:
        print("Preparation calls including initial setup")
        print("plan    trace    " + "".join(f"{m:>8}" for m in METHODS))
    trials = [(name, case) for name in _PLANS for case in ("mixed", "cohorts", "traffic")]
    trials += [("notice", case) for case in
               ("fanout", "switch", "arrival", "revisit", "undo", "combined")]
    for name, case in trials:
        inputs = traffic(name) if case == "traffic" else trace(case)
        counts = []
        for method in METHODS:
            work = Work()
            result = outputs(_PLANS[name], *inputs, method, work=work)
            answers = [next(result)]
            setup = asdict(work)
            answers.extend(result)
            if method == "full":
                expected = answers
            elif answers != expected:
                raise AssertionError((name, case, method))
            if raw:
                writer.writerow([name, case, method, "initial", *setup.values()])
                writer.writerow([name, case, method, "total", *asdict(work).values()])
            else:
                counts.append(work.prepares)
        if not raw:
            print(f"{name:7} {case:9}" + "".join(f"{count:8}" for count in counts))


if __name__ == "__main__":
    demonstrate("--csv" in sys.argv)
