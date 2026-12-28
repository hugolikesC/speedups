"""Compare periodic replay schedules on ordered maintenance calendars."""

from dataclasses import dataclass


@dataclass
class Work:
    runs: int = 0
    plans: int = 0
    calls: int = 0
    tests: int = 0
    marks: int = 0
    extra: int = 0
    lookups: int = 0
    entries: int = 0
    matches: int = 0
    halves: int = 0
    jumps: int = 0
    writes: int = 0
    tile_bytes: int = 0
    replay_bytes: int = 0


def windows(n, split):
    """Yield checkpoint position, contiguous test interval and optional last test."""
    h = n // 9
    end = h // 2 if split else h
    a = 0
    while a < end:
        stop = min(end, 2 * a + 1)
        extra = 0
        if not split and stop < 2 * a + 1 and n >= 10 * (a + 1) - 1:
            extra = 2 * a + 1
        yield a, a + 1, stop, extra
        a = stop
    if split:
        a = max(1 << (h.bit_length() - 1), (n + 1) // 10) - 1
        k = (n - a) // 9
        yield a, a + k // 2 + 1, a + k, 0


def replay(out, offset, copies, period, w):
    """Same 4 KiB, eight-copy and write-amortization guards for all searches."""
    width = len(out) - offset
    if width:
        size = min(4096 // width, copies // 8)
        if not size:
            return False
        whole, tail = divmod(copies, size)
        writes = whole + bool(tail)
        if writes * 4 > copies * period:
            return False
        tile = out[offset:]
        tile *= size
        for _ in range(whole):
            out.extend(tile)
        if tail:
            out.extend(memoryview(tile)[:tail * width])
        w.writes += writes
        w.tile_bytes += len(tile)
        w.replay_bytes += width * copies
    return True


def compute(step, state, runs, total, mode):
    out = bytearray()
    w = Work()

    def advance(count):
        nonlocal state, total
        for _ in range(count):
            state, delta, piece = step(state, action)
            total += delta
            out.extend(piece)
        w.calls += count

    split = mode in ("split", "retry")

    def discover(n):
        i = 0
        w.plans += 1
        if mode == "calendar":
            # Domain-specific control. The countdown becomes cyclic when
            # it first lies in [1, interval]. Its other clock has period 7.
            interval = action[0]
            warm = max(0, state[1] - interval)
            period = interval if interval % 7 == 0 else 7 * interval
            if warm + 9 * period > n:
                return 0, None
            advance(warm)
            old = (warm, total, len(out))
            w.marks += 1
            advance(period)
            return warm + period, old
        if mode == "table":
            seen = {}
            # Up to 512 stored states, with one final lookup after filling.
            cap = min(n // 9, 512)
            for j in range(cap + 1):
                old = seen.get(state)
                w.lookups += 1
                if old is not None:
                    return j, old
                if j == cap:
                    return j, None
                seen[state] = (j, total, len(out))
                w.entries += 1
                advance(1)
        for a, low, high, extra in windows(n, split):
            advance(a - i)
            mark = state
            old = (a, total, len(out))
            w.marks += 1
            advance(low - 1 - a)
            for i in range(low, high + 1):
                advance(1)
                w.tests += 1
                if state == mark:
                    return i, old
            if extra:
                advance(extra - i)
                i = extra
                w.extra += 1
                w.tests += 1
                if state == mark:
                    return i, old
        return i, None

    for action, n in runs:
        w.runs += 1
        if mode != "direct" and n >= 64:
            limit = w.tests + n // 9
            used, old = discover(n)
            n -= used
            if old is not None:
                w.matches += 1
                a, prior, offset = old
                period = used - a
                copies = n // period
                accepted = replay(out, offset, copies, period, w)
                # A late match can span two cycles, overflowing the tile.
                # Try one smaller block only after rejection, with spare budget.
                if (not accepted and mode == "retry" and w.tests < limit
                        and period % 2 == 0 and (len(out) - offset) % 2 == 0):
                    mark, prior, offset = state, total, len(out)
                    period //= 2
                    advance(period)
                    n -= period
                    w.marks += 1
                    w.tests += 1
                    w.halves += 1
                    if state == mark:
                        w.matches += 1
                        copies = n // period
                        accepted = replay(out, offset, copies, period, w)
                    del mark
                if accepted:
                    total += copies * (total - prior)
                    n -= period * copies
                    w.jumps += 1
        advance(n)
    return (state, total, bytes(out)), w


def calendar(state, action):
    """Charge daily operation and inspections, log ordered exceptions."""
    weekday, left = state
    interval, header = action
    weekend = weekday >= 5
    due = left == 1
    piece = header + (b"S" if weekend else b"") + (b"I!" if due else b"")
    cost = (2 if weekend else -1) + 13 * due
    return ((weekday + 1) % 7, interval if due else left - 1), cost, piece


def fixtures():
    for label, gap, left, header in (
        ("weekly", 7, 7, b""),
        ("inspection", 31, 31, b""),
        ("delayed", 31, 400, b""),
        ("middle", 19, 19, b""),
        ("slow", 73, 73, b""),
        ("countdown", 31, 8192, b""),
        ("wide", 19, 19, b"daily-log-line: "),
        ("wide-miss", 34, 34, b"maintenance journal: "),
    ):
        yield label, (3, left), (((gap, header), 4096),)
    yield "mixed", (0, 31), (((31, b""), 4096), ((3, b"-"), 0),
                             ((7, b":"), 79), ((19, b""), 3111))
    yield "short", (0, 1), (((11, b""), 1), ((7, b""), 3)) * 128


def verify(step, state, runs, initial, target=None):
    expected, base = compute(step, state, iter(runs), initial, "direct")
    rows = {"direct": base}
    assert base.calls == sum(n for _, n in runs)
    saved = []
    modes = ("reference", "table", "split", "retry")
    if step is calendar:
        modes += ("calendar",)
    for mode in modes:
        calls = produced = 0

        def observed(s, action):
            nonlocal calls, produced
            answer = step(s, action)
            calls += 1
            produced += len(answer[2])
            return answer

        result, w = compute(observed, state, iter(runs), initial, mode)
        assert result == expected and type(result[2]) is bytes
        assert w.calls == calls <= base.calls
        assert produced + w.replay_bytes == len(expected[2])
        assert w.tile_bytes * 8 <= w.replay_bytes
        assert w.writes * 4 <= base.calls - w.calls
        assert w.tests * 8 <= base.calls
        if mode in ("split", "retry"):
            assert 9 * w.tests <= base.calls
            if len(runs) == 1 and w.jumps:
                assert 81 * w.calls < 25 * base.calls
        saved.append(result)
        rows[mode] = w
    if target is not None:
        result, work = target(step, state, iter(runs), initial)
        assert result == expected
        for field, value in vars(work).items():
            assert getattr(rows["reference"], field) == value, field
        saved.append(result)
    return expected, rows, saved


def orbit(state, action):
    pre, period = action
    nxt = state + 1 if state + 1 < pre + period else pre
    return nxt, state % 5 - 3, bytes([state % 251]) * (state % 3)


def main(target=None):
    fields = tuple(Work.__annotations__)
    print("case mode bytes", *fields)
    held = []
    for label, state, runs in fixtures():
        expected, rows, saved = verify(calendar, state, runs, -57, target)
        held.append((expected, saved))
        for mode, work in rows.items():
            print(label, mode, len(expected[2]), *(getattr(work, f) for f in fields))

    checks = 0
    totals = {name: [0, 0, 0, 0] for name in ("direct", "reference", "table", "retry")}
    for n in (0, 1, 63, 64, 71, 79, 81, 127, 144, 191, 255, 317):
        for pre in range(17):
            for period in range(1, 22):
                runs = (((pre, period), n),)
                _, rows, _ = verify(orbit, 0, runs, 31, target)
                for name, total in totals.items():
                    w = rows[name]
                    total[0] += w.calls
                    total[1] += w.tests
                    total[2] += w.lookups
                    total[3] += w.jumps
                if n >= 64:
                    a, _, top, _ = tuple(windows(n, True))[-1]
                    if pre <= a and period <= top - a:
                        assert rows["split"].matches == 1
                    assert rows["split"].matches >= rows["reference"].matches
                checks += 1
    assert all(answer == snapshot for snapshot, group in held for answer in group)
    print("orbit mode calls tests lookups jumps")
    for name, total in totals.items():
        print("orbit", name, *total)
    print(checks, "orbit cases and", len(held), "calendar cases passed")


if __name__ == "__main__":
    main()
