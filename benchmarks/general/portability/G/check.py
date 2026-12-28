"""Check the delivery policy against a search over orientations and stop times."""

from collections import Counter
from itertools import permutations, product

from workload import cases, compute, special


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


class Indexed:
    """Permit the scalar operation to read individual fields only."""

    def __init__(self, fields):
        self.fields = fields

    def __getitem__(self, index):
        require(type(index) is int and 0 <= index < 16, index)
        return self.fields[index]

    def forbidden(self, *args):
        raise AssertionError("unexpected whole-row operation")

    __iter__ = __len__ = __bool__ = __eq__ = __ne__ = __hash__ = forbidden


def reference(row):
    _, _, scan, mass, x, y, z, signed, h, d, w, limit, am, pm, opens, closes = row
    if mass > 15_000 or any(side > 800 for side in (x, y, z)):
        return 0, -1, -1
    fits = any(a <= h and b <= d and c <= w for a, b, c in permutations((x, y, z)))
    drop = signed == 0 and mass <= limit and fits
    for day in (0, 1):
        for stop in (am, pm):
            if day * 1440 + stop < scan + 15:
                continue
            if drop:
                return 1, day, stop
            if opens <= stop < closes:
                return 2, day, stop
    return 0, -1, -1


def verify(rows):
    require(128 <= len(rows) <= 768, "stream size")
    expected = tuple(map(reference, rows))
    batch = special(rows, ())
    require(type(batch) is tuple and len(batch) == len(rows), "batch shape")
    for i, (row, answer) in enumerate(zip(rows, expected)):
        for result in (compute(row), compute(Indexed(row)), batch[i]):
            require(type(result) is tuple and all(type(x) is int for x in result)
                    and result == answer, (i, row, answer, result))
    return batch


def check_generated(seed):
    data = cases(seed)
    require(type(data) is dict and tuple(data) == ("ordinary", "adverse"), "case order")
    require(data == cases(seed), "generation changed on replay")
    profiles, items = {}, {}
    for name, pair in data.items():
        require(type(pair) is tuple and len(pair) == 2, "case pair")
        rows, requests = pair
        require(type(rows) is tuple and len(rows) == 360, "rows")
        require(type(requests) is tuple and not requests, "requests")
        previous = -1
        for row in rows:
            require(type(row) is tuple and len(row) == 16, "record width")
            require(all(type(x) is int and 0 <= x < 2**30 for x in row), "integer fields")
            dept, unit, scan, mass, x, y, z, sign, h, d, w, _, am, pm, start, end = row
            require(previous <= scan < 1440 and min(mass, x, y, z) > 0, "parcel")
            require(sign in (0, 1) and 0 < h <= d <= w, "cabinet")
            require(15 <= am < pm < 1440 and 0 <= start < end <= 1440, "schedule")
            require(profiles.setdefault(dept, row[8:]) == row[8:], "department changed")
            require(items.setdefault(unit, row[3:7]) == row[3:7], "item changed")
            previous = scan
        require(len({r[0] for r in rows}) >= 40, "department coverage")
        counts = Counter(r[1] for r in rows)
        repeated = {item for item, n in counts.items() if n > 1}
        require(repeated == (set(range(1, 6)) if name == "ordinary" else set()), name)
        held = verify(rows)
        require({r[:2] for r in held} == {(0, -1), (1, 0), (1, 1), (2, 0), (2, 1)}, name)
        require(verify(rows[::-1]) == held[::-1], "order")
    regular, custom = data["ordinary"][0], data["adverse"][0]
    for a, b in zip(regular, custom):
        require((a[0], a[2], a[7:]) == (b[0], b[2], b[7:]), "unmatched intake")
    verify(tuple(row for pair in zip(regular, custom) for row in pair))
    return data


def parcel(edges=(160, 240, 300), mass=4000, signed=0, scan=525,
           hours=(540, 901), rating=4000, stops=(540, 900)):
    return (7, 8, scan, mass, *edges, signed, 160, 240, 300, rating, *stops, *hours)


def check_edges():
    anchors = (
        (parcel(), (1, 0, 540)),
        (parcel(scan=526), (1, 0, 900)),
        (parcel(scan=886), (1, 1, 540)),
        (parcel(rating=0), (2, 0, 540)),
        (parcel(signed=1, scan=526, hours=(540, 900)), (2, 1, 540)),
        (parcel(signed=1, scan=886, hours=(541, 901)), (2, 1, 900)),
        (parcel(signed=1, hours=(541, 900)), (0, -1, -1)),
        (parcel(mass=15_000, rating=15_000), (1, 0, 540)),
        (parcel(mass=15_001, rating=16_000), (0, -1, -1)),
        (parcel(scan=1439, signed=1, stops=(15, 1439), hours=(0, 1440)), (2, 1, 15)),
    )
    sizes = tuple(permutations((160, 240, 300))) + (
        (161, 240, 300), (160, 241, 300), (160, 240, 301), (100, 100, 100),
        (800, 100, 100), (801, 100, 100), (100, 801, 100), (100, 100, 801),
    )
    count = 0
    for size in sizes:
        combinations = product((4000, 4001, 15_000, 15_001), (0, 1), (525, 526, 885, 886),
                               ((540, 901), (540, 900), (541, 901), (541, 900)))
        rows = tuple(parcel(size, *values) for values in combinations)
        if count == 0:
            rows = tuple(r for r, _ in anchors) + rows
        answers = verify(rows)
        if count == 0:
            require(answers[:len(anchors)] == tuple(a for _, a in anchors), "anchors")
        count += len(rows)
    return count


def main():
    one, two = check_generated(1), check_generated(2)
    require(all(one[key] != two[key] for key in one), "seed variation")
    print(f"PASS both streams for seeds 1 and 2 plus {check_edges()} boundary records")


if __name__ == "__main__":
    main()
