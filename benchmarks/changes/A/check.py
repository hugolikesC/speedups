"""Guarded differential tests using only generated data. Run python3 -B check.py."""

from itertools import zip_longest
from random import Random

from candidate import run


def calculate(request, read):
    if request.startswith("#"):
        return request
    if request == "flag":
        value = read("flag")
        if type(value) is int:
            return bool(value)
        return len(value) if type(value) is bytes else value
    if request == "count":
        return sum(read(k) is not None for k in ("", "a", "b", "a", "absent"))
    if request.startswith("@"):
        key = read("route")
        if type(key) is not str:
            return read(request[1:])
        value = read(key)
        read("route")
        read(key)
        if request == "@chain" and type(value) is str:
            return read(value)
        return value
    return read(key=request)


def typed(value):
    return type(value), value


def snapshot(mapping):
    return [(k, typed(v)) for k, v in mapping.items()]


def exercise(initial, frames):
    """Compare each step with direct execution using physical deletions."""
    state = initial.copy()
    original = snapshot(initial)
    delta, requests = {}, []
    active = None
    retained, seen = [], set()

    def stream():
        nonlocal active
        for edits, names in frames:
            assert active is None, "consumed another frame too early"
            # Reuse the same two input containers after each output.
            delta.clear()
            delta.update(edits)
            requests[:] = names
            for key, value in edits.items():
                if value is None:
                    state.pop(key, None)
                else:
                    state[key] = value
            active = set(names)
            yield delta, requests
        assert active is None, "read past the last frame too early"

    def reference(key):
        return state.get(key)

    def guarded(q, read):
        assert active is not None and q in active, "unrequested evaluation"

        def checked(key):
            actual = read(key=key)
            assert typed(actual) == typed(reference(key)), "wrong current read"
            return actual

        return calculate(q, checked)

    results = run(guarded, initial, stream())
    assert iter(results) is results
    for i, (edits, names) in enumerate(frames):
        out = next(results)
        assert active is not None and type(out) is list
        assert out is not requests and id(out) not in seen
        seen.add(id(out))
        expected = [typed(calculate(q, reference)) for q in names]
        assert list(map(typed, out)) == expected, f"wrong output at frame {i}"
        assert snapshot(delta) == snapshot(edits) and requests == names
        active = None
        if i % 7 == 0:
            out[:] = [b"caller edit"]
        retained.append((out, list(map(typed, out))))
        yield i

    end = object()
    assert next(results, end) is end
    assert snapshot(initial) == original
    assert all(list(map(typed, out)) == saved for out, saved in retained)


def generated(seed, size):
    rng = Random(seed)
    keys = ["", "route", "flag", "a", "b", "absent", "\0", "é", "e\u0301"]
    keys += [f"k{i}" for i in range(96)]
    values = keys + [0, 1, -1, -2, 2**90, b"", b"\xff", b"0", "0", None]
    ids = keys + ["@" + k for k in keys] + ["#echo", "count", "@chain"]
    initial = {f"base{i}": i for i in range(size)}
    frames = [({"base0": None}, []), ({}, ["base0", "base1", "base0"])]
    for i in range(150):
        delta = {k: rng.choice(values) for k in rng.choices(keys, k=i % 22)}
        requests = [] if i % 7 == 0 else rng.choices(ids, k=1 + i % 69)
        if i % 11 == 1:
            requests += ["@chain", "flag", "count"] * 12
        frames.append((delta, requests))
    return initial, frames


def stable():
    ids = [f"row{i}" for i in range(96)]
    initial = {k: i for i, k in enumerate(ids)}
    initial.update(route="a", a="x", b="y", x=7, y=7, flag=1)
    unique = ids + ["@chain", "flag", "absent", "#fixed"]
    repeated = unique + [ids[0], "absent", "@chain"] * 7
    frames = [({}, unique)] * 4
    for names in (unique, repeated, unique[::-1]):
        frames += [
            ({"route": "a", "x": 7, "y": 7, "flag": 1}, names),
            ({"route": "b", "flag": b"x"}, names),  # Equal value, different reads.
            ({"y": 8, "flag": 0}, names), ({"x": 0, "flag": b""}, names),
            ({"absent": None, "y": None}, []), ({"y": b"new"}, []),
            ({"absent": 1, ids[0]: -2}, names), ({ids[-1]: 2**80}, names),
        ]
        frames += [({ids[i % len(ids)]: i}, names) for i in range(60)]
    frames += [({k: i for k in ids}, unique) for i in range(24)]
    frames += [({}, repeated)] * 45
    return initial, frames


def lazy_check():
    calls = []

    def counted(q, read):
        calls.append(q)
        return calculate(q, read)

    opts = {"route": "a", "a": 3, "b": 3}
    qs = ["@chain", "@chain", "#fixed"]
    changes = [({}, qs), ({"a": 3}, qs), ({"route": "b"}, ["#fixed"]),
               ({}, qs), ({"a": 4}, qs), ({"b": None}, qs)]
    assert sum(len(names) for _, names in changes) == 16
    assert sum(len(set(names)) for _, names in changes) == 11
    outputs = run(counted, opts, iter(changes))
    for expected in (["@chain", "#fixed"], [], [], ["@chain"], [], ["@chain"]):
        calls.clear()
        next(outputs)
        assert calls == expected, "unnecessary or missing lazy evaluation"
    assert next(outputs, None) is None


def check_rewiring():
    # Large disjoint read sets stress stale subscriptions on dormant keys.
    def total(q, read):
        if q != "sum":
            return read(q)
        start = read("offset")
        return sum(read(f"v{i}") or 0 for i in range(start, start + 4200))

    steps = [({"offset": k, f"v{k}": k + 1}, ["sum", "z", "sum"])
             for k in range(0, 30000, 5000)]
    steps += [({"v0": 100, "v5000": 200}, ["sum"]), ({"v25000": None}, ["sum"])]
    expected = [[k + 1, None, k + 1] for k in range(0, 30000, 5000)]
    assert list(run(total, {}, iter(steps))) == expected + [[25001], [0]]


if __name__ == "__main__":
    check_rewiring()
    lazy_check()
    count = sum(1 for case in [({}, []), ({}, [({}, [])]), stable(), generated(12, 0)]
                for _ in exercise(*case))
    # Advance two independent streams in turn, on either side of the overlay threshold.
    small = exercise(*generated(7, 4096))
    large = exercise(*generated(19, 4097))
    for left, right in zip_longest(small, large):
        count += (left is not None) + (right is not None)
    print(f"OK — {count} differential frames plus lazy evaluation and rewiring checks")
