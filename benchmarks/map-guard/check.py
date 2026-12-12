"""Scheduling, answer, call-count, hash-budget and exception checks."""
from __future__ import annotations

from contextlib import contextmanager
from math import copysign
from random import Random
from struct import pack

import guarded
from guarded import GuardedMap, _eligible


def require(ok, info):
    if not ok:
        raise AssertionError(info)


@contextmanager
def clock_for_branch(*, expensive=True, slow_chunk=False):
    """Unit-test decisions only. All benchmarks use the real clock."""
    original = guarded.now
    ticks = iter([0, 2000, 10_000_000 if expensive else 2001])
    finish = 10_000_000

    def clock():
        nonlocal finish
        step = 100_000_000_000 if slow_chunk else 1000
        finish += step
        return next(ticks, finish)

    guarded.now = clock
    try:
        yield
    finally:
        guarded.now = original


def schedule_checks():
    rng = Random(913)
    seen = set()
    count = 0
    for n in list(range(100)) + [511, 512, 513, 576, 577, 1055, 1056, 1057, 2079,
                                  2080, 2081, 4096, 4128, 4129, 6144, 10000]:
        for strict in (False, True):
            for expensive in (False, True):
                for domain in (1, 12, 64, n + 1):
                    raw = [rng.randrange(domain) for _ in range(n)]
                    for custom in (False, True):
                        data = list(enumerate(raw)) if custom else [str(x) for x in raw]
                        key = (lambda pair: pair[1]) if custom else None
                        calls = []

                        def job(x):
                            calls.append(x)
                            return 3 * (x[1] if custom else int(x)) - 1

                        op = GuardedMap(job, strict=strict, key=key, rng=rng)
                        with clock_for_branch(expensive=expensive):
                            answer = op(iter(data))
                        require(answer == [3*x - 1 for x in raw], (n, domain, op.last))
                        require(len(set(raw)) <= len(calls) == op.last.evaluations <= n, op.last)
                        if custom:
                            positions = [x[0] for x in calls]
                            require(positions == sorted(set(positions)), ("duplicates", n))
                        seen.add(op.last.strategy)
                        count += 1
    require({"direct", "sample", "reuse"} <= seen, seen)
    return count


class Tiny:
    hash_calls = 0

    def __init__(self, value):
        self.value = value

    def __eq__(self, other):
        return type(other) is Tiny and self.value == other.value

    def __hash__(self):
        Tiny.hash_calls += 1
        return hash(self.value)


class Left:
    def randrange(self, left, right):
        return left


def guard_checks():
    require(_eligible([1 << 16383], int), "integer boundary")
    require(not _eligible([1 << 16384], int), "huge integer")
    require(_eligible(["a" * 65536], str), "text boundary")
    require(not _eligible([b"a" * 65537], bytes), "long bytes")
    require(_eligible([(0, None, True, "a", b"x", 3.0)], tuple), "ordinary tuple")
    require(not _eligible([(0,) * 9], tuple), "long tuple")
    require(not _eligible([((0,),)], tuple), "nested tuple")
    source = [Tiny(i) for i in range(8)]
    op = GuardedMap(lambda x: x.value)
    require(op(source * 64) == list(range(8)) * 64, "identity results")
    require(op.last.strategy == "identity" and op.last.evaluations == 8, op.last)
    data = [Tiny(i) for i in range(4100)] * 2
    require(op(data) == list(range(4100)) * 2, "capped identity")
    require(op.last.strategy == "bypass" and op.last.evaluations == len(data), op.last)
    # A type change outside the probe must be caught before its first hash.
    data = ["x"] * 5000
    data[3200] = Tiny(1)
    op = GuardedMap(lambda x: type(x).__name__, rng=Left())
    with clock_for_branch():
        out = op(data)
    require(out == [type(x).__name__ for x in data], "late change")
    require(op.last.strategy == "fallback" and Tiny.hash_calls == 0, op.last)
    # The monitor can leave cache mode without redoing a completed chunk.
    with clock_for_branch(slow_chunk=True):
        op = GuardedMap(str, rng=Left())
        require(op([1] * 5000) == ["1"] * 5000, "rate fallback")
        require(op.last.strategy == "fallback" and op.last.evaluations == 1+5000-2080, op.last)
    # The distinct-key ceiling triggers at the next chunk boundary.
    seq = [0] * 64 + list(range(1, 10001))
    with clock_for_branch():
        op = GuardedMap(str, rng=Left())
        require(op(seq) == list(map(str, seq)), "capacity")
        require(op.last.strategy == "fallback", op.last)
    # Independently allocated equal high-width values retain value reuse.
    seq = [int.from_bytes(b"\xff" * 1024, "big") for _ in range(64)]
    with clock_for_branch():
        op = GuardedMap(int.bit_length)
        require(op(seq) == [8192] * 64 and op.last.evaluations == 1, op.last)
    # Equal oversized values are checked exactly before reuse. A collision
    # in a bounded signature cannot merge different values.
    huge = 1 << 20000
    for first, second in ((huge + 1, huge + 1 + (1 << 64)),
                          (-huge - 3, -huge - 2),
                          ("a"*70000, "a"*20000 + "b" + "a"*49999),
                          (b"a"*70000, b"a"*20000 + b"b" + b"a"*49999)):
        with clock_for_branch():
            op = GuardedMap(lambda x: x)
            items = [first, first, second, first]
            require(op(items) == items, "signature collision")
            require(op.last.strategy == "fallback" and op.last.evaluations == 3, op.last)
    copies = [int.from_bytes(b"\xff"*4096, "big") for _ in range(96)]
    with clock_for_branch():
        op = GuardedMap(int.bit_length)
        require(op(copies) == [32768]*96 and op.last.evaluations == 1, op.last)
    for bad in (huge, huge+1):
        def fail(x):
            if x == bad:
                raise StopIteration
            return x
        try:
            GuardedMap(fail)([huge, huge+1])
        except RuntimeError:
            pass
        else:
            raise AssertionError("oversized callback silently ended the batch")
    # Explicit bit keys distinguish the two IEEE signed zeros.
    require(GuardedMap(lambda x: copysign(1.0, x), key=lambda x: pack(">d", x))(
        [0.0, -0.0]) == [1.0, -1.0], "signed zero")


def errors():
    cases = 0
    for n in (1, 2, 32, 33, 160, 1057, 4129):
        for bad in sorted({0, n // 2, n-1}):
            for custom in (False, True):
                for expensive in (False, True):
                    for error in (KeyError, StopIteration, ValueError):
                        seq = ["x"] * n
                        seq[bad] = "y"
                        calls = []

                        def job(x):
                            calls.append(x)
                            if x == "y":
                                raise error("failure")
                            return x

                        op = GuardedMap(job, key=(str if custom else None), rng=Left())
                        with clock_for_branch(expensive=expensive):
                            try:
                                op(seq)
                            except Exception as exc:
                                expected = RuntimeError if error is StopIteration else error
                                require(type(exc) is expected, exc)
                                require(calls.count("y") == 1 and calls[-1] == "y", calls)
                            else:
                                raise AssertionError(("suppressed failure", n, bad, error))
                        cases += 1
    return cases


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--native", action="store_true", help="exercise the optional CPython validator")
    args = p.parse_args()
    if args.native:
        from native_guard import build_type
        GuardedMap = build_type()
        memo = guarded.Memo({"a": None, "b": (False, 2)})
        memo.fn = lambda _: (_ for _ in ()).throw(AssertionError("speculative execution"))
        require(GuardedMap._known_text(memo, ["a", "b", "a"]) == [None, (False, 2), None],
                "native gather order")
        require(GuardedMap._known_text(memo, ["a", "z"]) is None, "native gather miss")
        require(GuardedMap._known_text(memo, ["a", Tiny(1)]) is None, "native gather type")
        atoms = [1, 1 << 100, 1 << 20000, True, 2.5, "str", b"bytes",
                 "z" * 65537, b"z" * 65537, (1,), None, Tiny(1)]
        values = atoms + [(x,) for x in atoms] + [(1,)*9]
        for a in values:
            for b in values:
                for block in ([a, b], (a, b)):
                    expected = _eligible(block, type(a))
                    require(GuardedMap._validate(block, type(a)) == expected, "native validation")
    count = schedule_checks()
    guard_checks()
    print(f"ok: {count} schedule cases, {errors()} callback faults and structural limits")
