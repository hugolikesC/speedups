"""Verify the stale-answer witnesses and count work on correct streams."""

if __package__:
    from .cases import comparisons
    from .witness import METHODS, counters, dashboard, differences, replay, run, source_digest, verify
else:
    from cases import comparisons
    from witness import METHODS, counters, dashboard, differences, replay, run, source_digest, verify


ORIGINAL = "58a0b7836eec7bd7d9bbbbee81caa8d55916e4382422fab5d2aa5f0e96f93581"


def typed_errors(mismatches):
    return [(i, j, type(want), want, type(got), got) for i, j, want, got in mismatches]


def routed(request, read):
    tag = read(request)
    return read("rate/" + tag if type(tag) is str else "fallback")


def typed(request, read):
    v = read(request)
    return bool(v) if type(v) is bytes else v


def reproducers():
    yield "dashboard", dashboard(), (4, 1, 5, None)
    yield "counters", counters(), (6, 1, 3, 2)
    # Replace the empty request list by a different page.
    evaluate, state, frames = dashboard()
    frames[1][1].extend(f"new/{i}" for i in range(16))
    yield "other page", (evaluate, state, frames), (4, 1, 5, None)
    # A deletion changes a read path. The branch first used "blue".
    _, _, frames = counters()
    initial = {"a": "blue", "b": "blue", "rate/blue": 8, "rate/red": 6, "fallback": 1}
    for (delta, _), new in zip(frames[1:4], ("red", "blue", None)):
        delta["a"] = new
    frames[-1][0]["b"] = "red"
    yield "new branch", (routed, initial, frames), (6, 1, 1, 8)
    # Equality alone cannot tell int(0) from False.
    _, _, frames = counters()
    frames[2][0]["a"], frames[3][0]["a"] = 0, b""
    yield "new type", (typed, {}, frames), (6, 1, False, 0)


def inspect(method, case):
    """Untimed audit. Instrumentation can affect clock-based admission."""
    evaluate, initial, frames = case
    original = initial.copy(), [(d.copy(), ids.copy()) for d, ids in frames]
    state = initial.copy()
    active, allowed = -1, 0
    calls = reads = 0

    def feed():
        nonlocal active
        for i, (delta, ids) in enumerate(frames):
            assert i == allowed
            active = i
            for key, value in delta.items():
                if value is None:
                    state.pop(key, None)
                else:
                    state[key] = value
            yield delta, ids
        assert allowed == len(frames)
        active = -1

    def checked(request, read):
        nonlocal calls
        assert active == allowed and request in frames[active][1]
        calls += 1

        def observe(k):
            nonlocal reads
            reads += 1
            got, want = read(k), state.get(k)
            assert type(got) is type(want) and got == want
            return got

        return evaluate(request, observe)

    stream = method(checked, initial, feed())
    assert iter(stream) is stream
    expected, actual = [], []
    for i, (_, requests) in enumerate(frames):
        actual.append(next(stream))
        assert active == i
        expected.append([evaluate(q, state.get) for q in requests])
        allowed += 1
    end = object()
    assert next(stream, end) is end and active == -1
    assert (initial, frames) == original
    return verify(actual, expected), calls, reads


def check_pair(left, right):
    """Compare complete direct answers by ID, allowing ticket reordering."""
    name, fn, state, frames = left
    _, other_fn, other, other_frames = right
    assert fn is other_fn and len(frames) == len(other_frames)
    assert (state | {"ready": 1} if name == "p-opening" else state) == other
    a = replay(METHODS["direct"], left[1:])
    b = replay(METHODS["direct"], right[1:])
    for i, ((edits, ids), (updates, keys)) in enumerate(zip(frames, other_frames)):
        assert len(edits) == len(updates)
        assert sorted(ids) == sorted(keys) and len(set(ids)) == len(ids)
        if name in ("p-tickets", "p-opening"):
            assert edits == updates
        if name == "p-opening" and not i:
            assert a[i] == [None] * len(ids) and all(type(v) is int for v in b[i])
        else:
            assert {k: (type(v), v) for k, v in zip(ids, a[i])} == {
                k: (type(v), v) for k, v in zip(keys, b[i])}


def check():
    if not __debug__:
        raise RuntimeError("Run checks without -O")
    digest = source_digest()
    original = digest == ORIGINAL
    print("E source", digest)
    for name, case, mismatch in reproducers():
        observed = differences(case)
        expected = [mismatch] if original else []
        assert typed_errors(observed) == typed_errors(expected), (name, observed)
        for method in METHODS.values():
            defects = inspect(method, case)[0]
            assert typed_errors(defects) == typed_errors(expected if method is run else [])
        print(name, "reproduced mismatch" if observed else "correct", observed)

    counts = {
        "p-tariffs": (1380, 40, 700), "p-neighbor": (1380, 40, 40),
        "p-tickets": (640, 268, 640), "p-summaries": (640, 268, 268),
        "p-history": (6492, 6, 2166), "p-archive": (6492, 6, 6),
    }
    print("Untimed evaluations/reads for direct, validate, E")
    for seed in (399989, 771217):
        streams = list(comparisons(seed))
        assert len(streams) == 8
        for left, right in zip(streams[::2], streams[1::2]):
            check_pair(left, right)
        for name, *case in streams:
            work = []
            for method in METHODS.values():
                defects, calls, reads = inspect(method, case)
                assert not defects, (seed, name, method.__name__, defects[:1])
                work.append((calls, reads))
            if original and name in counts:
                assert tuple(c for c, _ in work) == counts[name]
            print(seed, name, *(f"{c}/{r}" for c, r in work))


if __name__ == "__main__":
    check()
