"""Independent interval laws, mutation tests and optional development replays."""

import argparse
import gc
from importlib.util import module_from_spec, spec_from_file_location
from operator import add
from pathlib import Path
from random import Random
import sys
import weakref


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


adapters = load("test_adapters", Path(__file__).with_name("adapters.py"))
Interval = adapters.Interval


def need(ok, message):
    if not ok:
        raise AssertionError(message)


def reject(expected, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except Exception as exc:
        if type(exc) is expected:
            return
        raise
    raise AssertionError(f"{fn} should raise {expected.__name__}")


def path_scan(piece, offset, state):
    # The order, absolute offsets and incoming states all affect the answer.
    need(type(piece) is tuple and piece, "leaf type")
    result = []
    for position, step in enumerate(piece, offset):
        result.append((position, state, step))
        state = (state * 5 + step + position) % 7
    return state, tuple(result)


def path_reference(values, positions, state):
    walked = []
    for position in positions:
        step = values[position]
        walked.append((position, state, step))
        state = (state * 5 + step + position) % 7
    return state, tuple(walked)


def laws():
    for length in (0, 1, 2, 5, 7, 13, 19, 32, 37):
        values = tuple(i % 5 - 2 for i in range(length))
        for width in (1, 2, 3, 5, 8, 27):
            engine = Interval(values, path_scan, add, (), width=width, states=7)
            for lo in range(length + 1):
                for hi in range(lo, length + 1):
                    state = (lo + hi) % 7
                    expected = path_reference(values, range(lo, hi), state)
                    need(engine.query(lo, hi, state) == expected, "direct law")
                    cuts = range(lo, hi + 1) if length <= 13 else ((lo + hi) // 2,)
                    for mid in cuts:
                        interim, left = engine.query(lo, mid, state)
                        final, right = engine.query(mid, hi, interim)
                        need((final, left + right) == expected, "split law")
            need(engine.cache_info()["recent"] <= 32, "bounded interval cache")

    rng = Random(346121)
    values = list(range(97))
    engine = Interval(tuple(values), path_scan, add, (), width=5, states=7)
    old = engine.query(0, len(values))
    for i in range(300):
        if i % 31 == 0:
            engine.clear()
        edits = tuple((rng.randrange(len(values)), rng.randrange(-12, 13))
                      for _ in range(83 if i % 13 == 0 else i % 5))
        engine.replace(edits)
        for pos, value in edits:
            values[pos] = value
        for lo, hi in ((0, len(values)), (1, 95), (i % 50, 50 + i % 48)):
            q = rng.randrange(7)
            expected = path_reference(values, range(lo, hi), q)
            need(engine.query(lo, hi, q) == expected, "edit invalidation")
        for pos in (0, len(values) - 1, rng.randrange(len(values))):
            q = rng.randrange(7)
            count = rng.randrange(20)
            expected = path_reference(values, [pos] * count, q)
            need(engine.repeat(pos, count, q) == expected, "repeated position")
    need(old == path_reference(range(97), range(97), 0), "old answer changed")


def repeat_bounds():
    # Every nonzero step has period 257. Score the state before each move.
    def step(piece, offset, state):
        total = 0
        for jump in piece:
            total += state - 137
            state = (state + jump) % 257
        return state, total

    items = (1, 2, 3, 4)
    engine = Interval(items, step, add, 0, states=257, width=1)
    for i, jump in enumerate(items):
        n = (1 << 63) - 1 - i
        start = i * 31
        cycles, tail = divmod(n, 257)
        total = cycles * 257 * (128 - 137)
        total += sum((start + k * jump) % 257 - 137 for k in range(tail))
        need(engine.repeat(i, n, start) == ((start + jump * n) % 257, total), "huge count")
        info = engine.cache_info()
        need(info["entries"] <= info["entry_limit"], "entry cap")
    # Powers and array nodes can coexist. Each changed atom must retire both.
    engine.clear()
    engine.repeat(1, 1000, 2)
    engine.query(0, 4, 5)
    engine.query(0, 4, 6)
    engine.replace(((1, 3), (1, 4)))
    need(engine.repeat(1, 1000, 2) == step((4,) * 1000, 1, 2), "power invalidation")
    need(engine.query(0, 4, 5) == step((1, 4, 3, 4), 0, 5), "interval invalidation")


def errors():
    identity = object()
    inert = Interval((3,), path_scan, add, identity, states=7)
    need(inert.query(0, 0, 5)[1] is identity and inert.repeat(0, 0, 2)[1] is identity,
         "empty identity")
    reject(TypeError, Interval, [1], path_scan, add, ())
    reject(TypeError, Interval, (1,), None, add, ())
    reject(TypeError, Interval, (1,), path_scan, None, ())
    reject(ValueError, Interval, (1,), path_scan, add, (), width=0)
    reject(ValueError, Interval, (1,), path_scan, add, (), states=0)
    engine = Interval((1, 2, 3), path_scan, add, (), states=7)
    saved = engine.query(0, 3)
    for args in ((2, 1), (-1, 2), (0, 4), (0, 1, 7)):
        reject(ValueError, engine.query, *args)
    for args in ((0, -1), (3, 0), (0, 1 << 63), (0, 0, 7)):
        reject(ValueError, engine.repeat, *args)
    reject(TypeError, engine.query, False, 1)
    reject(TypeError, engine.repeat, 0, True)
    reject(TypeError, engine.replace, [(0, 10)])
    reject(TypeError, engine.replace, ((0, 10), (1,)))
    reject(ValueError, engine.replace, ((0, 10), (3, 8)))
    need(engine.query(0, 3) == saved, "validation before mutation")
    for bad, error in ((None, TypeError), ((2,), TypeError), ((3, 0), ValueError),
                       ((True, 0), TypeError)):
        faulty = Interval((1,), lambda piece, base, state: bad, add, 0)
        reject(error, faulty.repeat, 0, 1)

    def transient(piece, offset, state):
        if -1 in piece:
            raise ArithmeticError
        return state, sum(piece)

    failing = Interval((1, -1, 3, 4), transient, add, 0, width=1)
    reject(ArithmeticError, failing.query, 0, 4)
    reject(ArithmeticError, failing.query, 0, 4)
    failing.replace(((1, 2),))
    need(failing.query(0, 4) == (0, 10), "exception recovery")

    def nested(piece, offset, state):
        busy.clear()

    busy = Interval((0,), nested, add, 0)
    reject(RuntimeError, busy.query, 0, 1)
    busy.clear()
    del busy


def toys():
    board = adapters.make("sets", ((2**90, 1, 2**90, 2), 2))
    old = board.apply(())
    need(board.apply(((0, -(2**90)), (1, 2))) == (2, 1) and old == (0, 2), "stable ties")
    need(adapters.make("sets", ((5,), 1)).apply(((0, -7),)) == (0,), "one ID")
    spans = adapters.make("lookups", ((1, 0, 0, -4)))
    need(spans.apply(((1, 3), (0, 0), (0, 4), (1, 3))) ==
         ((0, 1), (None, None), (-4, 3), (0, 1)), "first minimum")
    need(spans.apply(()) == (), "empty batch")
    events = adapters.make("runs", (((0,),), ((-10**9,),)))
    n = (1 << 63) - 1
    need(events.apply((0, ((0, n), (0, 0), (0, n)))) == (0, -2 * n * 10**9), "large total")
    need(events.apply((0, ())) == (0, 0), "empty runs")

    if sys.implementation.name == "cpython":
        enabled = gc.isenabled()
        gc.disable()
        try:
            refs = [weakref.ref(obj.index) for obj in (board, spans, events)]
            del board, spans, events
            need(all(ref() is None for ref in refs), "acyclic release")
        finally:
            if enabled:
                gc.enable()


def direct(study, spec, requests):
    """Standalone references for the bounded development profiles only."""
    if study == "sets":
        initial, k = spec
        values = list(initial)
        for edits in requests:
            for i, value in edits:
                values[i] = value
            yield tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])
    elif study == "runs":
        nexts, costs = spec
        for state, runs in requests:
            total = 0
            for symbol, count in runs:
                for _ in range(count):
                    total += costs[state][symbol]
                    state = nexts[state][symbol]
            yield state, total
    else:
        for intervals in requests:
            answer = []
            for left, right in intervals:
                if left == right:
                    answer.append((None, None))
                else:
                    i = min(range(left, right), key=spec.__getitem__)
                    answer.append((spec[i], i))
            yield tuple(answer)


def development(root):
    for study in ("sets", "runs", "lookups"):
        source = load(study + "_development", root / study / "development.py")
        for seed in (346121, 680213):
            profiles = source.cases(seed)
            need(len(profiles) == 6, "profile count")
            for name, (spec, requests) in profiles.items():
                engine = adapters.make(study, spec)
                fresh = adapters.make(study, spec)
                retained = []
                for i, (req, expected) in enumerate(zip(requests, direct(study, spec, requests))):
                    result = engine.apply(req)
                    need(type(result) is tuple and result == expected, (study, name, i))
                    if i % 11 == 3:
                        fresh.index.clear()
                    need(fresh.apply(req) == expected, (study, name, i, "interleaved"))
                    retained.append((result, expected))
                del engine, fresh
                need(len(retained) == len(requests) and all(a == b for a, b in retained),
                     (name, "retained"))
            del profiles
        print("OK", study, "12 development streams")


def diagnostics():
    # Logging here is external instrumentation. The answer ignores the log.
    seen = []

    def total(piece, offset, state):
        seen.append(len(piece))
        return state, sum(piece)

    idx = Interval(tuple(range(4099)), total, add, 0, width=64)
    work = []
    for edits in ((), ((10, -10),), ((12, -12),), ()):
        idx.replace(edits)
        seen.clear()
        idx.query(0, 4099)
        work.append(sum(seen))
    need(work == [4099, 4099, 64, 0], "admission and sparse invalidation")
    print("Raw positions passed to the scan callback on four queries", work)
    print("Live cache counts", idx.cache_info())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--development", type=Path, metavar="DIR",
                        help="trusted parent of sets, runs and lookups development.py folders")
    parser.add_argument("--diagnose", action="store_true")
    args = parser.parse_args()
    laws()
    repeat_bounds()
    errors()
    toys()
    print("OK interval checks")
    if args.diagnose:
        diagnostics()
    if args.development:
        development(args.development)
