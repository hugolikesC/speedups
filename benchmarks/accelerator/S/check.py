"""Verify all frames, including repeated, reordered and newly dealt rows."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
from random import Random
from string import ascii_letters, digits


spec = spec_from_file_location("workload", Path(__file__).with_name("workload.py"))
workload = module_from_spec(spec)
spec.loader.exec_module(workload)


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def integer(x):
    return type(x) is int and abs(x) < 2**63


def encoded(value):
    data = repr(value).encode("ascii")
    require(len(data) <= 1 << 20, "representation too large")
    return data


def validate(payload, name, generated=False):
    require(type(payload) is tuple and len(payload) == 2, name)
    initial, frames = payload
    require(type(initial) is tuple and not initial, name)
    require(type(frames) is tuple and 8 <= len(frames) <= 48, name)
    original = encoded(payload)
    count = 0
    expected = []
    for j, frame in enumerate(frames):
        require(type(frame) is tuple and len(frame) == 2, (name, j))
        changes, items = frame
        require(type(changes) is tuple and not changes, (name, j))
        require(type(items) is tuple and 8 <= len(items) <= 2048, (name, j))
        count += len(items)
        row = []
        for item in items:
            require(integer(item), (name, "item", item))
            margin = workload.score(item)
            packed = workload._margin(item)
            require(integer(margin) and integer(packed) and packed == margin,
                    (name, j, item, "margin", margin, packed))
            value = workload.post(margin)
            require(integer(value), (name, "post", value))
            row.append(value)
        expected.append(tuple(row))
    require(1024 <= count <= 24000, (name, count))
    if generated:
        require(3000 <= count <= 8000, (name, count))
    expected = tuple(expected)
    for _ in range(2):
        answer = workload.special(payload)
        require(type(answer) is tuple and len(answer) == len(frames), name)
        for j, (got, want) in enumerate(zip(answer, expected)):
            require(type(got) is tuple and all(map(integer, got)), (name, j, "type"))
            require(got == want, (name, j, "order or value"))
        encoded(answer)
        require(encoded(payload) == original, (name, "input changed"))
    return expected


def examples():
    # One red tile, two reds, three different tiles, a gap, and a
    # four-tile sequence with two overlapping rainbows.
    right = 1 << 24
    hand = (
        (0, 0, 0), (1, 1, 2), (5, 3, 2), (57, 4, 3), (21, 5, 3),
        (17, 2, 2), (57 * right, -4, -3), (121 + 5 * right, 3, 2),
        (17 + 5 * right, -1, -2), ((1 << 22) + right, 0, 0),
        ((1 << 20) + (2 << 22) + 7 * right, 0, 0),
        (0x555555, 23, 3), (0x555555 * right, -23, -3),
        (0xFFFFFFFFFFFF, 0, 0), ((1 << 55) + 57, 4, 3), (-1, 0, 0),
    )
    for item, margin, award in hand:
        require(workload.score(item) == margin, ("example score", item))
        require(workload.post(margin) == award, ("example award", item))
    items = tuple(row[0] for row in hand)
    frames = tuple(((), (items[j:] + items[:j]) * 8) for j in (0, 0, 1, 2, 7, 9, 14, 0))
    validate(((), frames), "hand")

    # Every four-turn pattern at every offset, including both seat edges.
    frames = tuple(((), tuple(v << (2 * shift) for v in range(256))) for shift in range(21))
    validate(((), frames), "local patterns")
    # The same boundary challenge for the full-board cancellation case.
    colors = tuple(sum(v << (2 * j) for j, v in enumerate(group))
                   for group in product((1, 2, 3), repeat=4))
    dense = []
    for shift in range(0, 42, 2):
        outside = 0x555555555555 & ~(255 << shift)
        dense.append(((), tuple(outside | (v << shift) for v in colors)))
    validate(((), tuple(dense)), "dense patterns")

    rng = Random(1)
    a = tuple(rng.getrandbits(48) for _ in range(160))
    b = tuple(rng.getrandbits(48) for _ in range(160))
    c = tuple(rng.getrandbits(48) for _ in range(160))
    rows = (a, a, a[5:] + a[:5], a[::-1], a[:8], b, b[::-1], c, c, a[:1] + c[1:])
    validate(((), tuple(((), items) for items in rows)), "cache changes")


def report(seed, kind, payload, answer):
    _, frames = payload
    items = [item for _, row in frames for item in row]
    draws = sum(value == 0 for row in answer for value in row)
    require(draws > 0, (seed, kind, "missing ties"))
    print(seed, kind, "frames", len(frames), "rows", len(items),
          "distinct", len(set(items)), "ties", draws)
    complete = frames[-1][1] if kind == "ordinary" else items
    for item in complete:
        require(0 <= item < 2**48, "generated row width")
        for start in (0, 24):
            tiles = [(item >> i) & 3 for i in range(start, start + 24, 2)]
            require(all(tiles.count(c) == 4 for c in (1, 2, 3)), "unbalanced deal")
    if kind == "ordinary":
        changed = decisions = reversals = 0
        for item in frames[0][1]:
            for start in (0, 24):
                tiles = [(item >> i) & 3 for i in range(start, start + 24, 2)]
                require(tiles.count(0) == 1, "initial missing turn")
        for j in range(1, len(frames)):
            old, new = frames[j - 1][1], frames[j][1]
            require(len(old) == len(new), "live roster length")
            turns = 0
            for i, (x, y) in enumerate(zip(old, new)):
                if x == y:
                    continue
                changed += 1
                a, b = answer[j - 1][i], answer[j][i]
                decisions += (a > 0, a < 0) != (b > 0, b < 0)
                reversals += a * b < 0
                for shift in range(0, 48, 2):
                    u, v = (x >> shift) & 3, (y >> shift) & 3
                    if u != v:
                        require(u == 0 and v > 0, "turn overwritten")
                        turns += 1
            require(turns == 12, ("late reports", j, turns))
        require(0 < decisions <= changed, "no change of winner or tie")
        print("  changed rows", changed, "winner or tie changes", decisions,
              "outright reversals", reversals)


def main():
    title = workload.label()
    require(type(title) is str and 1 <= len(title) <= 60, "label")
    require(all(c in ascii_letters + digits + " -" for c in title), "label characters")
    examples()
    previous = None
    for seed in (1, 2):
        cases = workload.cases(seed)
        require(type(cases) is dict and tuple(cases) == ("ordinary", "adverse"), "cases")
        require(cases == workload.cases(seed), "generation changed")
        for kind, payload in cases.items():
            if previous is not None:
                require(payload != previous[kind], (kind, "seed variation"))
            answer = validate(payload, (seed, kind), generated=True)
            report(seed, kind, payload, answer)
        previous = cases
    print("PASS complete direct and specialized results agree")


if __name__ == "__main__":
    main()
