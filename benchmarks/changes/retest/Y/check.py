"""Independent stream checks using generated data. Run python3 -B check.py."""

from itertools import zip_longest
from random import Random

if __package__:
    from .candidate import run
else:
    from candidate import run


def _same(a, b):
    return type(a) is type(b) and a == b


def _drive(evaluate, initial, frames):
    """Check one stream against fresh direct evaluation after every edit."""
    original = initial.copy()
    saved = [(d.copy(), r.copy()) for d, r in frames]
    state = original.copy()
    allowed, active = 0, -1

    def feed():
        nonlocal active
        for i, (delta, requests) in enumerate(frames):
            assert i == allowed, "read ahead before yielding the preceding result"
            active = i
            for name, value in saved[i][0].items():
                if value is None:
                    state.pop(name, None)
                else:
                    state[name] = value
            yield delta, requests
        assert allowed == len(saved), "peeked past the final frame"
        active = -1

    def checked(request, read):
        assert active == allowed and request in saved[active][1], "unrequested evaluation"

        def observed(name):
            value = read(name)
            assert _same(value, state.get(name)), ("incorrect read", active, name)
            return value

        return evaluate(request, observed)

    answers = run(checked, initial, feed())
    assert iter(answers) is answers
    for i, (_, requests) in enumerate(saved):
        allowed = i
        result = next(answers)
        assert active == i and type(result) is list
        expected = tuple(evaluate(q, state.get) for q in requests)
        assert len(result) == len(expected)
        assert all(_same(x, y) for x, y in zip(result, expected)), ("wrong result", i)
        yield result, expected
    allowed = len(saved)
    end = object()
    assert next(answers, end) is end
    assert initial == original and frames == saved, "an input changed"


def _branch(q, read):
    if q == "constant":
        return b"fixed"
    if q == "present":
        return read("optional") is not None
    if q == "typed":
        value = read("flag")
        return bool(value) if type(value) is bytes else value
    if q == "path":
        pointer = read("pick")
        name = read(pointer) if type(pointer) is str else None
        return read(name if type(name) is str else "fallback")
    if q == "repeat":
        return repr((read("x"), read("x"), read("x")))
    return read(q)


def _edits():
    initial = {"pick": "route", "route": "a", "a": 1, "b": 1, "flag": b""}
    ids = ["path", "typed", "repeat", "present", "constant", "", "b", "path"]
    frames = [
        ({}, []), ({}, []), ({}, ids), ({}, ids[::-1]),
        # Equal answers on a switch must still register the new dependency.
        ({"route": "b", "flag": 0}, ids),
        ({"b": b"new", "optional": 0, "x": "", "flag": b"yes"}, ids),
        ({"a": "unused", "b": b"new", "flag": 1, "missing": None}, ids),
        # ABA on the route while the original target is removed and recreated.
        ({"route": "a", "b": None, "optional": None}, []),
        ({"route": "b", "b": "restored", "x": None}, ["constant"]),
        ({}, ids),
        ({"pick": None, "fallback": -1}, ids),
        ({"pick": "gate", "gate": "unseen", "": b""}, ids),
        ({"unseen": 0, "optional": b"", "x": 7}, ids),
        ({"gate": None, "fallback": None, "x": 7}, []),
        ({}, ids * 3), ({}, []),
    ]
    return _drive(_branch, initial, frames)


def _churn(seed, dense):
    rng = Random(seed)
    ids = [str(i) for i in range(32)]
    keys = ["value/" + i for i in ids]
    routes = ["route/" + i for i in ids]

    def evaluate(q, read):
        if q == "all":
            return repr([read(k) for k in keys])
        name = read("route/" + q)
        key = name if type(name) is str else "value/" + q
        value = read(key)
        if value is None:
            return read("default")
        if type(value) is int and value % 2:
            return read(keys[value % len(keys)])
        return read(key)

    initial = {k: rng.randrange(64) for k in keys}
    frames = []
    for i in range(80):
        count = rng.randrange(40, 66) if dense else rng.randrange(4)
        delta = {}
        for name in rng.sample(keys + routes + ["default"], count):
            if name in routes:
                delta[name] = rng.choice(keys + [None, "missing"])
            else:
                delta[name] = rng.choice((None, 0, 1, -3, i, "", "red", b"", b"blue"))
        if i % 9 == 0:
            delta = {"unrelated": i}
        requests = [] if i % 11 == 0 else rng.sample(ids, 32 if i % 3 else 5)
        if requests:
            requests += ["all", requests[0], requests[-1], "all"]
        frames.append((delta, requests))
    return _drive(evaluate, initial, frames)


def _panels(repeats):
    # A familiar layout, a moving hot group and a change during an empty frame.
    ids = [str(i) for i in range(96)]
    groups = ["zone" + str(i) for i in range(4)]
    initial = {key: i for i, key in enumerate(ids + groups)}

    def evaluate(q, read):
        x = read(q)
        if type(x) is int:
            return read(groups[x % 4]) if x % 3 else x
        return read("fallback") if x is None else x

    view = ids * repeats
    frames = [({}, view), ({"0": b"new"}, []), ({}, view)]
    frames.extend(({groups[i % 4]: i}, view) for i in range(12))
    frames.extend(({"zone0": i, "zone1": 100 - i}, view) for i in range(42))
    frames.extend([
        (dict.fromkeys(ids, 7), view), ({"zone3": None}, view),
        ({"zone3": b"x"}, view), ({"zone3": b"x"}, view[::-1]),
        (dict.fromkeys(("gone/" + str(i) for i in range(2400))), []),
        ({"0": None, "fallback": -5}, view), ({"zone3": 1}, view),
    ])
    return _drive(evaluate, initial, frames)


def _reused_inputs():
    # The producer owns the containers. The consumer owns each returned list.
    delta, requests = {}, []
    expected = []

    def feed():
        for i in range(14):
            delta.clear()
            delta[str(i)] = i
            requests[:] = [str((j + i // 2) % 40) for j in range(40)]
            expected[:] = [int(q) if int(q) <= i else None for q in requests]
            yield delta, requests

    history = []
    for result in run(lambda q, read: read(q), {}, feed()):
        assert result == expected
        result[:] = ["edited"]
        history.append(result)
    assert len(history) == len({id(row) for row in history}) == 14
    assert all(row == ["edited"] for row in history)


def _redraw():
    # A change during an empty frame is observed by a singleton, then a
    # larger redraw changes only the other rows. Its first item must be 5.
    names = list(map(str, range(24)))
    frames = [({}, names), ({"0": 5}, []), ({}, ["0"]),
              (dict.fromkeys(names[3:], 1), names)]

    def fetch(q, read):
        return read(q)

    rows = list(_drive(fetch, {}, frames))
    assert rows[-1][0] == [5, None, None] + [1] * 21
    yield from rows

    # Revisit the same small view after value changes, deletions and a
    # switch to an unrelated large view. Include repeats and empty edits.
    for value in (0, b"", "five", None):
        more = [({"0": value}, []), ({}, ["0", "0"]), ({}, names),
                ({"2": 4}, names[::-1]), ({"0": None}, []), ({}, names)]
        yield from _drive(fetch, {"0": 9}, more)


def check():
    if not __debug__:
        raise RuntimeError("run checks without -O")
    _reused_inputs()
    kept = list(_drive(_branch, {}, []))
    kept.extend(_drive(_branch, {}, [({}, ["", "present"]), ({"": 0}, ["", ""])]))
    kept.extend(_edits())
    kept.extend(_redraw())
    kept.extend(_panels(1))
    kept.extend(_panels(4))
    # Interleave independent streams using overlapping request and input names.
    for pair in zip_longest(_churn(73, False), _churn(907, True)):
        kept.extend(row for row in pair if row is not None)
    kept.extend(_edits())
    assert len({id(row) for row, _ in kept}) == len(kept), "output list reused"
    for row, expected in kept:
        assert len(row) == len(expected)
        assert all(_same(x, y) for x, y in zip(row, expected)), "old output changed"
    return len(kept), sum(len(row) for row, _ in kept)


if __name__ == "__main__":
    frames, outputs = check()
    print(f"OK, {frames} frames and {outputs} typed outputs")
