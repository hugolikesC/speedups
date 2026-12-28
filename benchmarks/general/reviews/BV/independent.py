"""Independent transducer baselines and an optional exact periodic front end.

Run alone for scalar differential checks. Supply the directory containing
the reviewed experiment.py as the first argument to include its jump method.
"""

from dataclasses import dataclass
from functools import lru_cache
from random import Random
import sys


def scalar(data, step, initial):
    state, total = initial, 0
    parts = bytearray()
    for action in data:
        state, delta, fragment = step(state, action)
        parts.extend(fragment)
        total += delta
    return state, total, bytes(parts)


def memo(data, step, initial):
    # Independent competitor: reuse individual edges, even far apart.
    edge = lru_cache(256)(step)
    result = scalar(data, edge, initial)
    info = edge.cache_info()
    edge.cache_clear()
    return result, info


@dataclass
class Front:
    search: int = 0
    verified_width: int = 0
    period: int = 0
    probes: int = 0
    installs: int = 0
    jump: int = 0
    scratch: int = 0
    writes: int = 0
    replay: int = 0
    fallback: bool = False


def _period(data, cost):
    n = len(data)
    if n < 80:
        return 0
    v = memoryview(data)
    stop = min(2048, n // 2) + 16
    cost.search = stop - 1
    p = data.find(v[:16], 1, stop)
    if p < 0:
        return 0
    # find proved the first 16 equalities. Reject trailing defects cheaply.
    cost.verified_width = 16
    if not data.startswith(v[n - p - 16:n - p], n - 16):
        return 0
    cost.verified_width += n - p - 32
    if not data.startswith(v[16:n - p - 16], p + 16):
        return 0
    return p


def periodic(data, step, initial, fallback=scalar):
    """Sample controls on the verified input period, independent of alignment."""
    cost = Front()
    p = cost.period = _period(data, cost)
    if not p:
        cost.fallback = True
        return fallback(data, step, initial), cost

    state, total, pos = initial, 0, 0
    buf, view = bytearray(), memoryview(data)
    n = len(data)
    # One Brent-style anchor. Every tested span is a multiple of p.
    anchor, begin, base, offset = state, 0, 0, 0
    cost.installs = 1
    span, limit = p, (2048 // p) * p
    while pos + p <= n:
        for action in view[pos:pos + p]:
            state, delta, raw = step(state, action)
            total += delta
            buf.extend(raw)
        pos += p
        cost.probes += 1
        if state == anchor:
            cycle = pos - begin
            copies = (n - pos) // cycle
            cost.jump = copies * cycle
            total += copies * (total - base)
            pos += cost.jump
            if copies and offset < len(buf):
                piece = buf[offset:]
                cost.scratch = len(piece)
                cost.replay = len(piece) * copies
                group = min(copies, 2048 // cycle)
                if group > 1:
                    piece = piece * group
                    cost.scratch += len(piece)
                whole, tail = divmod(copies, group)
                for _ in range(whole):
                    buf.extend(piece)
                if tail:
                    buf.extend(memoryview(piece)[:tail * (len(piece) // group)])
                cost.writes = whole + bool(tail)
            break
        if pos - begin == span:
            if span == limit:
                break
            anchor, begin, base, offset = state, pos, total, len(buf)
            cost.installs += 1
            span = min(limit, 2 * span)

    for action in view[pos:]:
        state, delta, raw = step(state, action)
        total += delta
        buf.extend(raw)
    return (state, total, bytes(buf)), cost


def stick(state, value):
    """Debounce a joystick axis. Emit mode changes and integrate movement."""
    if value < 48:
        mode = -1
    elif value >= 208:
        mode = 1
    elif 96 <= value <= 160:
        mode = 0
    else:
        mode = state
    event = bytes((mode + 1, value)) if mode != state else b""
    return mode, mode, event


def _lap(n):
    # A control cycle independent of the input period.
    def tick(state, value):
        delta = (state - value) * (1 << 72)
        raw = bytes((value, state % 256)) if state % 3 else b""
        return (state + 1) % n, delta, raw
    return tick


def examples():
    n = 32768
    # All packets have a neutral first and last frame. Interiors differ.
    packet = bytes([128, 8, 60, 80, 128, 229, 179, 128,
                    45, 77, 110, 128, 230, 183, 128, 128])
    word = b"".join(packet[:1] + bytes([i]) + packet[2:] for i in (8, 36, 216, 235))
    pattern = word * (n // len(word))
    yield "hold", b"\xe8" * n, stick, 0
    sweep = bytes(range(256)) + bytes(reversed(range(256)))
    yield "sweep", sweep * 64, stick, 0
    yield "packets", pattern, stick, 0
    yield "odd", (packet + b"\x80") * 1927, stick, 0
    for k in (1, 17):
        bad = bytearray(pattern)
        bad[-k] = 5
        yield "fault-" + str(k), bytes(bad), stick, 0
    rng = Random(1)
    yield "mixed", bytes(int(rng.random() * 256) for _ in range(n)), stick, 0
    for length in (137, 257, 2049):
        yield "phase-" + str(length), b"\x05" * n, _lap(length), 0


def _compare(data, step, start, jump=None, name=None):
    oracle = scalar(data, step, start)
    cached, info = memo(data, step, start)
    assert cached == oracle and info.misses + info.hits == len(data)
    calls = 0

    def counted(state, action):
        nonlocal calls
        calls += 1
        return step(state, action)

    fallback = scalar
    original = oracle
    if jump:
        original, w = jump(data, counted, start)
        assert original == oracle and w.calls == calls
        assert w.trial_bytes * 4 <= calls
        assert w.extension_bytes <= 3 * (len(data) - calls)

        def fallback(raw, transition, initial):
            return jump(raw, transition, initial)[0]

    calls = 0
    result, c = periodic(data, counted, start, fallback)
    assert result == oracle and tuple(map(type, result)) == (int, int, bytes)
    assert c.probes * c.period < 6144 and c.installs <= 12
    assert c.scratch <= 2 * c.replay <= 2 * len(result[2])
    if not c.fallback:
        assert calls + c.jump == len(data)
    else:
        assert calls == (w.calls if jump else len(data))

    if name:
        print(name, "N output LRU-misses hits evicts", len(data), len(result[2]),
              info.misses, info.hits, info.misses - info.currsize)
        if jump:
            print("  original", vars(w))
        print("  front calls", calls, vars(c))
    return oracle, result, cached, original


def _main(jump):
    saved = [_compare(data, step, s, jump, name)
             for name, data, step, s in examples()]
    for p in (1, 3, 15, 16, 17, 31, 64, 127, 2047, 2048, 2049):
        # One marker per word forces the first candidate to be exactly p.
        word = b"\xff" + bytes((i * 37) % 255 for i in range(1, p))
        for cycles in (2, 7, 83):
            data = (word * cycles + word[:p // 2])[:12500]
            assert _period(data, Front()) == (p if len(data) >= 80 and p <= 2048 else 0)
            for end in (0, 1, 17, len(data) // 2):
                trial = bytearray(data)
                if 0 < end <= len(trial):
                    trial[-end] ^= 1
                _compare(bytes(trial), _lap(7), 3, jump)
    for n in (0, 1, 15, 16, 79, 80, 81, 255, 256, 257, 4097):
        for cycle in (1, 3, 256, 257):
            _compare(b"\x00" * n, _lap(cycle), 0, jump)
    hidden = (bytes(range(16)) * 2 + bytes(range(16, 32))) * 100
    assert _period(hidden, Front()) == 0
    _compare(hidden, stick, 1, jump)
    assert all(a == b == c == d for a, b, c, d in saved)
    print("OK: 10 examples and 177 boundary checks, including saved replies")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.path.insert(0, sys.argv[1])
        from experiment import jump
        _main(jump)
    else:
        _main(None)
