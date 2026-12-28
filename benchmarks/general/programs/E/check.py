"""Independent application oracles and interval coverage checks."""

from html import escape
from importlib.util import module_from_spec, spec_from_file_location
from math import isqrt
from pathlib import Path
from random import Random


def load_trial():
    spec = spec_from_file_location("standalone_ranges", Path(__file__).with_name("trial.py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def validate(value, depth=0):
    if type(value) is tuple:
        require(depth < 12, "payload nesting")
        for item in value:
            validate(item, depth + 1)
    elif type(value) is int:
        require(value.bit_length() <= 256, "integer size")
    elif type(value) is str:
        require(value.isascii(), "non-ASCII text")
    else:
        require(type(value) in (bytes, bool, type(None)), "unexpected payload type")


def expanded_trip(points, path):
    route = []
    for a, b in path:
        direction = 1 if a <= b else -1
        route.extend(points[i] for i in range(a, b + direction, direction))
    return sum(isqrt((x - u)**2 + (y - v)**2)
               for (x, y), (u, v) in zip(route, route[1:]))


def reference(payload):
    kind, data, requests = payload
    if kind == "signal":
        squares = [v * v for v in data]
        return tuple(sum(w * sum(squares[i + j * s:i + j * s + n])
                         for j, w in enumerate(taps)) for i, n, s, taps in requests)
    if kind == "book":
        paragraphs = ["<p>" + escape(text) + "</p>\n" for text in data]

        def rendered(layout):
            return sum(len(p) for a, b in layout for p in paragraphs[a:b])

        return tuple(rendered(new) - rendered(old) for old, new in requests)
    return tuple(expanded_trip(data, new) - expanded_trip(data, old)
                 for old, new in requests)


def coverage(t, payload, expected):
    kind, data, requests = payload
    measure, jobs = t._compile(kind, data, requests)
    size = max(0, len(data) - (kind == "trail"))
    union = bytearray(size)
    support = bytearray(size)
    for _, runs in jobs:
        coefficients = [0] * size
        for a, b, weight in runs:
            for j in range(a, b):
                union[j] = 1
                coefficients[j] += weight
        for j, weight in enumerate(coefficients):
            if weight:
                support[j] = 1

    for method, wanted in ((t._covered, union), (t._sweep, support)):
        seen = bytearray(size)

        def tracked(source, a, b):
            require(0 <= a < b <= size and not any(seen[a:b]), "invalid revisit")
            seen[a:b] = b"\1" * (b - a)
            return measure(source, a, b)

        require(method(data, tracked, jobs) == expected, "instrumented result")
        require(seen == wanted, "interval support")
    return sum(union), sum(support)


def verify(t, payload, saved):
    expected = reference(payload)
    for fn in (t.optimized, t.direct, t.strong):
        result = fn(payload)
        require(type(result) is tuple and all(type(x) is int for x in result), "result type")
        require(result == expected, (payload[0], fn.__name__, expected, result))
        saved.append((expected, result))
    return expected, coverage(t, payload, expected)


def extra(rng):
    n = rng.randrange(1, 32)
    signal = tuple(rng.randrange(-30, 31) for _ in range(n))
    text = tuple("".join(rng.choice("a <&>\"'\n") for _ in range(rng.randrange(12)))
                 for _ in range(n))
    points = tuple((rng.randrange(-30, 31), rng.randrange(-30, 31)) for _ in range(n))
    filters, layouts, paths = [], [], []
    for _ in range(rng.randrange(1, 8)):
        k = rng.randrange(6)
        stride = rng.randrange(1 + n // max(1, k))
        length = n - max(0, k - 1) * stride
        width = rng.randrange(length + 1)
        start = rng.randrange(length - width + 1)
        taps = tuple(rng.randrange(-4, 5) for _ in range(k))
        filters.append((start, width, stride, taps))
        editions, itineraries = [], []
        for _ in range(2):
            spans = [(rng.randrange(n + 1), rng.randrange(n + 1))
                     for _ in range(rng.randrange(6))]
            editions.append(tuple((min(a, b), max(a, b)) for a, b in spans))
            legs = ((rng.randrange(n), rng.randrange(n)) for _ in range(rng.randrange(6)))
            itineraries.append(tuple(legs))
        layouts.append(tuple(editions))
        paths.append(tuple(itineraries))
    return (("signal", signal, tuple(filters)), ("book", text, tuple(layouts)),
            ("trail", points, tuple(paths)))


def main():
    t = load_trial()
    names = t.label()
    require(type(names) is tuple and len(names) == len(set(names)) == 4, "labels")
    require(all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names),
            "label shape")
    saved, previous = [], {}
    for seed in (1, 2):
        batch = t.cases(seed)
        require(type(batch) is dict and tuple(batch) == ("first", "second", "third", "adverse"),
                "case order")
        for key, payload in batch.items():
            validate(payload)
            result, counts = verify(t, payload, saved)
            validate(result)
            require(max(len(repr(payload)), len(repr(result))) < 2**20, "size limit")
            require(result != previous.get(key), "seed did not change the answer")
            previous[key] = result
            print(seed, key, "covered", counts[0], "needed", counts[1])
        require(batch == t.cases(seed), "input changed or nondeterministic")
        rng = Random(seed)
        for _ in range(48):
            for payload in extra(rng):
                verify(t, payload, saved)

    for app in ("signal", "book", "trail"):
        verify(t, (app, (), ()), saved)
    verify(t, ("signal", (2**100, -7, 4, 0),
               ((0, 3, 0, (1, -1)), (0, 3, 1, (1,)), (0, 3, 1, (-1,)),
                (0, 0, 0, ()), (0, 3, 1, (1,)))), saved)
    verify(t, ("book", ("'&", "<q>", "", '"'),
               ((((0, 4),), ((2, 4), (0, 2))), ((), ((1, 3), (1, 3))))), saved)
    verify(t, ("trail", ((0, 0), (3, 4), (0, 0), (2**100, 3)),
               ((((0, 1), (3, 3)), ((2, 1), (0, 0))), ((), ((3, 0),)))), saved)
    require(all(a == b for a, b in saved), "mutated saved reply")
    print(len(saved) // 3, "payloads passed across all three methods.")


if __name__ == "__main__":
    main()
