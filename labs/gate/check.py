"""Boundary checks, callback accounting and deterministic timing experiments."""
from decimal import Decimal
from itertools import product

from gate import DEFER, Selector, guarded
from workloads import (SIZE, STEPS, already_ordered, dates, jump, no_hyphen,
                       one_band, ordered, stream)


def boundaries():
    for text, want in [
        ("", ()), ("off-site", ()), ("x2026-03-01 2026-09-10_", ()),
        ("2026‑03‑09", ()), ("２０２６-０３-０９", ()),
        ("2026-02-30 + 2026-05-20", ("2026-02-30", "2026-05-20")),
    ]:
        assert guarded(dates, no_hyphen, [text]) == [want]
    for n in range(7):
        for row in product((-4, 0, 11), repeat=n):
            want = tuple(v for v in (-4, 0, 11) for _ in range(row.count(v)))
            assert guarded(ordered, already_ordered, [row]) == [want]
    for a in range(256):
        for b in range(256):
            frame = bytes((a, b))
            hit = one_band(frame)
            got = jump(frame) if hit is DEFER else hit
            assert got is (abs(a - b) >= 32)
    assert guarded(jump, one_band, [b"", b"x", b"\x1f\x20", b"\xff\xfe\x00"]) == [
        False, False, False, True]
    print("Guard boundaries passed, including every byte pair and 1093 short traces")


class Opaque:
    def __bool__(self):
        raise AssertionError("truth test on an answer")

    def __eq__(self, other):
        raise AssertionError("equality test on an answer")


def paths():
    values = [None, False, 0, "", (), Opaque()]
    rows = [[i] for i in range(241)]
    for hint in (None, {None: 1}, {None: 1000000}):
        for width in (1, 2, 7, 32, 55, 241):
            for stop, error in ((-1, None), (0, KeyError), (17, StopIteration), (239, ValueError)):
                marker = error("stop") if error else None
                pos, waiting, checked = 0, False, 0

                def visit(row, is_guard):
                    nonlocal pos, waiting, checked
                    assert row is rows[pos] and row == [pos]
                    if is_guard:
                        assert not waiting
                        checked += 1
                        if pos % 5 == 0:
                            waiting = True
                            return DEFER
                    if pos == stop:
                        raise marker
                    answer = values[pos % len(values)]
                    pos += 1
                    waiting = False
                    return answer

                s = Selector(lambda r: visit(r, False), lambda r: visit(r, True), hints=hint)
                results = []
                try:
                    for i in range(0, len(rows), width):
                        assert s.batch([]) == []
                        results.extend(s.batch(rows[i:i+width]))
                except BaseException as exc:
                    assert exc is marker and pos == stop
                else:
                    assert not marker and not waiting and pos == len(results) == len(rows)
                    assert all(v is values[i % len(values)] for i, v in enumerate(results))
                    assert s.stats()[:2] == (pos, checked)
    print("72 one-pass and exception checks passed")


def policy():
    # The clock counts hypothetical work. There is no timing assertion on a CPU.
    now = 0

    def full(item):
        nonlocal now
        i, cost = item
        now += cost
        return i

    def guard(item):
        nonlocal now
        now += 5
        return DEFER if item[0] % 4 == 0 else item[0]

    s = Selector(full, guard, clock=lambda: now, seed=17)
    # One miss per four always costs 100. Successful items cost either 1 or
    # 60 if run directly. Both contexts have the same guarded cost and hit rate.
    for phase in range(2):
        for context in (0, 1):
            fast = context == phase
            before = s.stats(context)[1]
            for r in range(96):
                base = (phase*192 + context*96 + r)*32
                ids = list(range(base, base+32))
                batch = [(i, 100 if i % 4 == 0 else 1 if fast else 60) for i in ids]
                assert s.batch(batch, context) == ids
            count = s.stats(context)[1] - before
            print("Simulated phase", phase, "context", context, "guard attempts", count, "/ 3072")
            assert (count < 1024) if fast else (count > 2048)

    # Even a huge overestimate cannot keep the initial decision indefinitely.
    trial = Selector(full, guard, hints={None: 10**6}, clock=lambda: now)
    for i in range(8):
        start = 100001 + 128 * i
        ids = list(range(start, start + 128, 4))
        assert trial.batch([(j, 1) for j in ids]) == ids
        if i == 6:
            assert trial.stats() == (224, 224, 0)
    assert trial.stats() == (256, 228, 1)

    # A failed second singleton must not carry its old partner into a later call.
    def ok_or_fail(x):
        if x == 2:
            raise ArithmeticError
        return x

    pair = Selector(ok_or_fail, ok_or_fail)
    assert pair.batch([1]) == [1]
    try:
        pair.batch([2])
    except ArithmeticError:
        pass
    else:
        raise AssertionError("lost callback error")
    assert pair.batch([3]) == [3] and pair.stats()[2] == 0
    assert pair.batch([4, 5]) == [4, 5] and pair.stats()[2] == 1
    hint = Selector(abs, lambda x: DEFER, hints={None: Decimal(10)})
    assert hint.batch([-1]) == [1]
    for v in (0, -1, float("nan"), float("inf")):
        try:
            Selector(abs, abs, hints={None: v})
        except ValueError:
            continue
        raise AssertionError("invalid hint accepted")

    # The two benchmark guards defer on the same positions despite different work.
    for seed in range(13749, 13756):
        notes = stream("notices", seed, 0)
        ticks = stream("ticks", seed, 10000)
        for (_, a, _), (_, b, _) in zip(notes, ticks, strict=True):
            mask = [no_hyphen(x) is DEFER for x in a]
            assert sum(mask) == 2 and mask == [already_ordered(x) is DEFER for x in b]
    print("Identical notice and trace decisions on", 7 * SIZE * STEPS, "positions")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions for verification")
    boundaries()
    paths()
    policy()
