"""Compare full typed replies, conversion counts and slice edge cases."""

import importlib.util
import sys
from collections import Counter
from itertools import combinations, product

from competitor import competitor, map_slices


def same(actual, expected):
    if type(actual) is not type(expected):
        raise AssertionError((type(actual), type(expected)))
    if type(expected) is tuple:
        if len(actual) != len(expected):
            raise AssertionError((len(actual), len(expected)))
        for left, right in zip(actual, expected):
            same(left, right)
    elif actual != expected:
        raise AssertionError((actual, expected))


def expand(text):
    parts = []
    column = 0
    for char in text:
        if char == "\t":
            char = " " * (8 - column % 8)
        parts.append(char)
        column = 0 if char in ("\n", "\r") else column + len(char)
    return "".join(parts)


def packet(data):
    tick = int.from_bytes(data[:4], "little")
    axes = tuple(int.from_bytes(data[i:i + 2], "little", signed=True)
                 for i in (4, 6, 8))
    return (tick, *axes, int.from_bytes(data[10:], "little"))


def verify(target, payload, report=None, expected_calls=None):
    kind, rows, requests = payload
    decode = {"tabs": expand, "ink": lambda x: bin(x).count("1"),
              "packets": packet}[kind]
    expected = tuple(tuple(decode(row) for row in rows[a:b])
                     for a, b in requests)
    actual = competitor(payload)
    same(actual, expected)
    for method in (target.direct, target.strong, target.optimized):
        same(method(payload), expected)

    seen = []

    def convert(row):
        seen.append(row)
        return decode(row)

    indices = range(len(rows))
    covered = sorted({i for a, b in requests for i in indices[a:b]})
    demand = sum(map(len, expected))
    active = [rows[i] for i in covered]
    unique = set(active)
    same(map_slices(convert, rows, requests), expected)
    if Counter(seen) not in (Counter(active), Counter(unique)):
        raise AssertionError("Conversion trace is neither by position nor by value")
    ours = len(seen)
    if expected_calls is not None:
        same(ours, expected_calls)
    seen.clear()
    same(target.map_ranges(convert, rows, requests), expected)
    if seen != active:
        raise AssertionError("Unexpected overlap trace")
    seen.clear()
    same(target._control(convert, rows, requests), expected)
    if report:
        print(report, demand, len(seen), len(active), ours, len(unique))
    return actual, expected


def edges(target):
    bounds = ((None, 1), (None, None), (-8, -4), (12, 12), (5, 0),
              (-2, 0), (1, None), (1 << 200, -(1 << 240)), (-99, 99))
    packet_a = bytes.fromhex("ffffffff0080ff7f0000ffff")
    packet_b = bytes.fromhex("00000000ffff0100ffff0000")
    mixed = ((0, 8), (8, 8), (9, 10), (10, 14), (17, 18))
    bridge = ((4, 7), (0, 3), (9, 12), (13, 18), (11, 15), (1, 10),
              (18, 19), (1, 10), (20, 20))
    reverse = tuple((3 * i, 3 * i + 1) for i in reversed(range(45)))
    for payload in (
        ("tabs", (), bounds), ("tabs", ("hi",), ()),
        ("tabs", ("a\tb\n\tc\r\td\v\t",), ((None, None),)),
        ("tabs", ("\tX", "", "x\t\t\n\ty", "z\r\t"), bounds),
        ("packets", (packet_a, packet_b) * 12, mixed),
        ("packets", (packet_a, packet_b) * 12, bridge),
        ("ink", (-1, 0, 5, -16, 1 << 255), bounds),
        ("ink", (2,) * 20, ((-1, 0), (None, 0), (9, 7))),
        ("ink", tuple(2 ** i - 1 for i in range(140)),
         reverse + ((99, 133), (17, 103), (0, 3), (5, 5))),
    ):
        verify(target, payload)

    # 10^4 ordered interval quadruples on four distinct outputs.
    values = tuple(range(4))
    count = 0
    for queries in product(combinations(range(5), 2), repeat=4):
        expected = tuple(values[a:b] for a, b in queries)
        same(competitor(("ink", (0, 1, 3, 7), queries)), expected)
        count += 1
    print("Ordered quadruples checked", count)

    repeated = tuple(f"\tcode\t{i % 8}" for i in range(160))
    verify(target, ("tabs", repeated, ((0, 96), (32, 128), (64, 160))),
           "overlap-and-repeat", 8)
    skew = tuple(f"\tfield\t{i}" for i in range(64)) + ("\tdefault",) * 96
    verify(target, ("tabs", skew, ((0, 32), (64, 160))), "late-repeats", 33)
    hidden = skew[:32] + skew[64:] + skew[32:64]
    verify(target, ("tabs", hidden, ((0, 16), (32, 128), (144, 160))),
           "hidden-middle", 128)
    verify(target, ("packets", (packet_a,) * 12, ((0, 12),)),
           "single-repeated", 1)


def main(path):
    spec = importlib.util.spec_from_file_location("slice_reference", path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    print("case direct strong overlap competitor distinct")
    for seed in (1, 2):
        jobs = target.cases(seed)
        same(tuple(jobs), ("first", "second", "third", "adverse"))
        for label, payload in jobs.items():
            result, expected = verify(target, payload, f"{seed}/{label}")
            saved.append((payload, result, expected))
    edges(target)
    for payload, result, expected in reversed(saved):
        same(competitor(payload), expected)
        same(result, expected)
    print("All typed replies and traces passed.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 -B check.py PATH_TO_TRIAL_PY")
    main(sys.argv[1])
