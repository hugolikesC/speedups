"""Standalone differential test for the fixed validation policy."""
from random import Random

from candidate import run


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def typed(x):
    return type(x), x


def query(q, read):
    if q == "constant":
        return False
    if q == "exists":
        return read("") is not None
    if q == "direct":
        return read("choice")
    route = read("choice")
    key = route if type(route) is str else q
    value = read(key)
    require(typed(read(key)) == typed(value), "inconsistent repeated read")
    if q == "alias":
        return value
    if type(value) is str:
        return read(value)
    return value if value is not None else read(q)


def verify(initial, steps):
    # Simulate a caller recycling the same two frame containers.
    delta, requests = {}, []
    pulled = 0

    def supply():
        nonlocal pulled
        for edits, ids in steps:
            delta.clear()
            delta.update(edits)
            requests[:] = ids
            pulled += 1
            yield delta, requests

    observed = []

    def instrument(q, read):
        observed.append(q)

        def record(k):
            v = read(k)
            observed.append((k, typed(v)))
            return v

        return query(q, record)

    state = initial.copy()
    original = initial.copy()
    stream = iter(run(instrument, initial, supply()))
    previous = []
    saved = {}
    require(pulled == 0 or bool(steps) and pulled == 1, "read ahead")
    for i, (edits, ids) in enumerate(steps, 1):
        for k, v in edits.items():
            if v is None:
                state.pop(k, None)
            else:
                state[k] = v

        # A direct oracle for answers, a separate scalar oracle for call traces.
        truth = [typed(query(q, state.get)) for q in ids]
        expected = []
        for q in ids:
            if q not in saved or any(typed(state.get(k)) != v
                                     for k, v in saved[q].items()):
                trace = saved[q] = {}
                expected.append(q)

                def lookup(k):
                    v = state.get(k)
                    trace[k] = typed(v)
                    expected.append((k, typed(v)))
                    return v

                query(q, lookup)
        result = next(stream)
        require(pulled == i, "wrong number of frames consumed")
        require(initial == original and edits == delta and ids == requests, "mutated input")
        require(type(result) is list and list(map(typed, result)) == truth, ("answer", i))
        require(observed == expected, ("last-read policy", i))
        observed.clear()
        # Disturb old outputs. Reusing one would clobber a retained list.
        result[:] = [i]
        previous.append(result)
    sentinel = object()
    require(next(stream, sentinel) is sentinel and not observed, "work after last frame")
    require(previous == [[i + 1] for i in range(len(steps))], "aliased output")
    return len(steps)


def main():
    ids = ["alias", "alias", "constant", "exists", "direct", "", "Ω"]
    initial = {"choice": "a", "a": 1, "b": 1}
    count = verify({}, [])
    # Equal answers after a branch switch still require a new trace.
    count += verify(initial, [
        ({}, ids), ({"choice": "b"}, ids), ({"b": 0}, ids), ({"a": 8}, ids),
        ({"b": None}, ids), ({"b": None}, ids), ({"b": b""}, ids),
        ({"b": ""}, ids), ({"": 0}, ids), ({}, ids), ({"": None}, []),
        ({"b": 0}, []), ({"b": ""}, []), ({}, ids), ({"": 0, "b": "a"}, ids),
        ({"a": b"", "b": None}, ids), ({"b": 1}, ids[::-1]), ({}, ids[::-1]),
    ])
    rng = Random(156907)
    keys = ids + ["choice", "a", "b", "λ", "\0"]
    values = keys + [None, None, b"", b"0", 0, -1, 2**80, 1, "0"]
    for _ in range(32):
        steps = []
        requests = []
        for _ in range(120):
            if rng.randrange(4) == 0:
                requests = rng.choices(keys, k=rng.randrange(15))
            delta = {rng.choice(keys): rng.choice(values)
                     for _ in range(rng.choice((0, 1, 1, 1, 2, 5, 10)))}
            steps.append((delta, requests))
        count += verify(initial, steps)
    print("Passed", count, "frames with exact outputs and call traces")


if __name__ == "__main__":
    main()
