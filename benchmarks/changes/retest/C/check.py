"""Independent semantic checks and direct replay of the two generated streams."""

from ast import literal_eval
from collections import Counter, defaultdict
import random
from statistics import median
import sys
from time import perf_counter_ns

if __package__:
    from .cases import cases
else:
    from cases import cases


def _valid(mapping, allow_delete=False):
    assert type(mapping) is dict
    for k, v in mapping.items():
        assert type(k) is str
        assert type(v) in (str, int, bytes) or (allow_delete and v is None)


def _read_frame(evaluate, state, requests, paths):
    answers = []
    for req in requests:
        keys = []

        def read(k):
            assert type(k) is str
            keys.append(k)
            return state.get(k)

        y = evaluate(req, read)
        assert y is None or type(y) in (str, int, bytes, bool)
        paths[req].add(frozenset(keys))
        answers.append(y)
    return answers


def _retention_expected(state, dataset):
    base = "dataset/" + dataset + "/"
    if not state[base + "enabled"]:
        return None
    source = base + "policy"
    if source not in state:
        source = "preset/" + state[base + "profile"]
    # Complete generated JSON documents contain only strings and integers.
    # Parse that subset independently, including the unfinished edit.
    try:
        plan = literal_eval(state[source])
    except (SyntaxError, ValueError):
        return "invalid policy"
    per_copy = state[base + "daily_mib"] * plan["days"]
    return state["limit/" + plan["tier"]] - sum([per_copy] * plan["copies"])


def _retention(evaluate, initial, frames):
    state = initial.copy()
    paths = defaultdict(set)
    duplicates = invalid = 0
    for delta, requests in frames:
        state.update(delta)
        state = {k: v for k, v in state.items() if v is not None}
        answers = _read_frame(evaluate, state, requests, paths)
        expected = [_retention_expected(state, req) for req in requests]
        assert answers == expected
        assert all(type(x) is type(y) for x, y in zip(answers, expected))
        duplicates += len(requests) - len(set(requests))
        invalid += answers.count("invalid policy")
    assert duplicates and invalid == 5
    assert sum(len(sets) >= 4 for sets in paths.values()) >= 5

    # Check missing inputs, an invalid field type and exact zero headroom.
    test = {"dataset/a/enabled": 1, "dataset/a/profile": "x"}
    assert evaluate("a", test.get) == "missing policy"
    test["preset/x"] = '{"days":true,"copies":1,"tier":"local"}'
    assert evaluate("a", test.get) == "invalid policy"
    test["preset/x"] = '{"days":4,"copies":2,"tier":"local"}'
    assert evaluate("a", test.get) == "missing capacity"
    test.update({"dataset/a/daily_mib": 10, "limit/local": 80})
    value = evaluate("a", test.get)
    assert type(value) is int and value == 0


def _build(evaluate, initial, frames):
    # Reconstruct the schedule from completed artifacts, using set inclusion
    # for eligibility and a separate prefix of ready jobs for each pool.
    state = initial.copy()
    pools = {k[5:]: v for k, v in initial.items() if k.startswith("pool/")}
    limits = {k[5:]: v for k, v in initial.items() if k.startswith("free/")}
    needs = {job: set(initial["needs/" + job].split()) for job in pools}
    pending = list(pools)
    paths = defaultdict(set)
    running, done = {}, set()
    for tick, (delta, requests) in enumerate(frames):
        assert requests == pending
        state.update(delta)
        finished = {k[6:] for k in delta if k.startswith("built/")}
        for job in finished:
            started = running.pop(job)
            assert state["built/" + job] == 1 and 1 <= tick - started <= 5
        done.update(finished)
        busy = Counter(pools[job] for job in running)
        free = {pool: n - busy[pool] for pool, n in limits.items()}
        assert all(state["free/" + p] == n >= 0 for p, n in free.items())
        ready = [job for job in pending if needs[job] <= done and free[pools[job]]]
        allowed = set(ready)
        answers = _read_frame(evaluate, state, requests, paths)
        assert all(x is (job in allowed) for job, x in zip(requests, answers))
        for pool, seats in free.items():
            selected = [job for job in ready if pools[job] == pool][:seats]
            running.update(dict.fromkeys(selected, tick))
        pending = [job for job in pending if job not in running]
    assert not running and not pending and done == set(pools)
    assert any(len(sets) >= 3 for sets in paths.values())
    assert evaluate("unknown", state.get) is False


def _direct(evaluate, initial, frames):
    state, outputs = initial.copy(), []
    for delta, requests in iter(frames):
        for k, v in delta.items():
            if v is None:
                state.pop(k, None)
            else:
                state[k] = v
        read = state.get
        outputs.append([evaluate(req, read) for req in requests])
    return outputs


def check(seed):
    rng_state = random.getstate()
    streams = list(cases(seed))
    assert [s[0] for s in streams] == ["c-retention", "c-build-gates"]
    for case, verify in zip(streams, (_retention, _build)):
        assert type(case) is tuple and len(case) == 4
        name, evaluate, initial, frames = case
        assert type(name) is str and callable(evaluate)
        _valid(initial)
        assert type(frames) is list and frames
        for frame in frames:
            assert type(frame) is tuple and len(frame) == 2
            delta, requests = frame
            _valid(delta, True)
            assert type(requests) is list and all(type(r) is str for r in requests)
        verify(evaluate, initial, frames)
        reference = _direct(evaluate, initial, frames)
        times = []
        for _ in range(7):
            start = perf_counter_ns()
            output = _direct(evaluate, initial, frames)
            times.append((perf_counter_ns() - start) / 1e6)
            assert output == reference
            del output
        count = sum(map(len, reference))
        print(f"{name}  seed {seed}  {len(frames)} frames  {count} requests  "
              f"direct median {median(times):.3f} ms")
    assert streams == list(cases(seed))
    assert random.getstate() == rng_state


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    for arg in sys.argv[1:] or ["41"]:
        check(int(arg))
    print("All checks passed")
