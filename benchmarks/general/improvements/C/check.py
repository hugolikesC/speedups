"""Full-value differential checks for two previously inspected source files."""

from importlib.util import module_from_spec, spec_from_file_location
from math import gcd
import sys

from improved import improved, _window


def _load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    return a == b


def _oracle(payload):
    kind, data = payload
    if kind == "outline":
        x, y = x0, y0 = data[0]
        area = 0
        steps = bytearray()
        for u, v in data[1:]:
            a, b = x, y
            dx, dy = u-a, v-b
            n = max(abs(dx), abs(dy))
            for t in range(1, n+1):
                nx = a + (1 if dx >= 0 else -1) * ((2*t*abs(dx)+n)//(2*n))
                ny = b + (1 if dy >= 0 else -1) * ((2*t*abs(dy)+n)//(2*n))
                steps.append(4 + nx-x + 3*(ny-y))
                area += x*ny - y*nx
                x, y = nx, ny
        return bytes(steps), area + x*y0 - y*x0
    if kind == "index":
        results = []
        for rows, groups in data:
            buf = bytearray()
            last = total = 0
            for j in range(1, groups+1):
                end = rows*j//groups
                total += end
                size = end-last
                last = end
                digits = max(1, (size.bit_length()+6)//7)
                for i in range(digits):
                    bit = 128 if i+1 < digits else 0
                    buf.append(bit | ((size >> (7*i)) & 127))
            results.append((bytes(buf), total))
        return tuple(results)
    n, b, a, h, lanes, lane, first = data
    keep = [i for i in range(n) if (h+i*a) % b >= b-a]
    result = bytearray(n)
    for i in keep:
        result[i] = 1 + (lane+i) % lanes
    cursor = first+n, (h+n*a) % b, (lane+n) % lanes
    return bytes(result), cursor, len(keep), sum(keep) + first*len(keep)


def _examples(trial):
    for seed in (1, 2):
        for key, payload in trial.cases(seed).items():
            yield f"seed {seed} {key}", payload
    yield "point", ("outline", ((1, 2),))
    for dx in range(-30, 31):
        for dy in range(-30, 31):
            yield "edge", ("outline", ((4, -8), (4+dx, -8+dy)))
    t = 1 << 150
    yield "offset", ("outline", ((t, t), (t, t), (t-1597, t+987),
                                (t-393, t+100), (t-393, t+100), (t, t)))

    yield "empty", ("index", ())
    for size in (0, 126, 127, 128, 255, 16383, 16384, 3*16384-1, (517 << 35)-1,
                 (1 << 63)-1, (1 << 252)-1):
        for groups in range(1, 25):
            files = tuple((size*groups+r, groups) for r in range(groups))
            yield "group widths", ("index", files)
    for b in range(1, 11):
        for a in range(b+1):
            for h in range(b):
                for n in range(2*b+3):
                    lanes = (1, 2, 5, 17, 255)[(a+n+h) % 5]
                    args = n, b, a, h, lanes, (b+h) % lanes, 38
                    yield "window", ("frames", args)

    for b, a in ((44, 12), (35, 21), (768, 767), (768, 1), (1024, 512)):
        for h in (0, 1, b//2, b-1):
            for lanes in (1, 2, 7, 255):
                yield "period", ("frames", (1619, b, a, h, lanes, lanes-1, t))
    for a in (1, t-2, t//3+3, t//2):
        for h in (0, t//7, t-1):
            yield "remote period", ("frames", (103, t, a, h, 7, 4, t))
    yield "short period", ("frames", (8195, 12, 8, 3, 5, 2, 0))
    yield "local repeat", ("frames", (4099, 100003, 25000, 34000, 6, 1, 0))
    for h in range(28072, 28080):
        yield "gap boundary", ("frames", (4099, 100003, 25000, h, 6, 1, 0))
    yield "long fraction", ("frames", (1597, 196418, 121393, 98000, 251, 245, 42))


def main(trial_path, rival_path):
    trial = _load("trial_subject", trial_path)
    rival = _load("challenge_subject", rival_path)
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)
    counts = {"outline": 0, "index": 0, "frames": 0}
    failures = {fn.__name__: 0 for fn in methods}
    saved = []
    for tag, payload in _examples(trial):
        kind, data = payload
        counts[kind] += 1
        expected = _oracle(payload)
        for fn in methods:
            try:
                answer = fn(payload)
                if not _same(answer, expected):
                    raise AssertionError((repr(answer)[:180], repr(expected)[:180]))
                if tag.startswith("seed"):
                    saved.append((answer, expected))
            except Exception as exc:
                key = fn.__name__
                failures[key] += 1
                if failures[key] <= 3:
                    print("FAIL", key, tag, repr(payload)[:240], repr(exc))
        if tag in ("short period", "local repeat", "long fraction"):
            n, b, a, h, lanes, _, _ = data
            hits, e = divmod(h+n*a, b)
            tile, _ = _window(n, b, a, h, e, hits, b"\xff")
            length = len(tile)
            span = min(n, length * (lanes//gcd(lanes, length)))
            print(tag, "mask bytes", n, "before coloring", length, "colored", span)
    if not all(_same(actual, expected) for actual, expected in saved):
        raise AssertionError("changed saved reply")
    print("payloads per method", counts, "saved replies", len(saved))
    print("failures", failures)
    if any(failures.values()):
        raise SystemExit(1)
    print("PASS")


if __name__ == "__main__":
    main(*sys.argv[1:])
