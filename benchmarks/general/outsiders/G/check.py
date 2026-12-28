"""Run with the path to the reviewed trial module as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import chain
from sys import argv

from workloads import cases, label, special


def decode(packet):
    return tuple(
        int.from_bytes(packet[a:b], "little", signed=signed)
        for a, b, signed in (
            (0, 4, False), (4, 6, True), (6, 8, True), (8, 10, True), (10, 12, False)
        )
    )


def expand(text):
    out = ""
    column = 0
    for ch in text:
        part = " " * (8 - column % 8) if ch == "\t" else ch
        out += part
        column = 0 if ch in "\r\n" else column + len(part)
    return out


def oracle(payload):
    kind, rows, requests = payload
    convert = {"ink": lambda mask: bin(mask).count("1"), "tabs": expand,
               "packets": decode}[kind]
    indices = range(len(rows))
    return tuple(tuple(convert(rows[i]) for i in indices[a:b]) for a, b in requests)


def exact(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(actual) == len(expected) and all(map(exact, actual, expected))
    return actual == expected


def check_one(module, name, payload):
    assert len(repr(payload).encode()) <= 1 << 20
    expected = oracle(payload)
    for method in (module.direct, module.strong, module.optimized, special):
        result = method(payload)
        assert exact(result, expected), (name, method.__name__)


def edges():
    rows = (0, 1, 3, 7, 15, 31, 63, 127, 255, (1 << 144) - 1, 0, 3, 1, 0, 3, 7)
    yield "ink", rows, ()
    yield "ink", (), ((None, None), (-2, 0))
    yield "ink", rows, ((-3, None),)
    # First-width estimates can miss in either direction.
    yield "ink", rows, ((None, None), (3, 3), (10, 6), (10**30, None))
    yield "ink", rows, ((2, 2), (None, None), (-30, 500), (1, -1))
    # Force the pair branch, then mix ordinary pairs with other shapes.
    yield "ink", rows, ((14, 16), (15, 17), (None, 2), (-2, None), (1, 7), (14, 16))
    yield "ink", rows, ((-2, None), (-2, 0), (-1, 1), (None, None), (3, 5))
    lines = ("", "\t", "Å\t🍐\r\n\t", "a\tb", "\r\t", "a\tb")
    yield "tabs", lines, ((2, 5), (0, None), (2, 5), (-20, -2))
    yield "tabs", lines, ((1, 3), (4, 6))
    zero = bytes(12)
    extreme = bytes.fromhex("ffffffff 0080 ff7f ffff ffff")
    records = (zero, extreme, bytes(range(12)), zero, extreme)
    yield "packets", records, ((None, None), (-2, None), (0, 0))
    yield "packets", records, ((1, 3), (3, 5))


def main(path):
    spec = spec_from_file_location("slice_trial", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    for seed in (1, 2):
        examples = cases(seed)
        assert type(examples) is dict and tuple(examples) == ("ordinary", "adverse")
        assert exact(tuple(examples.values()), tuple(cases(seed).values()))
        for name, payload in examples.items():
            kind, rows, requests = payload
            assert kind == "ink" and type(rows) is tuple and len(rows) == 28 * 96
            assert all(type(x) is int and 0 <= x < 1 << 144 for x in rows)
            assert all((x ^ y).bit_count() <= 1 for x, y in zip(rows, rows[1:]))
            assert type(requests) is tuple and all(
                type(pair) is tuple and len(pair) == 2 and 0 <= pair[0] < pair[1] <= len(rows)
                for pair in requests
            )
            if name == "ordinary":
                assert len(requests) == 22 and requests[0][1] == len(rows)
                assert all(b - a == 7 * 96 for a, b in requests)
                assert all(x[0] - y[0] == 96 for x, y in zip(requests, requests[1:]))
            else:
                assert len(requests) == 168 and all(b - a == 2 for a, b in requests)
            check_one(module, (seed, name), payload)
            covered = set(chain.from_iterable(range(a, b) for a, b in requests))
            print(seed, name, "requests", len(requests), "entries",
                  sum(b - a for a, b in requests), "positions", len(covered),
                  "span", max(covered) - min(covered) + 1,
                  "distinct masks", len({rows[i] for i in covered}),
                  "repr bytes", len(repr(payload).encode()))
    for number, payload in enumerate(edges(), 1):
        check_one(module, ("edge", number), payload)
    print("Passed four generated jobs and", number, "edge jobs for all four methods.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    if len(argv) != 2:
        raise SystemExit("Supply the path to the reviewed trial.py file.")
    main(argv[1])
