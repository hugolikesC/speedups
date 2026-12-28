"""Run with the path of the AT trial module as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from workloads import cases, label, special


def require(ok):
    if not ok:
        raise AssertionError("slot preview check failed")


def reference(payload):
    """Each pin position permits a contiguous range of left edges."""
    _, x, width, data, panels = payload
    frames = [(x, x + width)]
    for pin in data:
        first = max(0, pin + 1 - width)
        last = min(256 - width, pin)
        x = max(first, min(last, x))
        frames.append((x, x + width))
    return tuple(tuple(frames[i] for i in points) for points in panels)


def exact(answer, expected):
    require(type(answer) is tuple and answer == expected)
    for panel in answer:
        require(type(panel) is tuple)
        for cell in panel:
            require(type(cell) is tuple and len(cell) == 2)
            require(type(cell[0]) is int and type(cell[1]) is int)


def compare(methods, payload):
    require(type(payload) is tuple and len(payload) == 5)
    kind, x, width, data, panels = payload
    require(type(kind) is str and kind == "viewport")
    require(type(width) is int and 1 <= width <= 256)
    require(type(x) is int and 0 <= x <= 256 - width)
    require(type(data) is bytes and type(panels) is tuple)
    for points in panels:
        require(type(points) is tuple)
        require(all(type(i) is int and 0 <= i <= len(data) for i in points))
    expected = reference(payload)
    answers = []
    for method in methods:
        answer = method(payload)
        exact(answer, expected)
        answers.append(answer)
    return tuple(answers), expected


def edges():
    yield "viewport", 11, 3, b"", ()
    yield "viewport", 11, 3, b"", ((), (0, 0), ())
    yield "viewport", 5, 8, b"abc", ((), ())
    yield "viewport", 88, 4, bytes((9, 12)), ((2, 0, 2),)
    yield "viewport", 75, 11, bytes((254, 3, 250, 2)), ((4, 2, 4), (3, 0))
    data = bytes((120,)) * 240 + bytes((0, 255)) * 48
    yield "viewport", 94, 44, data, ((336, 240, 80, 80), (), (160, 0))
    for gap in (63, 64, 65):
        pins = bytes((0,)) + bytes((18,)) * (gap - 1)
        yield "viewport", 99, 24, pins, ((gap, 0), (gap,))
    # Include intervals that touch at one point and intervals that stay disjoint.
    for pins in product((0, 105, 108, 255), repeat=3):
        for width in (1, 4, 5, 127, 255, 256):
            for initial in {0, 256 - width}:
                yield ("viewport", initial, width, bytes(pins),
                       ((3, 0, 3), (), (0,)))
                yield ("viewport", initial, width, bytes(pins),
                       ((2, 0, 3), (1, 2)))


def main(path):
    spec = spec_from_file_location("snapshot_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    methods = target.direct, target.strong, target.optimized, special
    labels = label()
    require(type(labels) is tuple and len(labels) == 2 and labels[0] != labels[1])
    require(all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels))
    saved = []
    earlier = {}
    for seed in (1, 2):
        samples = cases(seed)
        require(type(samples) is dict and tuple(samples) == ("ordinary", "adverse"))
        require(samples == cases(seed))
        for name, payload in samples.items():
            require(payload != earlier.get(name))
            answers, expected = compare(methods, payload)
            require(max(len(repr(payload)), len(repr(expected))) < 2 ** 20)
            saved.append((answers, expected))
            points = [i for group in payload[-1] for i in group]
            print(seed, name, "events", len(payload[3]), "panels", len(payload[4]),
                  "requested", len(points), "distinct", len(set(points)))
        earlier = samples
    count = 0
    for payload in edges():
        compare(methods, payload)
        count += 1
    for answers, expected in saved:
        for answer in answers:
            exact(answer, expected)
    print("All checks passed, including", count, "additional cases.")


if __name__ == "__main__":
    main(sys.argv[1])
