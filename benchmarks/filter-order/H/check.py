"""Verify generated eligibility feeds and optionally time the six fixed orders."""
from argparse import ArgumentParser
from itertools import permutations
from random import Random
from statistics import median
from time import perf_counter_ns

from cases import cases


ORDERS = tuple(permutations(range(3)))


def rail(r):
    size = r["adults"] + r["children"]
    occupied = 0
    for mask in r["free"]:
        occupied |= ~mask
    vacant = [not (occupied & (1 << i)) for i in range(32)]
    together = any(sum(vacant[i:i + 4]) >= size for i in range(0, 32, 4))
    full = size * r["fare_cents"]
    discount = r["children"] * (r["fare_cents"] // 2)
    window = r["earliest"] <= r["depart"] <= r["arrive"] <= r["latest"]
    return together, full - discount <= r["budget_cents"], window


def rooms(r):
    within_limit = r["guests"] <= r["limit"] - r["staff"]
    offered = sum(n for n, _ in r["tables"])
    lost = sum(1 for _, blocked in r["tables"] if blocked)
    slots = range(r["start"], r["start"] + r["length"])
    free = all((r["busy"] >> i) % 2 == 0 for i in slots)
    return within_limit, offered >= r["guests"] + lost, free


def vans(r):
    unused = r["payload_kg"]
    for weight in r["kg"]:
        unused -= weight
    charge = r["charge_wh"]
    for km, rate in r["legs"]:
        charge -= km * rate
    return unused >= 0, r["entrance_cm"] >= r["height_cm"], charge >= r["reserve_wh"]


REFERENCES = {"h-rail": rail, "h-rooms": rooms, "h-vans": vans}


def boundaries(predicates):
    train = dict(adults=1, children=1, free=(3, 7), fare_cents=501,
                 budget_cents=752, depart=30, arrive=60, earliest=30, latest=60)
    room = dict(guests=7, staff=2, limit=9, tables=((8, True),),
                start=2, length=3, busy=(1 << 1) | (1 << 5))
    van = dict(kg=(30, 40), payload_kg=70, height_cm=215, entrance_cm=215,
               legs=((5, 200), (6, 250)), charge_wh=7500, reserve_wh=5000)
    for name, row, changes in (
        ("h-rail", train, (dict(free=(24, 24)), dict(budget_cents=751), dict(arrive=61))),
        ("h-rooms", room, (dict(staff=3), dict(tables=((7, True),)), dict(busy=16))),
        ("h-vans", van, (dict(payload_kg=69), dict(entrance_cm=214), dict(charge_wh=7499))),
    ):
        tests = predicates[name]
        assert all(p(row) is True for p in tests)
        for i, change in enumerate(changes):
            assert all(p(row | change) is (j != i) for j, p in enumerate(tests))
    # A party of two can sit together on each leg but only one seat is common.
    assert predicates["h-rail"][0](train | dict(free=(3, 6))) is False


def scan(predicates, rows, order):
    a, b, c = (predicates[i] for i in order)
    return [r for r in rows if a(r) and b(r) and c(r)]


def check_identity(out, indices, rows):
    assert len(out) == len(indices)
    assert all(row is rows[i] for row, i in zip(out, indices))


def describe(name, values, matched):
    def rejected(seq):
        return " ".join(f"{100 * sum(not v[i] for v in seq) / len(seq):5.1f}%"
                        for i in range(3))

    print(f"{name}  matched {matched}/{len(values)}  rejected {rejected(values)}")
    if name == "h-rooms":
        seated = [v for v in values if v[1]]
        print("  Among rows passing seating, rejected", rejected(seated))
        for a, b, c in ((1, 0, 2), (1, 2, 0)):
            calls = sum(1 + v[a] + (v[a] and v[b]) for v in values)
            print(f"  Order {a}{b}{c} uses {calls} predicate calls")
    if name == "h-vans":
        middle = len(values) // 2
        print("  Local rejected   ", rejected(values[:middle]))
        print("  Regional rejected", rejected(values[middle:]))


def verify(seed):
    data = cases(seed)
    replay = cases(seed)
    assert type(data) is list and len(data) == len(replay) == 3
    assert [name for name, _, _ in data] == list(REFERENCES)
    boundaries({name: predicates for name, predicates, _ in data})
    matches = {}
    for batch, other in zip(data, replay):
        name, tests, rows = batch
        label, again, fresh = other
        assert type(batch) is tuple and type(tests) is tuple and len(tests) == 3
        assert type(rows) is list and rows and rows is not fresh
        assert all(type(r) is dict for r in rows)
        assert len(set(map(id, rows))) == len(rows)
        assert name == label and rows == fresh
        assert all(x is not y for x, y in zip(rows, fresh))
        ref = REFERENCES[name]
        values = []
        for r in rows:
            actual = tuple(p(r) for p in tests)
            assert all(type(x) is bool for x in actual)
            assert actual == ref(r)
            values.append(actual)
        indices = [i for i, v in enumerate(values) if all(v)]
        assert 0 < len(indices) < len(rows)
        for k in range(3):
            assert any(not v[k] and sum(v) == 2 for v in values)
        for order in ORDERS:
            check_identity(scan(tests, rows, order), indices, rows)
        assert rows == fresh
        assert all(tuple(p(r) for p in again) == v
                   for r, v in zip(reversed(fresh), reversed(values)))
        assert rows == fresh
        matches[name] = indices
        describe(name, values, len(indices))
    del replay
    for batch, other in zip(data, cases(seed + 1)):
        assert batch[2] != other[2]
    return matches


def timings(seed, matches):
    rng = Random(8701)
    times = {name: {o: [] for o in ORDERS} for name in matches}
    creation = []
    orders = list(ORDERS)
    for _ in range(7):
        start = perf_counter_ns()
        data = cases(seed)
        creation.append(perf_counter_ns() - start)
        for name, tests, rows in data:
            rng.shuffle(orders)
            for order in orders:
                start = perf_counter_ns()
                out = scan(tests, rows, order)
                elapsed = perf_counter_ns() - start
                check_identity(out, matches[name], rows)
                times[name][order].append(elapsed)
                del out
        del data, rows
    print("Median milliseconds over seven rounds")
    print("order    ", *(f"{a}{b}{c}".rjust(7) for a, b, c in ORDERS))
    for name, t in times.items():
        print(f"{name:9}", *(f"{median(t[o]) / 1e6:7.3f}" for o in ORDERS))
    total = [sum(t[ORDERS[0]][i] for t in times.values()) for i in range(7)]
    print(f"Original order across all three batches {median(total) / 1e6:.3f} ms")
    print(f"Creation of all three batches {median(creation) / 1e6:.3f} ms")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=7421)
    parser.add_argument("--timings", action="store_true")
    args = parser.parse_args()
    expected = verify(args.seed)
    print("All checks passed")
    if args.timings:
        timings(args.seed, expected)
