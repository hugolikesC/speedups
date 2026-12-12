"""Small executable contract, plus replay and input preservation checks."""
from __future__ import annotations

from collections import Counter
from random import Random

from controls import CONTROLS


def require(condition, message):
    if not condition:
        raise ValueError(message)


def same(a, b):
    return (type(a) is list and len(a) == len(b)
            and all(type(x) is type(y) and x == y for x, y in zip(a, b)))


def expected(evaluate, initial, frames):
    """Independent reference. Represent absence by actually removing a key."""
    state = dict(initial)
    outputs = []
    for delta, requests in frames:
        for k, value in delta.items():
            if value is None:
                state.pop(k, None)
            else:
                state[k] = value
        outputs.append([evaluate(k, state.get) for k in requests])
    return outputs


def inspect_run(run, evaluate, initial, frames, outputs):
    saved_initial = initial.copy()
    saved_frames = [(d.copy(), list(r)) for d, r in frames]
    state, calls, reads, index = initial.copy(), 0, 0, -1
    pending = False
    allowed = set()
    seen = []
    count = Counter()

    def feed():
        nonlocal pending, index, allowed
        for offset, (delta, requests) in enumerate(frames):
            require(not pending, "lookahead")
            index = offset
            pending = True
            allowed = set(requests)
            state.update(delta)
            yield delta, requests
        require(not pending, "lookahead past last frame")

    def traced(k, read):
        nonlocal calls
        require(pending and type(k) is str and k in allowed, "unrequested evaluation")
        count[index, k] += 1
        calls += 1

        def watched(field):
            nonlocal reads
            value = read(field)
            actual = state.get(field)
            require(type(value) is type(actual) and value == actual, "stale read")
            reads += 1
            return value
        return evaluate(k, watched)

    iterator = run(traced, initial, feed())
    require(iter(iterator) is iterator, "return an iterator")
    for j, values in enumerate(outputs):
        actual = next(iterator)
        require(pending and index == j, "consumption")
        pending = False
        require(same(actual, values), "output differs")
        seen.append(actual)
    sentinel = object()
    require(next(iterator, sentinel) is sentinel, "extra frames")
    require(len(set(map(id, seen))) == len(seen), "recycled output list")
    require(all(same(x, y) for x, y in zip(seen, outputs)), "mutated answers")
    require(initial == saved_initial and frames == saved_frames, "changed input")
    return calls, reads


def sample(request, read):
    if request == "constant":
        return False
    if request == "missing":
        return read("")
    if request == "present":
        return read("choice") is not None
    key = read("choice")
    if key is None:
        key = "left"
    result = read(key)
    if result is not None:
        require(type(read(key)) is type(result), "unstable value")
        return result
    return read(request)


def traces():
    yield {}, []
    yield {}, [({}, []), ({"absent": None}, [])]
    ids = ["constant", "x", "missing", "present", "x"]
    yield {"x": b"x"}, [(d, ids[:]) for d in (
        {}, {"choice": "right", "right": 0}, {"choice": "left", "": 0, "left": b""},
        {"left": None, "": None, "right": "0"}, {"choice": None}, {})]
    rng = Random(67283)
    for _ in range(50):
        steps = []
        for _ in range(rng.randrange(4, 70)):
            keys = rng.sample(["", "left", "right", "x", "y", "z"], rng.randrange(7))
            delta = {k: rng.choice([None, b"", "0", b"0", 0, 2, "ς", 10**30]) for k in keys}
            if rng.random() < 0.5:
                delta["choice"] = rng.choice([None, "", "right", "left", "z"])
            steps.append((delta, rng.choices(ids + ["z", "y"], k=rng.randrange(10))))
        yield {"left": 0, "choice": "left"}, steps


def audit(run):
    streams = nframes = outputs = calls = reads = 0
    for initial, frames in traces():
        truth = expected(sample, initial, frames)
        c, r = inspect_run(run, sample, initial, frames, truth)
        calls += c
        reads += r
        streams += 1
        nframes += len(frames)
        outputs += sum(map(len, truth))
    return dict(streams=streams, frames=nframes, outputs=outputs, evaluations=calls, reads=reads)


def main():
    for name, run in CONTROLS.items():
        print(name, audit(run))
    ids = ["x", "x"]
    edits = [{}, {"ignored": 9}, {"choice": "right"}, {"left": 5},
             {"right": 2}, {"right": 2}, {"right": None}, {"right": None}]
    frames = [(d, ids.copy()) for d in edits]
    initial = {"left": 1}
    truth = expected(sample, initial, frames)
    calls, _ = inspect_run(CONTROLS["indexed"], sample, initial, frames, truth)
    require(calls == 4, "wrong number of invalidations")
    print("Branch changes, hidden keys, deletions and no-op writes passed")


if __name__ == "__main__":
    main()
