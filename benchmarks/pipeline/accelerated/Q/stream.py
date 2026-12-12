"""Cache telemetry from busy edge nodes and a staggered branch dashboard."""
from json.encoder import encode_basestring_ascii
from operator import itemgetter
from random import Random


_FIELDS = ("cache_capacity_bytes", "cache_resident_bytes", "errors_per_s", "hits_per_s",
           "latency_p50_us", "latency_p95_us", "latency_p99_us", "requests_per_s")
_STATES = ("healthy", "warming", "degraded")


def _keys(names):
    ordered = tuple(sorted(names))
    take = None
    if names != ordered:
        position = {key: i for i, key in enumerate(names)}
        take = itemgetter(*(position[key] for key in ordered))
    # Escape for JSON first, then quote literal percent signs in the layout.
    keys = tuple(b"[" + encode_basestring_ascii(key).replace("%", "%%").encode("ascii") + b","
                 for key in ordered)
    return keys, take


class CounterWriter:
    """An integer-only report in one bytes formatting operation."""

    def __init__(self, names):
        keys, self.take = _keys(names)
        self.layout = b"[" + b",".join(k + b"%d]" for k in keys) + b"]\n"

    def encode(self, values):
        return self.layout % (self.take(values) if self.take else values)


def _patterns(keys, start):
    # Absorb the JSON separators into each group so a single join finishes the reply.
    prefix = b"[" if start == 0 else b","
    suffix = b"]\n" if start + 9 == len(keys) else b""

    def pattern(tokens):
        fields = zip(keys[start:start + 9], tokens + (b"%b",))
        return prefix + b",".join(key + token + b"]" for key, token in fields) + suffix

    live = pattern((b"%d",) * 8)
    idle = pattern((b"%d",) * 4 + (b"null",) * 3 + (b"%d",))
    missing = pattern((b"%d",) + (b"null",) * 7)
    return live, idle, missing


class DashboardWriter:
    """Remember one snapshot and reuse each unchanged node's JSON fragment."""

    def __init__(self, names):
        keys, self.take = _keys(names)
        self.patterns = [_patterns(keys, i) for i in range(0, len(keys), 9)]
        self.records = [None] * len(self.patterns)
        self.parts = [None] * len(self.patterns)
        self.previous = self.reply = None

    def encode(self, values):
        if values == self.previous:
            return self.reply
        ordered = self.take(values) if self.take else values
        for j, patterns in enumerate(self.patterns):
            i = 9 * j
            row = ordered[i:i + 9]
            if row == self.records[j]:
                continue
            status = encode_basestring_ascii(row[8]).encode("ascii")
            if row[1] is None:
                part = patterns[2] % (row[0], status)
            elif row[4] is None:
                part = patterns[1] % (row[:4] + (row[7], status))
            else:
                part = patterns[0] % (row[:8] + (status,))
            self.records[j] = row
            self.parts[j] = part
        self.previous = values
        self.reply = b"".join(self.parts)
        return self.reply


def _sample(draw, capacity, used, requests, incident):
    """Simulate a one-second window using a five-point latency histogram."""
    cold = 2 * used < capacity
    hit_percent = 25 + draw(25) if cold else 82 + draw(15)
    hits = requests * hit_percent // 100
    misses = requests - hits
    errors = min(misses, (requests + 19) // 20) if incident else draw(1 + requests // 500)
    successful = requests - errors
    slow = (misses - errors) // 6
    factor = 3 if incident else 1
    # Cumulative counts up to each observed duration, in microseconds.
    histogram = ((hits * 9 // 10, 80 + draw(200)), (hits, 400 + draw(900)),
                 (successful - slow, factor * (3000 + draw(6000))),
                 (successful, factor * (15000 + draw(15000))),
                 (requests, 120000 + draw(30000)))

    def percentile(p):
        rank = (p * requests + 99) // 100
        return next(us for total, us in histogram if total >= rank)

    p50, p95, p99 = percentile(50), percentile(95), percentile(99)
    state = 2 if 100 * errors > requests or p99 > 80000 else int(cold)
    return capacity, used, errors, hits, p50, p95, p99, requests, state


def _stream(draw, dashboard):
    count = 12 if dashboard else 24
    fields = _FIELDS + ("status" if dashboard else "status_code",)
    pool = "branch" if dashboard else "edge"
    names = tuple(f"{pool}/{i:02d}/{key}" for i in range(count) for key in fields)
    capacities = [(64 if dashboard else 512) * 2**20 * (1 + i % 3) for i in range(count)]
    resident = [size * (70 + draw(24)) // 100 for size in capacities]
    records = [None] * count
    frames = []
    for tick in range(120):
        # The branch dashboard polls each second. Every two seconds a different
        # pair reports its most recent complete window.
        if dashboard and tick:
            pair = (tick // 2 - 1) % 6
            nodes = () if tick % 2 else (2 * pair, 2 * pair + 1)
        else:
            nodes = range(count)
        for i in nodes:
            size = capacities[i]
            if dashboard and i in (2, 3) and 28 <= tick < 52:
                records[i] = (size,) + (None,) * 7 + ("unknown",)
                continue
            if dashboard:
                purge = i in (8, 9) and 42 <= tick < 54
            else:
                purge = i in (6, 7) and tick == 79
            if purge:
                resident[i] = size // 8
            elif resident[i] < size * 3 // 4:
                resident[i] += size // (5 if dashboard else 16)
            else:
                resident[i] = min(size, resident[i] + (draw(513) - 256) * 1024)
            if dashboard and i == 6 and 20 <= tick < 90:
                records[i] = (size, resident[i], 0, 0, None, None, None, 0, "idle")
                continue
            if dashboard:
                rate = 1 + draw(160)
                incident = i == 4 and 24 <= tick < 60
            else:
                rate = 1400 + draw(5400) + 250 * ((tick // 15) % 4)
                incident = i % 3 == 0 and 40 <= tick < 55
            row = _sample(draw, size, resident[i], rate, incident)
            records[i] = row[:-1] + (_STATES[row[-1]],) if dashboard else row
        frames.append(tuple(x for row in records for x in row))
    return names, frames, DashboardWriter if dashboard else CounterWriter


def cases(seed: int):
    random = Random(seed).random

    def draw(limit):
        return int(random() * limit)

    return {"edge-scrapes": _stream(draw, False), "branch-dashboard": _stream(draw, True)}
