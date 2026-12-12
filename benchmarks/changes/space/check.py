"""Check public and bounded policies with an independent state replay."""

from collections import Counter
from functools import partial
from random import Random
import sys

if __package__:
    from .bench import KINDS, arguments, bounded, methods, stream
else:
    from bench import KINDS, arguments, bounded, methods, stream


def equal(a, b):
    return type(a) is type(b) and a == b


def check(method, evaluate, initial, frames):
    """Guard forward progress and compare every observed read and answer."""
    original = initial.copy(), [(d.copy(), ids.copy()) for d, ids in frames]
    state = initial.copy()
    counts = Counter()
    index = consumed = -1

    def source():
        nonlocal consumed
        for i, pair in enumerate(frames):
            assert index == i, "consumed a frame early"
            consumed = i
            yield pair

    def audit(key, read):
        assert key in requests
        counts[key] += 1

        def checked(field):
            assert type(field) is str
            value = read(field)
            assert equal(value, state.get(field))
            return value

        return evaluate(key, checked)

    it = method(audit, initial, source())
    answers, expected = [], []
    for index, (delta, requests) in enumerate(frames):
        for field, value in delta.items():
            if value is None:
                state.pop(field, None)
            else:
                state[field] = value
        expected.append([evaluate(key, state.get) for key in requests])
        out = next(it)
        assert consumed == index
        assert type(out) is list and len(out) == len(requests)
        assert all(equal(a, b) for a, b in zip(out, expected[-1]))
        answers.append(out)
    end = object()
    assert next(it, end) is end
    assert len(set(map(id, answers))) == len(answers)
    assert all(len(row) == len(want) and all(equal(a, b) for a, b in zip(row, want))
               for row, want in zip(answers, expected))
    assert original == (initial, frames)
    return counts


def routed(request, read):
    if request == "fixed":
        return None
    if request == "flag":
        return read("gate") is not None
    path = "left" if read("side") == 1 else "right"
    first = read(path)
    if read(path) is None:
        return read(request)
    return first


def transitions(policies):
    initial = {"side": 1, "left": "same", "right": "same"}
    ids = ["a", "b", "c", "a", "flag", "fixed"]
    frames = [({}, ids), ({"side": 0}, []), ({}, ids), ({"left": b"old"}, ids),
              ({"right": None, "b": 1}, ids), ({"b": None}, []), ({"b": None}, ids)]
    rng = Random(781)
    keys = ["left", "right", "side", "gate", "a", "b", "c"]
    for _ in range(160):
        changes = rng.sample(keys, rng.randrange(len(keys) + 1))
        delta = {k: rng.choice((None, b"x", "x", 0, 1, 2**150, "")) for k in changes}
        frames.append((delta, rng.choices(ids, k=rng.randrange(12))))
    for policy in [*policies.values(), partial(bounded, entries=3, edges=4, units=80),
                   partial(bounded, entries=0), partial(bounded, edges=0)]:
        check(policy, routed, initial, frames)
        check(policy, routed, {}, frames)


def eviction():
    def evaluate(request, read):
        if request == "wide":
            for i in range(32):
                read(str(i))
            return 0
        if request == "big":
            return bytes(256)
        if request == "repeat":
            read("a")
            return read("a")
        return read(request)

    calls = check(partial(bounded, entries=2), evaluate, {}, [({}, list("abacab"))])
    assert calls == {"a": 1, "b": 2, "c": 1}
    # A single-letter request reading its own missing key costs 4 + 4 + 1.
    for budget in ({"edges": 1}, {"units": 9}):
        calls = check(partial(bounded, **budget), evaluate, {}, [({}, list("aaba"))])
        assert calls == {"a": 2, "b": 1}
    capped = partial(bounded, entries=2, edges=2, units=96)
    huge = "x" * 64
    ids = ["repeat", "wide", "big", huge] * 2
    calls = check(capped, evaluate, {}, [({}, ids)])
    assert calls == {"repeat": 1, "wide": 2, "big": 2, huge: 2}


def references(method):
    # A prebuilt payload is invisible to allocation tracing. Keep the caller's
    # original frames alive so changes in reference count isolate the method.
    payload = bytes(1024 * 1024)
    frames = [({"parcel": payload}, ["desk"]), ({"parcel": None}, []),
              ({}, ["desk"]), ({}, ["desk"])]
    before = sys.getrefcount(payload)
    it = method(lambda _, read: read("parcel") is not None, {}, iter(frames))
    assert next(it) == [True] and next(it) == []
    deleted = sys.getrefcount(payload) - before
    assert next(it) == [False]
    refreshed = sys.getrefcount(payload) - before
    assert next(it) == [False]
    confirmed = sys.getrefcount(payload) - before
    assert next(it, None) is None
    assert sys.getrefcount(payload) == before
    return deleted, refreshed, confirmed


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    args = arguments(__doc__)
    policies = methods(args.controls)
    transitions(policies)
    eviction()
    print("Evaluations", *policies)
    for kind in KINDS:
        evaluate, initial, frames, marks = stream(kind, args.size)
        assert all(not frames[m - 1][1] for m in marks)
        totals = []
        for policy in policies.values():
            calls = check(policy, evaluate, initial, frames)
            totals.append(sum(calls.values()))
        n = args.size
        repeated = {"hot": 32, "drain": 1}.get(kind)
        positions = n * (2 if kind == "churn" else 1)
        assert totals == [positions] * 2 + [repeated or positions] * 3
        print(kind, *totals)
    if sys.implementation.name == "cpython":
        refs = [references(method) for method in policies.values()]
        for label, counts in zip(("deletion", "refresh", "next request"), zip(*refs)):
            print("Extra references after", label, *counts)
    print("All checks passed")


if __name__ == "__main__":
    main()
