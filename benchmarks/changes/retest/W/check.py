"""Standalone checks for exact reverse invalidation. Run python3 -B check.py."""

from random import Random

from candidate import run


def typed(x):
    return type(x), x


def ask(q, read):
    if q == "#":
        return False
    if q == "?":
        value = read("flag")
        return bool(value) if type(value) is int else int(value is not None)
    if q == "@":
        route = read("route")
        if type(route) is str:
            value = read(route)
            read("route")
            read(route)
            return value
    return read(q)


def verify(initial, frames):
    """Use a forward scan of saved reads to predict exactly which IDs run."""
    original = initial.copy()
    state, traces = initial.copy(), {}
    delta, requests = {}, []
    active = None
    history = []

    def source():
        nonlocal active
        for edits, ids in frames:
            assert active is None, "read ahead"
            # Recycle both containers after every yield.
            delta.clear()
            delta.update(edits)
            requests[:] = ids
            for key, value in edits.items():
                if value is None:
                    state.pop(key, None)
                else:
                    state[key] = value
            for q, reads in list(traces.items()):
                if any(typed(state.get(k)) != v for k, v in reads.items()):
                    del traces[q]
            active = set(ids).difference(traces)
            yield delta, requests
        assert active is None, "read beyond the last frame"

    def watched(q, read):
        assert active is not None and q in active, "unrequested or redundant call"
        active.remove(q)
        trace = traces[q] = {}

        def checked(key):
            x = read(key)
            assert typed(x) == typed(state.get(key)), "stale read"
            trace[key] = typed(x)
            return x

        return ask(q, checked)

    it = run(watched, initial, source())
    assert iter(it) is it
    seen = set()
    for i, (edits, ids) in enumerate(frames):
        answer = next(it)
        assert active == set(), "missing evaluation"
        active = None
        assert type(answer) is list and answer is not requests and id(answer) not in seen
        seen.add(id(answer))
        assert [typed(x) for x in answer] == [typed(ask(q, state.get)) for q in ids]
        assert delta == edits and requests == ids and initial == original
        if i % 5 == 0:
            answer[:] = [b"changed by caller"]
        history.append((answer, list(map(typed, answer))))
    end = object()
    assert next(it, end) is end
    assert all(list(map(typed, answer)) == saved for answer, saved in history)
    assert initial == original
    return len(frames)


def examples():
    ids = ["@", "?", "", "#"] + [f"k{i}" for i in range(100)]
    repeated = ids + ["@", "", ids[-1]]
    initial = {"route": "left", "left": 7, "right": 7, "flag": 1}
    frames = [
        ({}, ids), ({"route": "right"}, ids), ({"left": None}, ids),
        ({"right": 9, "flag": b"x"}, ids), ({"": 1, ids[-1]: 0}, ids),
        ({"right": 9}, repeated), ({"right": None}, repeated),
        ({"right": 9}, []), ({"right": None}, ["#"]), ({}, repeated),
        ({"flag": 0, "": None}, ["?"]), ({"flag": None}, repeated),
        ({"route": ""}, ids), ({"": b""}, ids), ({"": ""}, ids),
    ]
    rng = Random(35171)
    keys = ids + ["route", "left", "right", "flag", "é", "e\u0301"]
    for i in range(160):
        changes = {k: rng.choice([None, "", b"", 0, 1, -1, 2**90, b"1", "1"])
                   for k in rng.sample(keys, i % 20)}
        if i % 3 == 0:
            changes["route"] = rng.choice(keys)
        qs = rng.choice([ids, repeated, [], [""], rng.choices(keys, k=31)])
        frames.append((changes, qs))
    return initial, frames


def sweep():
    # Rewire a wide calculation onto disjoint sets of formerly absent keys.
    def total(q, read):
        start = read(q)
        return sum(read(str(i)) or 0 for i in range(start, start + 4200))

    frames = [({"start": k, str(k): k + 3}, ["start", "start"])
              for k in range(0, 20000, 5000)]
    frames += [({"0": 0}, ["start"]), ({"15000": None}, ["start"])]
    want = [[k + 3] * 2 for k in range(0, 20000, 5000)]
    assert list(run(total, {}, iter(frames))) == want + [[15003], [0]]


if __name__ == "__main__":
    count = verify({}, []) + verify(*examples())
    count += verify({}, [({}, []), ({"gone": None}, ["gone", "gone"])])
    sweep()
    print(f"OK — {count} frames with exact call checks and a wide rewiring test")
