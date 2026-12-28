"""Check the gate against exact single-index dynamic programming."""

from itertools import product

from experiment import BUILD, DIRECT, USE, Gate, Signal, Walk, Routes
from experiment import adaptive, baseline, example, patterns


def audit(trace):
    # Entries are (key, lifetime price, nonnegative saving). Costs exclude
    # the common per-query floor. Postpone any offline build until first use.
    offline = {None: 0}
    gate = Gate()
    direct = online = 0
    for key, b, s in trace:
        install = min(offline.values()) + b
        offline = {r: c + (0 if key == r else s) for r, c in offline.items()}
        offline[key] = min(offline.get(key, install), install)

        direct += s
        owner = gate.owner
        decision = gate.choose(key, s, b)
        if decision == BUILD:
            assert gate.owner == key
            online += b
        elif decision == DIRECT:
            assert gate.owner == owner
            online += s
        else:
            assert decision == USE and gate.owner == owner == key
    opt = min(offline.values())
    assert opt <= online <= min(3*opt, 2*direct), (direct, online, opt)
    return direct, online, opt


def kernels(app, stream):
    actual, bill = adaptive(app, iter(stream))
    assert actual == baseline(app, stream)
    trace = []
    floor = 0
    for key, version, q in stream:
        d, h, b = app.prices(len(version), q)
        floor += min(d, h)
        trace.append((key, b, max(0, d - h)))
    direct, online, opt = audit(trace)
    assert direct + floor == bill.baseline
    assert online + floor == bill.work()
    return bill.baseline, bill.work(), opt + floor


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    alphabet = ((0, 1, 1), (1, 3, 1), (1, 3, 5), (2, 4, 2), (2, 4, 1))
    checked = 0
    for length in range(7):
        for trace in product(alphabet, repeat=length):
            audit(trace)
            checked += 1
    print("bounded traces", checked)
    print("case / direct / online / offline optimum")

    a, b = (0, 100, 1), (1, 100, 1)
    assert audit([a]*100) == (100, 199, 100)
    for name, trace in (
        ("stop", [a]*100),
        ("flip", [a]*100 + ([b]*200 + [a]*200)*25),
        ("protect", [(0, 1000, 1000)] + [(1, 1, 1), (0, 1000, 1000)]*32),
        ("stale", [(0, 1000, 1000)] + [(1, 1, 1)]*1000),
    ):
        print(name, *audit(trace))

    for app in (Signal, Routes, Walk):
        for name, keys in patterns():
            print(app.__name__, name, *kernels(app, example(app, keys)))

    # Actual prefix index admitted on the last query, then discarded.
    data = tuple(range(33))
    stream = [(0, data, (i % 31, i % 31 + 3)) for i in range(101)]
    assert kernels(Signal, stream) == (303, 403, 303)
    print("short intervals", *kernels(Signal, stream))

    # Zero or negative savings should not displace a useful index.
    graph = (2, 0, 1)
    cheap = [(i + 1, graph, (0, i)) for i in (0, 1, 2, 3)]
    stream = [(0, graph, (1, 255))] + cheap + [(0, graph, (2, 255))]
    assert kernels(Walk, stream) == (516, 138, 138)


if __name__ == "__main__":
    main()
