"""Run complete differential checks on the two inspected modules."""

import importlib.util
from itertools import chain, product
from random import Random
import sys

import improved as candidate


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(payload):
    kind, x, size, data, requests = payload
    end = max(chain.from_iterable(requests), default=0)
    history = [x]
    for j in range(end):
        if kind == "smooth":
            x = (x + data[j]) // 2
        elif kind == "stock":
            x = max(0, min(x + data[0][j], size) - data[1][j])
        else:
            x = min(data[j], max(x, data[j] + 1 - size))
        history.append(x)
    if kind == "viewport":
        history = [(p, p + size) for p in history]
    render = bytes if kind == "smooth" else tuple
    return tuple(render(history[t] for t in group) for group in requests)


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return a == b


def diagnostic(tag, payload, expected):
    """Separate rerun to report branch decisions, outside all five solvers."""
    kind, x, size, data, requests = payload
    if kind == "smooth":
        plain = candidate._smooth(x, data, requests)
    elif kind == "viewport":
        plain = candidate._viewport(x, size, data, requests)
    else:
        plain = candidate._stock(x, size, data, requests)
    points = sorted(set(chain.from_iterable(requests)))
    report = (f"{tag} requested={sum(map(len, requests))} distinct={len(points)} "
              f"end={points[-1]} ordered_fallback={plain is None}")
    if plain is not None:
        assert exact(plain, expected)
    elif kind == "stock":
        values = {0: x}
        stop, level = candidate._pack(x, size, data, points, values)
        assert (level,) == reference((kind, x, size, data, ((stop,),)))[0]
        for group, answer in zip(requests, expected):
            for t, value in zip(group, answer):
                if t <= stop:
                    assert values[t] == value
        # Independent length of the prefix on which raw addition works.
        clean = 0
        for a, b in zip(*data):
            if clean == points[-1] or x + a > size or x + a < b:
                break
            x += a - b
            clean += 1
        report += f" packed_prefix={stop} clip_free_from_zero={clean}"
    print(report)


def examples():
    for kind, size, data in (("smooth", 255, b""), ("stock", 0, (b"", b"")),
                             ("viewport", 256, b"")):
        for requests in ((), ((),), ((), (0, 0), (), (0,))):
            yield kind, 0, size, data, requests

    tiny = ((3, 1, 0, 3), (), (1, 2), (2, 3, 1))
    for seq in product((0, 1, 127, 254, 255), repeat=3):
        events = bytes(seq)
        for height in (1, 2, 64, 128, 255, 256):
            for x in (0, 256 - height):
                yield "viewport", x, height, events, tiny
        yield "smooth", seq[2], 255, events, tiny
    for seq in product((0, 1, 2, 255), repeat=4):
        flows = bytes(seq[:2]), bytes(seq[2:])
        for cap in (0, 1, 2, 255, 256):
            for x in (0, cap):
                yield "stock", x, cap, flows, ((2, 0, 2), (), (1, 2, 1))

    requests = ((2, 963, 0, 64), (), (9, 8, 65, 961, 3, 962), (963, 963))
    for x in (0, 76, 77, 78, 255):
        yield "smooth", x, 255, bytes([77]) * 963, requests
    # Repeated pixel p makes the carry threshold itself equal to p.
    # Exercise both neighboring initial states on both sides of the budget.
    for p in range(1, 256):
        for x in (p - 1, p):
            yield ("smooth", x, 255, bytes([p]) * 65,
                   ((64, 0, 8, 9, 10, 0, 65), (65, 1), ()))
    for h in (1, 4, 128, 190, 255, 256):
        yield "viewport", 256 - h, h, bytes([127, 128, 129]) * 321, requests

    # The virtual post levels meet both guard edges and cross them by one.
    # Prefixes also force positive and negative quotient/remainder cases.
    for drift in (-143, -113, -112, -111, 0, 111, 112, 113, 143):
        walk = b"\0" * 600 + bytes([1]) * abs(drift) + bytes(363 - abs(drift))
        flows = (walk, bytes(963)) if drift > 0 else (bytes(963), walk)
        for cap in (9, 120, 240, 255, 256, 2**80):
            yield "stock", cap // 2, cap, flows, requests
    for quantity in (0, 8, 31, 32, 255):
        flow = bytes([quantity]) * 963
        for cap in (0, 12, 32, 255, 256, 2**80):
            yield "stock", cap, cap, (flow, flow), requests

    # Contradictory offset bounds in a middle interval, followed by a long
    # flat tail that cannot reveal which boundary was hit last.
    a = bytes(173) + bytes([8, 0, 9]) + bytes(787)
    b = bytes(173) + bytes([0, 9, 0]) + bytes(787)
    for flows in ((a, b), (b, a)):
        yield "stock", 4, 8, flows, requests

    # A block boundary between requests and another exactly on a request.
    n = 16800
    a = bytes([8, 6, 12, 7]) * (n // 4)
    b = bytes([7, 6, 13, 7]) * (n // 4)
    for pos in (16383, 16384, 16385):
        yield "stock", 505, 1000, (a, b), ((n, pos, 0), (), (n - 1, 100))
        shifted = bytes(x + 180 for x in a), bytes(x + 180 for x in b)
        yield "stock", 264, 270, shifted, ((n, pos, 0), (), (n - 1, 100))

    # Many resolved queries before one deliberately expensive final query.
    data = bytes([0, 255]) * 120 + bytes([125]) * 800
    yield "smooth", 0, 255, data, ((31, 59, 183, 121) * 20, (1040, 0))
    yield "viewport", 3, 128, data, ((31, 59, 183, 121) * 20, (1040, 0))


def varied(seed):
    rng = Random(seed)
    sizes = (0, 1, 7, 37, 128, 254, 255, 256, 257, 1024)
    for i in range(48):
        n = rng.choice((8, 9, 10, 63, 64, 65, 255, 256, 257, 651, 1079))
        points = tuple(tuple(rng.randrange(n + 1) for _ in range(rng.randrange(10)))
                       for _ in range(5))
        requests = ((n,), *points, (0, n))
        events = bytes(rng.randrange(256) for _ in range(n))
        yield "smooth", rng.randrange(256), 255, events, requests
        height = rng.randrange(1, 257)
        yield "viewport", rng.randrange(257 - height), height, events, requests
        cap = rng.choice(sizes)
        if i % 3 == 0:
            flows = events, events[::-1]
        else:
            base = bytes(rng.randrange(1, 31) for _ in range(n))
            orders = bytes(q + rng.randrange(-1, 2) for q in base)
            flows = base, orders
        yield "stock", rng.randrange(cap + 1), cap, flows, requests

    # A quiet tail forces the ordered path. Exercise clipping and offset
    # projection inside random blocks with and without a common flow.
    for offset in (0, 170):
        for extra in (6, 15, 32, 64, 128, 300):
            cap = offset + extra
            for x in (0, cap // 2, cap):
                a = bytes(offset + rng.randrange(2, 17) for _ in range(499))
                b = bytes(q + rng.randrange(-2, 3) for q in a)
                tail = bytes([offset]) * 90
                random_points = tuple(rng.randrange(590) for _ in range(28))
                yield ("stock", x, cap, (a + tail, b + tail),
                       ((589, 0), (), random_points, (588, 500, 589)))


def main():
    if len(sys.argv) != 3:
        raise SystemExit("supply trial.py and competitor.py")
    trial = load("trial", sys.argv[1])
    rival = load("competitor", sys.argv[2])
    methods = (trial.direct, trial.strong, trial.optimized,
               rival.competitor, candidate.improved)
    previous = []
    count = 0

    def check(payload, tag=None):
        nonlocal count
        expected = reference(payload)
        current = []
        for method in methods:
            result = method(payload)
            if not exact(result, expected):
                raise AssertionError((method.__name__, count, tag, payload, result, expected))
            current.append((method.__name__, result, expected))
        for method, old, answer in previous:
            assert exact(old, answer), (method, "retention", count)
        previous[:] = current
        if tag:
            diagnostic(tag, payload, expected)
        count += 1

    for seed in (1, 2):
        for name, payload in trial.cases(seed).items():
            check(payload, f"seed={seed} {name}")
        for payload in varied(seed):
            check(payload)
    for payload in examples():
        check(payload)
    # Large flows with a common offset still admit bulk processing.
    flow = bytes([127]) * 4096
    check(("stock", 412, 512, (flow, flow), ((4096, 10, 0), (123, 4096))), "offset")
    # A wide range of equal flows forces the guard to decline.
    flow = bytes([0, 127]) * 2048
    check(("stock", 412, 512, (flow, flow), ((4096, 10, 0), (123, 4096))), "wide")
    for method, old, answer in previous:
        assert exact(old, answer), (method, "last retention")
    print(f"checked={count} methods={len(methods)} full replies agree")


if __name__ == "__main__":
    main()
