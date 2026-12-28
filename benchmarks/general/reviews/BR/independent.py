"""Sliding all windows of several widths over the same signed event stream."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate, chain, combinations_with_replacement, islice, product, repeat
from operator import sub
from random import Random
from sys import argv


def direct(score, key, cuts, widths):
    return [list(map(score, repeat(key), cuts, cuts[w:])) for w in widths]


def _project(prefix, widths, dropped):
    return [list(map(sub, prefix[w - dropped:], prefix)) for w in widths]


def dense(score, key, cuts, widths):
    """Competitor 1. Build all bin prefixes once, even for many widths."""
    gaps = map(score, repeat(key), cuts, islice(cuts, 1, None))
    return _project(list(accumulate(gaps, initial=0)), widths, 0)


def records(data, cuts, widths):
    """Competitor 2. Build all record prefixes once and gather endpoints."""
    get = list(accumulate(data, initial=0)).__getitem__
    return [list(map(sub, map(get, cuts[w:]), map(get, cuts))) for w in widths]


def shared(score, key, cuts, widths, fallback=None):
    """Retain exactly the boundary indices needed by the narrowest width."""
    n = len(cuts) - 1
    if fallback is not None and len(widths) == 1 and widths[0] in (1, n):
        return direct(score, key, cuts, widths)
    first = min(widths)
    q = len(cuts) - first
    if fallback is not None:
        if cuts[0] == cuts[q - 1] and cuts[first] == cuts[-1]:
            value = score(key, cuts[0], cuts[-1])
            return [[value] * (len(cuts) - w) for w in widths]
        if cuts[-1] - cuts[0] <= min(n, 2 * q - 1):
            return fallback(key, cuts, widths)
    if first <= q:
        return dense(score, key, cuts, widths)
    # The same omitted middle and the same index correction serve every width.
    tail = cuts[first:]
    left = chain(islice(cuts, q), tail)
    right = chain(islice(cuts, 1, q), tail)
    prefix = list(accumulate(map(score, repeat(key), left, right), initial=0))
    return _project(prefix, widths, first - q)


def net(events, left, right):
    return sum(events[left:right])


class Meter:
    def __init__(self):
        self.calls = self.visits = 0

    def __call__(self, data, left, right):
        self.calls += 1
        self.visits += right - left
        return net(data, left, right)


def sample(seed, n, widths, spread):
    rng = Random(seed)
    sizes = [int(rng.random() * spread) if spread else int(rng.random() < 1 / 64)
             for _ in range(n)]
    cuts = tuple(accumulate(sizes, initial=0))
    raw = bytes((int(rng.random() * 31) - 15) % 256 for _ in range(cuts[-1]))
    return memoryview(raw).cast("b"), cuts, widths


def cases():
    yield "long", sample(37, 2048, (2025, 2046, 2017, 2039, 2032, 2048), 17)
    yield "mixed", sample(83, 128, (111, 9, 125, 63, 19), 65)
    yield "sparse", sample(149, 512, (480, 507, 512), 0)
    yield "single", sample(211, 256, (1,), 4)
    data, _, widths = sample(277, 512, (480, 507, 512, 480), 17)
    yield "concentrated", (data, (0,) * 257 + (len(data),) * 256, widths)


def exhaustive():
    data = memoryview(bytes((7, 252, 3))).cast("b")
    tested = 0
    for n in range(1, 7):
        for inside in combinations_with_replacement(range(4), n - 1):
            cuts = (0,) + inside + (3,)
            for a, b in product(range(1, n + 1), repeat=2):
                widths = (a, b)
                expected = [[sum(data[cuts[i]:cuts[i + w]]) for i in range(n + 1 - w)]
                            for w in widths]
                actual = shared(net, data, cuts, widths)
                assert actual == expected and actual[0] is not actual[1]
                selected = shared(net, data, cuts, widths, records)
                assert selected == expected and selected[0] is not selected[1]
                assert dense(net, data, cuts, widths) == records(data, cuts, widths) == expected
                tested += 1
    return tested


def demo(previous=None):
    saved = []
    for name, (data, cuts, widths) in cases():
        total, n = len(data), len(cuts) - 1
        replies = sum(n + 1 - w for w in widths)
        p = min(n, 2 * (n + 1 - min(widths)) - 1)
        expected = direct(net, data, cuts, widths)
        print(name, "bins/events/replies/active gaps", n, total, replies, p)
        paths = [("direct", direct), ("dense", dense), ("shared", shared)]
        if previous is not None:
            def old(score, key, x, ws):
                return [previous.queued(score, key, x, w, 256) for w in ws]
            paths.append(("previous", old))
            names = {previous.coalesced: "M", previous.direct: "D", previous.repeated: "R"}
            print("previous routes", "".join(names[previous.choose(cuts, w, 256)]
                                             for w in widths))
        for label, run in paths:
            meter = Meter()
            answers = run(meter, data, cuts, widths)
            assert answers == expected
            if label in ("dense", "shared"):
                assert meter.visits == total
                assert meter.calls == (n if label == "dense" else p)
            saved.append((answers, expected))
            print(label, "interval calls/event visits", meter.calls, meter.visits)

        indexed = records(data, cuts, widths)
        assert indexed == expected
        print("records visits/endpoint reads", total, 2 * replies)
        meter = Meter()
        selected = shared(meter, data, cuts, widths, records)
        assert selected == shared(net, data, cuts, widths, records) == expected
        assert len(selected) == len(widths) and sum(map(len, selected)) == replies
        saved.extend(((indexed, expected), (selected, expected)))
        print("selected calls/event visits", meter.calls, meter.visits if meter.calls else total)
        data.release()
    assert all(actual == expected for actual, expected in saved)
    print("saved outputs", len(saved), "exhaustive queues", exhaustive())


if __name__ == "__main__":
    frozen = None
    if len(argv) > 1:
        src = spec_from_file_location("previous", argv[1])
        frozen = module_from_spec(src)
        src.loader.exec_module(frozen)
    demo(frozen)
