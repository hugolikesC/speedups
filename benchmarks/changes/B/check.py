"""Small differential checks for incremental evaluation on one-way streams."""

from itertools import product, zip_longest

from candidate import run


def _answer(request, read):
    if request == "fixed":
        return b"constant"
    if request == "blank":
        return None
    if request == "typed":
        return 0 if read("x") is None else False
    if request == "twice":
        return f"{read('x')!r}/{read('x')!r}"
    if request == "choice":
        return read("left") if read("gate") else read("right")
    if request == "path":
        selector = read("route")
        if type(selector) is str:
            link = read(selector)
            return read(link) if type(link) is str else link
        return read("binary" if type(selector) is bytes else "fallback")
    return read(request)


def _scenario(value):
    initial = {"left": value, "right": 1, "fallback": "", "binary": b""}
    queries = ["fixed", "path", "choice", "x", "typed", "twice", "path", "blank", ""]
    frames = [
        ({}, queries[:]),
        ({"x": None, "gate": 0, "route": "alias"}, queries[:]),
        ({"x": "", "alias": "left", "gate": 1}, queries[:]),
        ({"left": value, "x": b""}, queries[::-1]),
        ({"alias": "right", "x": None}, ["fixed", "fixed"]),
        ({"right": 5, "gate": None}, []),
        ({"right": b"new", "left": None}, []),
        ({}, queries[:]),
        ({"route": b"left", "binary": 0, "x": 0}, queries[:]),
        ({"route": "alias", "alias": "", "": "fresh"}, queries[:]),
        ({"": None}, queries[:]),
        ({"": b"again", "x": None}, queries[:]),
        ({"route": None, "fallback": 9}, queries[:]),
        ({}, []),
    ]
    return initial, frames


def _signature(values):
    return tuple((type(v), v) for v in values)


def _inputs(initial, frames):
    def mapping(data):
        return tuple((id(key), id(value)) for key, value in data.items())

    return mapping(initial), tuple((mapping(d), tuple(map(id, q))) for d, q in frames)


def verify(run):
    """Return the number of checked frames, including empty request lists."""
    active = None
    failure = None
    retained = {}

    def require(ok, message):
        nonlocal failure
        if not ok:
            failure = message
            raise AssertionError(message)

    def evaluate(request, read):
        # The observer checks the callback boundary. The answer itself depends
        # only on the request and the reads performed by _answer.
        require(active is not None and type(request) is str and request in active[1],
                "evaluation outside the current requests")
        state = active[0]

        def checked(key):
            got = read(key)
            want = state.get(key)
            require(type(got) is type(want) and got == want, "incorrect current read")
            return got

        return _answer(request, checked)

    def stream(initial, frames):
        nonlocal active
        state = initial.copy()
        shadow = [(d.copy(), q[:]) for d, q in frames]
        before = _inputs(initial, frames)
        inputs = {id(q) for _, q in frames}

        def forward():
            nonlocal active
            for live, (delta, requests) in zip(frames, shadow):
                require(active is None, "advanced before yielding a result")
                for k, v in delta.items():
                    if v is None:
                        state.pop(k, None)
                    else:
                        state[k] = v
                active = state, requests
                yield live

        end = object()
        output = run(evaluate, initial, forward())
        require(iter(output) is output, "expected an iterator")
        for _, requests in shadow:
            values = next(output, end)
            require(active is not None and active[1] is requests, "frame misalignment")
            require(type(values) is list, "expected a list for each frame")
            require(id(values) not in inputs and id(values) not in retained,
                    "output must be a fresh list")
            expected = _signature(_answer(q, state.get) for q in requests)
            require(_signature(values) == expected, "incorrect result types or values")
            require(_inputs(initial, frames) == before, "mutated input")
            retained[id(values)] = values, expected
            active = None
            yield 1
        require(next(output, end) is end, "extra output")
        require(_inputs(initial, frames) == before, "mutated input")

    # Alternate two live iterators using exactly the same callback and IDs.
    first = stream(*_scenario(42))
    second = stream(*_scenario(b"other"))
    count = sum(a + b for a, b in zip_longest(first, second, fillvalue=0))
    count += sum(stream({}, []))
    count += sum(stream({}, [({}, []), ({}, []), ({"x": "x"}, ["x"])]))

    # Changing branches can leave the answer unchanged. The next edit touches
    # only the newly selected leaf, after several frames of stable reads.
    initial = {f"item{i}": i for i in range(48)}
    wide = list(initial) + ["choice", "path", "fixed", "choice"]
    initial.update(gate=1, route="alias", alias="left", left=7, right=7)
    edits = [{} for _ in range(20)] + [
        {"gate": 0, "alias": "right"}, {"right": b"moved"},
        {"route": "missing"}, {"missing": "item3"}, {"item3": None},
        {"item3": "new"}, {"missing": "item4"}, {"item4": b"last"},
    ]
    count += sum(stream(initial, [(d, wide[:]) for d in edits]))

    # Exhaust short histories including unobserved edits, deletion of absent
    # keys, equal updates, type changes and a fresh read after a gap.
    for a, b, c in product((None, 0, 1, "0", b"0"), repeat=3):
        requests = ["x", "typed", "x", "twice"]
        count += sum(stream({}, [
            ({}, requests[:]),
            ({"x": a}, requests[:]),
            ({"x": b}, []),
            ({"x": c}, ["blank"]),
            ({}, requests[::-1]),
        ]))
    for values, expected in retained.values():
        require(_signature(values) == expected, "earlier output was changed")
    if failure is not None:
        raise AssertionError(failure)
    return count


def check_recycled_frames():
    """Reuse input containers and deliberately overwrite returned lists."""
    ids = [f"id{i}" for i in range(80)]
    initial = {f"id{i}": i for i in range(9000)}
    original = initial.copy()
    state = initial.copy()
    expected = None

    def query(name, read):
        target = read("redirect") if read(name) is None else name
        return read(target) if type(target) is str else None

    def frames():
        nonlocal expected
        delta, requests = {}, []
        for i in range(96):
            delta.clear()
            requests[:] = ids + ids[::3]
            if i % 24 == 0:
                delta["redirect"] = ids[-1]
                delta[ids[0]] = None
            elif i % 24 < 6:
                delta[ids[-1]] = i
            elif i % 24 < 12:
                delta.update((name, i) for name in ids[:32])
            elif i % 24 < 16:
                delta.update((name, None) for name in ids)
                requests.clear()
            else:
                delta[ids[i % len(ids)]] = b"restored"
                requests.reverse()
            for name, value in delta.items():
                if value is None:
                    state.pop(name, None)
                else:
                    state[name] = value
            expected = _signature(query(name, state.get) for name in requests)
            yield delta, requests

    count = 0
    for answers in run(query, initial, frames()):
        if type(answers) is not list or _signature(answers) != expected:
            raise AssertionError("bad answer for reused input containers")
        answers[:] = ["caller changed its list"]
        count += 1
    if count != 96 or initial != original:
        raise AssertionError("incorrect stream length or changed base")
    return count


def count_calls():
    """Report actual work for a stable request list with one edit per step."""
    ids = [f"slot{i}" for i in range(64)]
    initial = dict.fromkeys(ids, 0)
    changes = [({}, ids)] + [({ids[i]: i}, ids) for i in range(1, 24)]
    calls = 0

    def observed(request, read):
        nonlocal calls
        calls += 1
        return read(request)

    expected = [0] * len(ids)
    outputs = list(run(observed, initial, iter(changes)))
    if len(outputs) != len(changes):
        raise AssertionError("missing or extra single-edit frame")
    for i, actual in enumerate(outputs):
        expected[i] = i
        if _signature(actual) != _signature(expected):
            raise AssertionError("incorrect single-edit result")
    return calls, len(ids) * len(changes)


if __name__ == "__main__":
    frames_checked = verify(run) + check_recycled_frames()
    print(f"Passed {frames_checked} generated frames.")
    measured, direct = count_calls()
    print(f"Single-edit example used {measured} evaluations for {direct} positions.")
