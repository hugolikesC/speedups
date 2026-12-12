"""Independent, deterministic checks. Run with python3 -B check.py."""

from random import Random

from candidate import run


def exact(a, b):
    return type(a) is type(b) and a == b


def evaluate(request, read):
    if request == "constant":
        return False
    if request == "route":
        target = "right" if read("switch") else "left"
        value = read(target)
        assert exact(value, read(target))
        return value
    if request == "typed":
        return 0 if read("switch") is None else False
    if request == "joined":
        return repr((read("left"), read("switch"), read("right")))
    if request.startswith("share/"):
        return read("shared") if read("enabled") else read(request)
    return read(request)


def verify(initial, frames):
    """Use physical deletes and eager recomputation as a separate oracle."""
    original = initial.copy(), [(d.copy(), q.copy()) for d, q in frames]
    state = initial.copy()
    allowed = set()
    history = []
    expected = []
    calls = []
    step = 0

    def source():
        nonlocal step
        for i, (delta, requests) in enumerate(frames):
            assert step == i
            for key, value in delta.items():
                if value is None:
                    state.pop(key, None)
                else:
                    state[key] = value
            allowed.clear()
            allowed.update(requests)
            expected.append([evaluate(r, state.get) for r in requests])
            calls.append(0)
            step += 1
            yield delta, requests
            assert len(history) == step

    def observed(request, read):
        assert step == len(history) + 1 and request in allowed
        calls[-1] += 1

        def checked(key):
            value = read(key)
            assert exact(value, state.get(key))
            return value

        return evaluate(request, checked)

    rows = iter(run(observed, initial, source()))
    for i in range(len(frames)):
        row = next(rows)
        assert step == i + 1 and type(row) is list
        assert row is not frames[i][1]
        history.append(row)
    end = object()
    assert next(rows, end) is end and len(history) == len(expected)
    assert len({id(row) for row in history}) == len(history)
    for i, (got, want) in enumerate(zip(history, expected)):
        assert len(got) == len(want)
        assert all(exact(a, b) for a, b in zip(got, want)), i
    assert original == (initial, frames)
    assert all(exact(initial[k], v) for k, v in original[0].items())
    for (d, _), (old, _) in zip(frames, original[1]):
        assert all(exact(d[k], v) for k, v in old.items())
    return calls


def main():
    keys = [f"k{i}" for i in range(32)]
    values = dict.fromkeys(keys, 1)
    panel = keys + keys[:3]
    edits = [{}, {"outside": 2}, {"missing": None, "k0": 1},
             {"k0": 2}, {"k0": 2}, {"k0": None}, {"k0": None}]
    calls = verify(values, [(d, panel) for d in edits])
    assert calls == [32, 0, 0, 1, 0, 1, 0]

    # A selector can change the dependency path without changing the answer.
    q = ["route", "typed", "joined", "constant"] + keys + ["route"]
    start = dict(values, left="same", right="same")
    verify(start, [
        ({}, q), ({"switch": 1}, q), ({"right": b"same"}, q),
        ({"right": 12}, []), ({"right": None}, []), ({}, q),
        ({"switch": None, "left": 0}, q), ({"switch": 0}, q),
        ({"left": b""}, q[::-1]), ({"switch": 1}, ["constant"]),
        ({"right": "back"}, q), ({"left": None}, q), ({}, []),
    ])
    # Dense edits, partial overlap, high churn, then a long sparse phase.
    other = [f"alt{i}" for i in range(len(keys))]
    mixed = other[:6] + keys[6:-1] + other[-1:]
    verify(values, [
        ({}, keys), (dict.fromkeys(keys, 2), keys),
        (dict.fromkeys(keys, 2), keys), (dict.fromkeys(keys, b"a"), keys),
        ({"k1": 7}, keys), ({}, mixed), ({"alt0": 1}, mixed),
        ({"k9": 0}, other), ({"alt0": None}, []), ({}, other),
        ({}, keys), ({"k1": None}, keys), ({"k2": b""}, keys),
    ])
    verify({}, [])
    verify({}, [({}, []), ({"a": None}, [])])
    verify({}, [({"": b"a"}, ["", ""]), ({"": 0}, [""])])

    # Many subscribers with just one edited key, followed by a branch switch.
    shared = ["share/" + key for key in keys]
    verify({"enabled": 1}, [
        ({"shared": value}, shared)
        for value in (1, 2, 3, 4, 4, None, b"a")
    ] + [({"enabled": None}, shared), ({"share/k0": "new"}, shared),
         ({"shared": 0}, shared), ({"enabled": 1}, shared)])

    # Edit and reorder small inputs under deterministic random choices.
    rng = Random(39)
    domain = keys + other + ["left", "right", "switch", ""]
    pool = domain + ["route", "typed", "joined", "constant"] * 4
    for _ in range(24):
        frames = []
        requests = []
        for _ in range(60):
            if rng.randrange(3) == 0:
                requests = rng.choices(pool, k=rng.choice([0, 1, 7, 18, 32]))
            delta = {k: rng.choice([None, 0, -1, "", b"", "π", b"x", 2**90])
                     for k in rng.sample(domain, rng.choice([0, 1, 2, 12, 42]))}
            frames.append((delta, requests))
        verify(start, frames)

    # A caller can mutate an earlier result without corrupting replay.
    it = run(evaluate, values, iter([({}, panel), ({}, panel)]))
    next(it).clear()
    assert next(it) == [1] * len(panel)
    # A producer can reuse the same request buffer on the next frame.
    ids = ["left"]
    stream = iter([({}, ids), ({}, ids)])
    it = run(evaluate, {"left": 1, "right": 2}, stream)
    assert next(it) == [1]
    ids[0] = "right"
    assert next(it) == [2]
    print("OK. The seven-frame check used", sum(calls),
          "evaluations for", len(panel) * len(edits), "positions.")


if __name__ == "__main__":
    main()
