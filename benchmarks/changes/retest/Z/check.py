"""Check both admission paths, edits, output lifetimes and cache limits."""

from itertools import count
from unittest.mock import patch

if __package__:
    from . import candidate
else:
    import candidate


def compare(evaluate, initial, frames):
    """Drive both paths frame by frame, checking the reads as well as answers."""
    saved = initial.copy(), [(delta.copy(), ids.copy()) for delta, ids in frames]
    state = initial.copy()
    seen = []
    pending = False
    calls = []

    def stream():
        nonlocal pending
        for delta, ids in frames:
            assert not pending, "read ahead"
            pending = True
            yield delta, ids
        assert not pending, "read past pending frame"

    def observed(request, read):
        assert pending and request in allowed
        calls[-1].append(request)

        def checked(key):
            value = read(key)
            expected = state.get(key)
            assert type(value) is type(expected) and value == expected
            return value

        return evaluate(request, checked)

    it = candidate.run(observed, initial, stream())
    assert iter(it) is it
    for delta, ids in frames:
        for key, value in delta.items():
            if value is None:
                state.pop(key, None)
            else:
                state[key] = value
        allowed = set(ids)
        calls.append([])
        expected = [evaluate(x, state.get) for x in ids]
        actual = next(it)
        assert pending and type(actual) is list
        pending = False
        assert actual == expected and list(map(type, actual)) == list(map(type, expected))
        seen.append((actual, expected))
    sentinel = object()
    assert next(it, sentinel) is sentinel
    assert len({id(out) for out, _ in seen}) == len(seen)
    for out, expected in seen:
        assert out == expected and list(map(type, out)) == list(map(type, expected))
    assert (initial, frames) == saved
    return calls


def display(request, read):
    if request == "fixed":
        return False
    if request != "card":
        return read(request)
    side = read("select")
    key = "left" if side is None else side
    value = read(key)
    assert read(key) == value
    return read("fallback") if value is None else value


def paths():
    ids = ["card", "", "fixed", "missing", "card", "card", "card"]
    start = {"left": 0, "right": 0, "fallback": b""}
    frames = [
        ({}, ids), ({}, ids), ({"absent": None, "left": 0}, ids),
        ({"select": "right"}, ids),  # Same answer, different read path.
        ({"left": 42, "right": b"0"}, []),
        ({}, ids), ({"right": None, "": "0"}, ids),
        ({"missing": 0, "fallback": 0}, ids),
        ({"select": "", "right": "ignored"}, ids),
        ({"select": None, "left": None, "fallback": None}, ids),
        ({"fallback": "now present"}, ids), ({}, []),
    ]
    # Exercise both direct and cached answers independent of machine speed.
    for step in (70, 10**6):
        with patch.object(candidate, "clock", count(0, step).__next__):
            calls = compare(display, start, frames)
            if step == 70:
                assert calls[2] == ids
            else:
                assert not calls[2]
                assert calls[3] == ["card"] and calls[5] == ["card"]
    compare(display, {}, [])


def limits():
    def wide(request, read):
        for _ in range(candidate._READS + 1):
            read("repeat")
        return read("late")

    def field(request, read):
        return read(request)

    with patch.object(candidate, "clock", count(0, 10**8).__next__):
        # Force the budget to run out before the decisive read.
        compare(wide, {}, [({}, ["q"]), ({}, ["q"]), ({"late": 9}, ["q"])])
        a = [f"a{i}" for i in range(candidate._WINDOW)]
        b = [f"b{i}" for i in range(candidate._WINDOW)]
        mixed = a + b + a[:1]
        frames = [({}, a), ({}, a), ({}, b), ({}, b),
                  ({a[0]: 1, b[-1]: b"b"}, mixed), ({a[0]: None}, mixed)]
        compare(field, {}, frames)


def mixed():
    # Alternating pages share one request. Every frame brings unseen IDs.
    frames = []
    for i in range(10):
        page = ["left", ""] if i % 2 else ["right", "missing"]
        ids = ["card", *page, f"new{i}", "card"]
        frames.append(({"other": i}, ids))
    frames[5] = ({"select": "right", "right": b"r"}, [])
    frames[8][0].update({f"key{i}": 1 for i in range(20)})
    frames[8][0]["right"] = None
    with patch.object(candidate, "clock", count(0, 10**6).__next__):
        calls = compare(display, {"left": "L"}, frames)
        assert "card" not in calls[3]
        assert calls[6].count("card") == calls[8].count("card") == 1
        assert all(f"new{i}" in batch for i, batch in enumerate(calls) if i != 5)


def isolated():
    frames = [({}, ["item"])] * 4
    runs = [candidate.run(display, {"item": v}, iter(frames)) for v in (1, b"1")]
    for _ in frames:
        assert [next(it) for it in runs] == [[1], [b"1"]]


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    paths()
    limits()
    mixed()
    isolated()
    print("PASS direct and cached paths, exact edits, resource limits and isolation")
