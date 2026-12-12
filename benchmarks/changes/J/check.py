"""Independent arithmetic oracles and replay checks for the two streams."""
from itertools import product
from math import prod

from cases import cartons, cases, yield_ppm


def carton_oracle(item, state):
    # Generated stock records have a group, target and nonnegative arrivals.
    have = state["stock/" + item] + state.get("due/" + item, 0)
    goal = state["target/" + item]
    size = state.get("override/" + item, state["pack/" + state["group/" + item]])
    if have >= goal:
        return 0
    if size == "hold":
        return None
    # Directly search for the first feasible order on these small quantities.
    return next(i for i in range(1, goal - have + 1) if have + i * size >= goal)


def tray_oracle(tray, state):
    # Full distribution of successes, one independent integer per degree.
    need = state["need/" + tray]
    pending = state["pending/" + tray]
    if need <= 0:
        return 1_000_000
    if need > len(pending):
        return 0
    coeff = [1]
    for lot in pending:
        p = state.get("rate/" + str(lot))
        if p is None:
            return None
        coeff = [(1000 - p) * x + p * y for x, y in zip(coeff + [0], [0] + coeff)]
    total = sum(coeff)
    assert total == 1000**len(pending)
    return sum(coeff[need:]) * 1_000_000 // total


def valid_dict(data, edits=False):
    assert type(data) is dict
    for key, value in data.items():
        assert type(key) is str
        assert type(value) in (int, bytes, str) or (edits and value is None)


def observed(evaluate, request, state):
    trace = []

    def read(key):
        assert type(key) is str
        value = state.get(key)
        trace.append((key, value))
        return value

    return evaluate(request, read), trace


def replay(evaluate, oracle, initial, frames):
    valid_dict(initial)
    assert type(frames) is list
    state = initial.copy()
    last = {}
    calls = changed = stable = 0
    for frame, (delta, requests) in enumerate(frames):
        valid_dict(delta, True)
        assert type(requests) is list
        for key, value in delta.items():
            if value is None:
                state.pop(key, None)
            else:
                state[key] = value
        for request in requests:
            assert type(request) is str
            answer, trace = observed(evaluate, request, state)
            expected = oracle(request, state)
            assert type(answer) is type(expected) and answer == expected
            if request in last:
                prev, old, reads = last[request]
                if all(state.get(k) == v for k, v in reads):
                    assert trace == reads and answer == old
                    stable += prev < frame
                changed += [k for k, _ in reads] != [k for k, _ in trace]
            last[request] = frame, answer, trace
            calls += 1
    assert changed and stable
    return calls


def tiny_trays():
    # Enumerate every outcome for every sequence of up to four items.
    rates = (0, 13, 503, 1000)
    state = {"rate/" + str(i): p for i, p in enumerate(rates)}
    for n in range(5):
        for lots in product(range(4), repeat=n):
            state["pending/x"] = bytes(lots)
            counts = [0] * (n + 1)
            for flags in product((0, 1), repeat=n):
                mass = prod(rates[i] if ok else 1000 - rates[i] for i, ok in zip(lots, flags))
                counts[sum(flags)] += mass
            for k in range(n + 2):
                state["need/x"] = k
                value = sum(counts[k:]) * 1_000_000 // 1000**n
                assert yield_ppm("x", state.get) == tray_oracle("x", state) == value
    for lots in (bytes(24), bytes([3]) * 24, bytes(range(4)) * 6):
        state["pending/x"] = lots
        for k in range(26):
            state["need/x"] = k
            assert yield_ppm("x", state.get) == tray_oracle("x", state)


def edges():
    # Removing an override leaves the carton count unchanged. Later an
    # inbound shipment hides a pack-size change until it is cancelled.
    s = {"stock/a": 6, "target/a": 15, "group/a": "g", "pack/g": 4, "override/a": 4}
    frames = [
        ({}, ["a"]), ({"override/a": None}, []), ({}, ["a", "a"]),
        ({"pack/g": 5}, ["a"]), ({"due/a": 9}, ["a"]),
        ({"pack/g": 3}, ["a"]), ({"due/a": None}, ["a"]),
    ]
    assert replay(cartons, carton_oracle, s, frames) == 7
    result, trace = observed(cartons, "a", s)
    assert result == 3 and ("pack/g", 4) not in trace
    del s["override/a"]
    result, trace = observed(cartons, "a", s)
    assert result == 3 and ("pack/g", 4) in trace
    s["override/a"] = "hold"
    assert cartons("a", s.get) is None
    s["due/a"] = 9
    assert cartons("a", s.get) == 0
    assert cartons("unknown", s.get) is None
    assert yield_ppm("unknown", s.get) is None
    s = {"need/x": 2, "pending/x": bytes([7, 7]), "rate/7": 500}
    answer, trace = observed(yield_ppm, "x", s)
    assert answer == 250_000 and trace.count(("rate/7", 500)) == 2
    del s["rate/7"]
    assert yield_ppm("x", s.get) is None
    for bad in (b"bad", 1001, -1, "paused"):
        s = {"need/x": 1, "pending/x": bytes(1), "rate/0": bad}
        assert yield_ppm("x", s.get) is None


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    edges()
    tiny_trays()
    count = 0
    for seed in (0, 91, 2**61 + 73):
        streams = list(cases(seed))
        assert [s[0] for s in streams] == ["j-cartons", "j-tray-yield"]
        for (_, evaluate, initial, frames), oracle in zip(streams, (carton_oracle, tray_oracle)):
            count += replay(evaluate, oracle, initial, frames)
        assert streams == list(cases(seed))
    print(f"Passed {count} requests across three seeds, read traces and arithmetic edge cases.")


if __name__ == "__main__":
    main()
