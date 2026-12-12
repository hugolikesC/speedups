"""Validate the two telemetry streams using independent decision rules."""

import argparse
import random
from statistics import median
from time import process_time_ns

from cases import cases


def expected_status(service, state):
    limit = state.get("limit/" + service, state.get("default"))
    packet = state.get("now/" + service)
    if type(limit) is not int or limit < 0 or type(packet) is not bytes or not packet:
        return None

    def over(samples):
        # A discrete 95th percentile exceeds the limit precisely when
        # fewer than 19 out of every 20 observations meet it.
        good = sum(5 * x <= limit for x in samples)
        return 20 * good < 19 * len(samples)

    if not over(packet):
        return "ok"
    old = state.get("prev/" + service)
    return "sustained" if type(old) is bytes and over(old) else "watch"


def expected_direction(sign, state):
    # Score both options, including the farther one even when it cannot win.
    pair = sign.split(">", 1)
    if len(pair) != 2 or not all(pair):
        return None
    walk = state.get("walk/" + pair[0][0] + pair[1][0])
    options = []
    for i, name in enumerate(pair):
        extra = walk if i else 0
        packet = state.get("line/" + name)
        if type(extra) is not int or extra < 0 or type(packet) is not bytes:
            continue
        if len(packet) != 2 or packet[1] == 0:
            continue
        rounds = len(range(0, packet[0], packet[1]))
        pace = state.get("pace/" + name[0])
        if rounds and (type(pace) is not int or pace <= 0):
            continue
        options.append((extra + (rounds * pace if rounds else 0), i, name))
    return min(options)[2] if options else None


def probes(status, direction):
    # A single outlier is allowed in twenty observations, but not in nineteen.
    state = {"default": 200, "now/a": bytes([40] * 18 + [41])}
    assert status("a", state.get) == "watch"
    state["now/a"] = bytes([40] * 19 + [255])
    assert status("a", state.get) == "ok"
    state["now/a"] = bytes([40] * 18 + [41, 41])
    assert status("a", state.get) == "watch"
    state["prev/a"] = bytes([41])
    assert status("a", state.get) == "sustained"
    state["limit/a"] = 205
    assert status("a", state.get) == "ok"
    del state["limit/a"]
    assert status("a", state.get) == "sustained"
    state["now/a"] = "timeout"
    assert status("a", state.get) is None

    state = {
        "line/A0": bytes([5, 2]), "line/A1": bytes([1, 1]),
        "pace/A": 10, "walk/AA": 20,
    }
    reads = []

    def read(key):
        reads.append(key)
        return state.get(key)

    assert direction("A0>A1", read) == "A0"  # Tie at 30 seconds.
    assert reads.count("pace/A") == 2
    state["walk/AA"] = 19
    assert direction("A0>A1", read) == "A1"
    state["walk/AA"] = 30
    reads.clear()
    assert direction("A0>A1", read) == "A0" and "line/A1" not in reads
    del state["line/A0"]
    assert direction("A0>A1", read) == "A1"
    state["line/A1"] = bytes([0, 0])
    assert direction("A0>A1", read) is None
    state["line/A0"] = bytes([0, 1])
    del state["pace/A"]
    assert direction("A0>A1", read) == "A0"
    # A free walk to an empty counter needs no pace estimate for its hall.
    state = {
        "line/A0": bytes([1, 1]), "line/B0": bytes([0, 1]),
        "pace/A": 1, "walk/AB": 0,
    }
    assert direction("A0>B0", state.get) == "B0"


def direct(evaluate, initial, frames):
    state = initial.copy()
    read = state.get
    for delta, requests in frames:
        for k, v in delta.items():
            if v is None:
                state.pop(k, None)
            else:
                state[k] = v
        yield [evaluate(q, read) for q in requests]


def audit(case, reference):
    name, evaluate, initial, frames = case
    assert type(initial) is dict and type(frames) is list and len(frames) == 36
    assert all(type(k) is str and type(v) in (bytes, str, int) for k, v in initial.items())
    before = initial
    last = {}
    answers = []
    churn = []
    repeats = touched = switches = 0
    for delta, requests in frames:
        assert type(delta) is dict and type(requests) is list
        assert all(type(k) is str and (v is None or type(v) in (bytes, str, int))
                   for k, v in delta.items())
        state = {k: v for k, v in (before | delta).items() if v is not None}
        changed = {k for k in delta if state.get(k) != before.get(k)}
        churn.append(len(changed) / len(state.keys() | before.keys()))
        current = {}
        row = []
        for request in requests:
            assert type(request) is str
            keys = []

            def read(key):
                assert type(key) is str
                keys.append(key)
                return state.get(key)

            result = evaluate(request, read)
            assert result is None or type(result) is str
            assert result == reference(request, state)
            if request in last:
                old, trace = last[request]
                repeats += 1
                affected = not changed.isdisjoint(trace)
                touched += affected
                switches += result != old
                if not affected:
                    assert old == result and trace == keys
            current[request] = result, keys
            row.append(result)
        last, before = current, state
        answers.append(row)
    print(f"{name}  requests {sum(map(len, answers))}  median changed keys {median(churn):.1%}"
          f"  requests with changed inputs {touched}/{repeats}  answers changed {switches}/{repeats}")
    times = []
    for _ in range(7):
        t = process_time_ns()
        actual = list(direct(evaluate, initial, iter(frames)))
        times.append(process_time_ns() - t)
        assert actual == answers
        del actual
    print(f"  direct median {median(times) / 1e6:.3f} ms CPU  samples in microseconds",
          *(f"{v / 1000:g}" for v in times))


def check(seed):
    state = random.getstate()
    batches = list(cases(seed))
    assert [b[0] for b in batches] == ["g-latency", "g-signs"]
    probes(batches[0][1], batches[1][1])
    for batch, rule in zip(batches, (expected_status, expected_direction)):
        assert type(batch) is tuple and len(batch) == 4
        audit(batch, rule)
    assert batches == list(cases(seed))
    assert random.getstate() == state


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable checks.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=3179)
    check(parser.parse_args().seed)
