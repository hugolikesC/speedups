"""Pass the reviewed trial.py path as the only command-line argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv

from competitor import competitor


def oracle(payload):
    kind, data, requests = payload
    entities = {"&": "&amp;", "<": "&lt;", ">": "&gt;",
                '"': "&quot;", "'": "&#x27;"}
    rows = []
    for start, end in requests:
        if kind == "track":
            row = tuple(tuple(data[i + 1][k] - data[i][k] for k in (0, 1))
                        for i in range(start, end))
        elif kind == "html":
            row = tuple("".join(entities.get(c, c) for c in s) for s in data[start:end])
        else:
            assert kind == "rgb"
            row = bytes((77*r + 150*g + 29*b) // 256 for r, g, b in data[start:end])
        rows.append(row)
    return tuple(rows)


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert actual == expected


def check(trial, payload):
    expected = oracle(payload)
    actual = competitor(payload)
    for reply in (actual, trial.direct(payload), trial.strong(payload), trial.optimized(payload)):
        same(reply, expected)
    return actual, expected


def main(path):
    spec = spec_from_file_location("reviewed", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = []
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for key, job in jobs.items():
            saved.append(check(trial, job))
            queries = job[2]
            visits = sum(b - a for a, b in queries)
            distinct = len({i for a, b in queries for i in range(a, b)})
            print(seed, key, "views / positions / distinct", len(queries), visits, distinct)
        assert jobs == trial.cases(seed)

    data = (("track", tuple((i * (-1)**i, (i-21) << 200) for i in range(65))),
            ("html", ("", "&<>\"'", "".join(map(chr, range(128))), "&amp;") * 16),
            ("rgb", tuple(product((0, 1, 127, 255), repeat=3))))
    separated = tuple((i, i+1) for i in range(0, 60, 3))
    bridges = ((12, 18), (36, 42), (15, 40), (18, 36), (3, 9),
               (3, 12), (2, 44), (0, 64), (64, 64), (0, 0))
    for kind, source in data:
        for queries in ((), ((0, 0),), ((64, 64),), bridges,
                        separated + bridges * 3,
                        ((0, 1), (0, 1)) + separated + separated[::-1],
                        bridges * 53, ((1, 5),) * 257):
            saved.append(check(trial, (kind, source, queries)))
        small = tuple((a, b) for a in range(4) for b in range(a, 4))
        for queries in product(small, repeat=3):
            check(trial, (kind, source, queries))
    for payload in (("track", ((0, 0),), ((0, 0),)),
                    ("html", (), ((0, 0),)), ("rgb", (), ((0, 0),))):
        check(trial, payload)
    for value, expected in saved:
        same(value, expected)
    print("Full values, exact types, ordering and saved answers passed.")


if __name__ == "__main__":
    main(argv[1])
