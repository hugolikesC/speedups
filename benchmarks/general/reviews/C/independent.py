"""One-shot recurrence checks and a competing frame-selection planner."""

from math import gcd, lcm
from random import Random
import sys


def _walk(step, state, n, output):
    q, x, y, z = state
    for _ in range(n):
        q, d, w, a, piece = step(q)
        z += x*w + a
        x += d
        y += w
        output.extend(piece)
    return q, x, y, z


def direct(step, state, n):
    out = bytearray()
    end = _walk(step, state, n, out)
    return end, bytes(out)


def _expand(tile, k, take, work, prefix=b""):
    """Materialize k copies and a partial copy using bounded join metadata."""
    width = len(tile)
    if not width:
        return bytes(prefix)
    if not take and not prefix:
        if k == 1:
            return bytes(tile)
        work["scratch"] = width
        return bytes(tile) * k
    tile *= (k + 7) // 8
    work["scratch"] = len(tile) - width
    full, rest = divmod(k*width + take, len(tile))
    pieces = [tile] * full
    if prefix:
        pieces.insert(0, prefix)
    if rest:
        pieces.append(memoryview(tile)[:rest])
    work["parts"] = len(pieces)
    return b"".join(pieces)


def advance(step, state, n, hint=None, *, retry=True, report=None):
    """Verify a proposed period at the origin and optionally one block later."""
    if report is not None:
        report.clear()
    q0, x0, y0, z0 = state
    kind = type(q0)
    if n < 8 or (hint is not None and (type(hint) is not int or not 0 < hint <= n // 2)):
        return direct(step, state, n)
    if kind is not int and kind is not bytes and kind is not str:
        return direct(step, state, n)

    work = {} if report is None else report
    prefix = b""
    tile = bytearray()
    if hint is None:
        # Competing method. Observe every return up to a fixed search cap.
        q, x, y, z = state
        for p in range(1, min(n // 2, 1024) + 1):
            q, d, w, a, piece = step(q)
            z += x*w + a
            x += d
            y += w
            tile.extend(piece)
            if type(q) is kind and q == q0:
                break
        else:
            work["probes"] = p
            end = _walk(step, (q, x, y, z), n - p, tile)
            return end, bytes(tile)
        work["probes"] = p
        k, r = divmod(n, p)
        partial = bytearray()
        saved = _walk(step, state, r, partial)
        work["saved"] = 1
        take = len(partial)
    else:
        # Keep the prospective remainder, then check the end of the block.
        k, r = divmod(n, hint)
        for attempt in (1, 2):
            saved = _walk(step, state, r, tile)
            take = len(tile)
            q, x, y, z = _walk(step, saved, hint - r, tile)
            work.update(probes=attempt, saved=attempt)
            if type(q) is kind and q == q0:
                break
            if attempt == 1 and retry and k >= 4 and type(q) is kind:
                # A startup phase may have ended inside this first block.
                prefix, tile = tile, bytearray()
                state = (q, x, y, z)
                q0, x0, y0, z0 = state
                k -= 1
                continue
            end = _walk(step, (q, x, y, z), n - attempt*hint, tile)
            if prefix:
                work["parts"] = 2
                return end, b"".join((prefix, tile))
            return end, bytes(tile)

    work["hit"] = 1
    last, xr, yr, zr = saved
    dx, dy = x - x0, y - y0
    score = zr + k*(z - z0) + dx*dy*(k*(k-1)//2) + k*dx*(yr - y0)
    return (last, xr + k*dx, yr + k*dy, score), _expand(tile, k, take, work, prefix)


def rule(rate, base, lanes):
    """Emit one byte per frame. Zero skips, 255 calibrates, 1 to 254 select lanes."""
    tags = tuple(bytes([i]) for i in range(lanes + 1))

    def step(q):
        if q < 0:  # Discard calibration frames, then begin the cadence.
            return q + 1, 1, 0, 0, b"\xff"
        lane, phase = divmod(q, base)
        keep, phase = divmod(phase + rate, base)
        return ((lane + 1) % lanes)*base + phase, 1, keep, 0, tags[keep*(lane + 1)]

    return step


def sparse(config, state, n, work):
    """Application-specific baseline. Visit only selected positions in a tile."""
    work.clear()
    rate, base, lanes = config
    q, x, y, z = state
    lead = min(n, max(-q, 0))
    prefix = b"\xff" * lead
    q, x, n = q + lead, x + lead, n - lead
    if not n:
        work.update(events=0, writes=0)
        return (q, x, y, z), prefix
    lane, phase = divmod(q, base)
    width = min(n, lcm(base // gcd(rate, base), lanes))
    k, r = divmod(n, width)
    selections = (phase + rate*width) // base
    tail = (phase + rate*r) // base
    tile = bytearray(width)
    offsets = tail_offsets = 0
    for j in range(1, selections + 1):
        i = (j*base - phase - 1) // rate
        tile[i] = (lane + i) % lanes + 1
        offsets += i
        if i < r:
            tail_offsets += i
    work.update(events=selections, writes=lead + width + selections)
    end = ((lane + n) % lanes)*base + (phase + rate*n) % base
    score = (z + k*(x*selections + offsets) + width*selections*(k*(k-1)//2)
             + (x + k*width)*tail + tail_offsets)
    return (end, x+n, y+k*selections+tail, score), _expand(tile, k, r, work, prefix)


class Count:
    __hash__ = None

    def __init__(self, step):
        self.step = step
        self.calls = self.writes = 0

    def __call__(self, q):
        row = self.step(q)
        self.calls += 1
        self.writes += len(row[-1])
        return row


def demonstrate(indexed=None):
    cases = (
        ("thin", 31991, (7, 251, 1), 9451),
        ("busy", 47383, (61, 127, 1), 3215),
        ("lanes", 76991, (2, 11, 3), 2249),
        ("cold", 95621, (3, 17, 1), 2057),
        ("ramp", 97987, (3, 17, 1), 2057),
        ("long", 92173, (3, 113, 17), 509),
        ("dense", 55717, (7, 7, 5), 1311),
        ("tiny", 6079, (7, 251, 1), 7),
    )
    saved = []
    print("case method frames calls events probes keys saves writes join_parts tags reductions")
    for name, seed, config, n in cases:
        rate, base, lanes = config
        rng = Random(seed)
        q = {"cold": -1, "ramp": -40}.get(name, rng.randrange(base*lanes))
        start = q, rng.randrange(1000), 13, -17
        methods = ["direct", "anchor", "phase", "once", "joint", "events"]
        if indexed is not None:
            methods[1:1] = ["indexed", "wide"]
        for method in methods:
            work = {}
            if method == "events":
                result = sparse(config, start, n, work)
                calls, writes = 0, work["writes"]
            else:
                meter = Count(rule(*config))
                if method == "direct":
                    result = direct(meter, start, n)
                    expected = result[0], bytes(bytearray(result[1]))
                elif method in ("indexed", "wide"):
                    limit = 64 if method == "indexed" else 1024
                    result = indexed(meter, start, n, budget=limit, report=work)
                else:
                    hint = None
                    if method in ("phase", "once", "joint"):
                        hint = base // gcd(rate, base)
                        if method != "phase":
                            hint = lcm(hint, lanes)
                    result = advance(meter, start, n, hint, retry=(method != "once"), report=work)
                calls, writes = meter.calls, meter.writes

            assert type(result) is type(result[0]) is tuple
            assert result == expected and type(result[1]) is bytes
            assert all(type(v) is int for v in result[0])
            assert work.get("parts", 0) <= 10
            saved.append((result, expected))
            print(name, method, n, calls, work.get("events", 0),
                  work.get("lookups", work.get("probes", 0)), work.get("entries", 0),
                  work.get("snapshots", work.get("saved", 0)),
                  writes + work.get("scratch", 0) + len(result[1]), work.get("parts", 0),
                  0 if method == "events" else lanes + 1,
                  {"phase": 1, "once": 2, "joint": 2, "events": 2}.get(method, 0))
    assert all(result == expected for result, expected in saved)


def check():
    # Just over one period, a final partial copy must still be emitted.
    for phase in range(2):
        got = sparse((1, 2, 1), (phase, 0, 0, 0), 3, {})
        assert got == (((1, 3, 1, 1), b"\0\1\0"), ((0, 3, 2, 2), b"\1\0\1"))[phase]
    for size in range(2, 18):
        for n in (0, size - 1, size, size + 1, 2*size - 1, 2*size):
            config = (size - 1, size, 1)
            start = (1, 3, 5, -11)
            assert sparse(config, start, n, {}) == direct(rule(*config), start, n)

    for seed in (19333, 87869):
        rng = Random(seed)
        for _ in range(100):
            base = rng.randrange(1, 70)
            rate, lanes = rng.randrange(1, base + 1), rng.randrange(1, 8)
            config = rate, base, lanes
            q = -rng.randrange(1, 36) if rng.randrange(4) == 0 else rng.randrange(base*lanes)
            state = q, rng.randrange(-10, 30), -1, 41
            step = rule(*config)
            n = rng.randrange(600)
            expected = direct(step, state, n)
            assert expected == sparse(config, state, n, {})
            for hint in (None, base // gcd(base, rate), lcm(base // gcd(base, rate), lanes), rng.randrange(80)):
                assert advance(step, state, n, hint) == expected

            # Arbitrary signed shifts and variable output, including empty pieces.
            period = rng.randrange(1, 40)
            rows = [((i+1) % period, rng.randrange(-10, 11), rng.randrange(-8, 9),
                     rng.randrange(-99, 100), rng.randbytes(rng.randrange(7)))
                    for i in range(period)]
            start = rng.randrange(period), 7, -5, 11
            expected = direct(rows.__getitem__, start, n)
            for hint in (None, period, 2*period, period+1, 0, 1.5):
                assert advance(rows.__getitem__, start, n, hint) == expected

    # A short startup can precede a completely silent period.
    def silent(q):
        return 1, -2, 3, 5, b"H" if q == 0 else b""

    n = 10**21 + 1
    meter = Count(silent)
    assert advance(meter, (0, 7, -4, 20), n, 1) == (
        (1, 7-2*n, -4+3*n, 20 + 26*n - 3*n*(n-1)), b"H")
    assert meter.calls == 2

    def changed(q):
        return True, 1, 0, int(type(q) is bool), b"."

    for hint in (None, 1):
        answer = advance(changed, (1, 0, 0, 0), 16, hint)
        assert answer[0][0] is True and answer[0][3] == 15


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    original = None
    if len(sys.argv) == 2:
        sys.path.insert(0, sys.argv[1])
        from experiment import jump as original
    check()
    demonstrate(original)
