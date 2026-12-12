"""Check content predicates independently and compare the six fixed orders."""
from argparse import ArgumentParser
from itertools import permutations
from random import getstate
from statistics import median
from time import perf_counter_ns, process_time_ns

if __package__:
    from .cases import cases
else:
    from cases import cases


def _check(condition, reason):
    if not condition:
        raise AssertionError(reason)


def _frame(buf):
    n = len(buf)
    _check(type(buf) is bytearray and n in (80, 120, 160, 240, 320), "frame format")
    total = sum(abs(buf[i] - buf[i - 1]) for i in range(1, n))
    return total // (n - 1) >= 8, min(buf) > 0 and max(buf) < 255, n * 1000 == 8000 * 20


def _note(text):
    _check(type(text) is str and text.isascii() and text.islower(), "note alphabet")
    words = text.split()
    _check(20 <= len(words) <= 64 and text == " " + " ".join(words) + " ", "note format")
    return "battery" in words, "temperature" in words, len(dict.fromkeys(words)) >= 27


def _label(tile):
    _check(type(tile) is bytes and len(tile) == 1536, "tile format")
    _check(all(24 <= x <= 55 or 208 <= x <= 239 for x in tile), "grayscale palette")
    dark = sum(x < 112 for x in tile)
    edges = [sum(abs(tile[i] - tile[i - 1]) >= 96 for i in range(y * 64 + 1, y * 64 + 64))
             for y in (6, 11, 16)]
    _check(256 <= dark <= 512 and edges == [16, 16, 16], "stripe geometry")
    return 140 <= sum(tile) / 1536 <= 215, 192 <= dark <= 576, min(edges) >= 12


def _stripe(ink, paper, width):
    tile = bytearray([paper]) * 1536
    for y in range(4, 20):
        for start in range(8, 56, 6):
            i = 64 * y + start
            tile[i:i + width] = bytes([ink]) * width
    return bytes(tile)


def _controls():
    words = " ".join("abcdefghijklmnopqrstuvwxyz") + " cable "
    return {
        "g-frames": (bytearray([128]) * 160, bytearray([0, 255]) * 80,
                     bytearray([72, 184]) * 40),
        "g-notes": (" temperature batterycase " + words, " battery temperatures " + words,
                    " battery temperature "),
        "g-labels": (_stripe(10, 160, 3), _stripe(45, 215, 1), _stripe(90, 180, 3)),
    }


def _fixed(rows, a, b, c):
    return [row for row in rows if a(row) and b(row) and c(row)]


def _truth(tests, row):
    bits = tuple(test(row) for test in tests)
    _check(all(type(x) is bool for x in bits), "expected exact Boolean results")
    return bits


def check(seed, bench):
    names = ("g-frames", "g-notes", "g-labels")
    formats = ((896, _frame), (2048, _note), (320, _label))
    controls = _controls()
    initial = getstate()
    start = perf_counter_ns()
    data = cases(seed)
    creation = (perf_counter_ns() - start) / 1e6
    twin = cases(seed)
    _check(all(type(group) is list and len(group) == 3 for group in (data, twin)), "batch list")
    truth = []
    chosen = []
    for i, entry in enumerate(data):
        _check(type(entry) is tuple and len(entry) == 3, "expected triples")
        name, tests, rows = entry
        n, reference = formats[i]
        _check(name == names[i] and type(name) is str, "case name")
        _check(type(rows) is list and len(rows) == n, "batch size")
        _check(type(tests) is tuple and len(tests) == 3, "predicate tuple")
        _check(name == twin[i][0] and rows == twin[i][2], "different rows on replay")
        _check(all(x is not y for x, y in zip(rows, twin[i][2])), "reused row objects")
        snapshot = [bytes(x) if type(x) is bytearray else x for x in rows]
        expected = [reference(row) for row in rows]
        _check([_truth(tests, x) for x in rows] == expected, "content mismatch")
        _check([_truth(twin[i][1], x) for x in twin[i][2]] == expected, "replay mismatch")
        _check(rows == snapshot and twin[i][2] == snapshot, "predicate mutated the content")
        for j, row in enumerate(controls[name]):
            _check(_truth(tests, row) == tuple(k != j for k in range(3)), "isolated rejection")
        truth.append(expected)
        chosen.append([j for j, flags in enumerate(expected) if all(flags)])
        passes = tuple(sum(bits[j] for bits in expected) for j in range(3))
        print(name, "rows", n, "passes", passes, "kept", len(chosen[-1]))
    _check(len(chosen[2]) == 320, "all generated labels should match")
    notes = data[1][2]
    matched = [notes[j] for j in chosen[1]]
    _check(len(set(matched)) < len(matched) == len(set(map(id, matched))),
           "expected distinct matching objects with repeated content")

    for part in (truth[1][:1024], truth[1][1024:]):
        print("note half, keyword counts", tuple(sum(bits[j] for bits in part) for j in (0, 1)))

    # Six rotations balance timing slots and immediate predecessor pairs.
    orders = list(permutations(range(3)))
    samples = [[] for _ in orders]
    for offset in range(6 if bench else 1):
        for slot in (0, 1, 5, 2, 4, 3):
            order_id = (slot + offset) % 6
            order = orders[order_id]
            fresh = cases(seed)
            elapsed = []
            for i, (_, tests, rows) in enumerate(fresh):
                a, b, c = (tests[k] for k in order)
                original = rows.copy()
                start = process_time_ns()
                result = _fixed(rows, a, b, c)
                elapsed.append((process_time_ns() - start) / 1e6)
                keep = chosen[i]
                _check(type(result) is list and len(result) == len(keep) and
                       all(row is original[j] for row, j in zip(result, keep)), "identity or order")
                _check(rows == data[i][2] and all(x is y for x, y in zip(rows, original)),
                       "mutated rows")
                del result
            samples[order_id].append(elapsed)
    _check(initial == getstate(), "global random state changed")
    print("All six fixed orders and nine isolated rejection controls passed.")
    if bench:
        print(f"Creation {creation:.2f} ms elapsed. Median process CPU ms over six rounds.")
        print("order   frames    notes   labels    total    predicate calls by batch")
        for order, timings in zip(orders, samples):
            a, b, _ = order
            calls = [sum(1 + bits[a] + (bits[a] and bits[b]) for bits in batch) for batch in truth]
            times = [median(col) for col in zip(*timings)] + [median(map(sum, timings))]
            print("".join("ABC"[i] for i in order), *(f"{t:8.3f}" for t in times), " ", *calls)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=25017)
    parser.add_argument("--bench", action="store_true")
    options = parser.parse_args()
    check(options.seed, options.bench)
