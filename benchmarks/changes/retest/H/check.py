"""Exhaustive cache-state oracle, interval feasibility and end-to-end examples."""
from argparse import ArgumentParser
from copy import deepcopy
from itertools import combinations, product
from random import Random

from offline import frame_minimum, minimum, replay, schedule, trace


POLICIES = ("latest", "retained", "multi")


def brute_force(pages, slots, *, policy="latest", bypass=True):
    """Minimize over all legal resident sets. No interval assumptions."""
    if slots < 0 or (pages and slots == 0 and not bypass):
        raise ValueError("infeasible capacity")
    if policy not in POLICIES:
        raise ValueError("unknown policy")
    costs = {frozenset(): 0}
    for page in pages:
        updated = {}
        for held, cost in costs.items():
            paid = cost + (page not in held)
            available = held | {page}
            for n in range(min(slots, len(available)) + 1):
                for subset in combinations(available, n):
                    if not bypass and page not in subset:
                        continue
                    if policy != "multi" and len({p[0] for p in subset}) != n:
                        continue
                    if policy == "latest" and any(
                            p[0] == page[0] and p != page for p in subset):
                        continue
                    nxt = frozenset(subset)
                    if nxt not in updated or paid < updated[nxt]:
                        updated[nxt] = paid
        costs = updated
    return min(costs.values())


def brute_frames(batches, slots):
    """Enumerate states at frame boundaries with free within-frame scratch."""
    costs = {frozenset(): 0}
    for batch in batches:
        wanted = frozenset(batch)
        ids = {p[0] for p in wanted}
        updated = {}
        for held, cost in costs.items():
            paid = cost + len(wanted - held)
            pool = wanted.union(p for p in held if p[0] not in ids)
            for size in range(min(slots, len(pool)) + 1):
                for subset in combinations(pool, size):
                    nxt = frozenset(subset)
                    if nxt not in updated or paid < updated[nxt]:
                        updated[nxt] = paid
        costs = updated
    return min(costs.values())


def compare_frames():
    a, b = ("A", 0), ("B", 0)
    assert minimum((a, b, a, b), 1) == 3
    assert frame_minimum((a, b, a, b), [1, 2, 1], 1) == 2
    assert frame_minimum((a, a), [2], 0) == 1
    rng = Random(314)
    for _ in range(100):
        batches = []
        for _ in range(7):
            current = {q: rng.randrange(2) for q in "ABCD"}
            batches.append([(q, current[q]) for q in rng.choices("ABCD", k=rng.randrange(7))])
        pages = [page for batch in batches for page in batch]
        for slots in range(4):
            assert frame_minimum(pages, map(len, batches), slots) == brute_frames(batches, slots)
    return 400


def legal(pages, slots, plan, policy, bypass):
    starts = dict(plan)
    assert len(starts) == len(plan)
    held = {}
    for i, page in enumerate(pages):
        if i in held:
            assert held.pop(i) == page
        if not bypass:
            assert len(held) < slots
        if policy == "latest" or (policy == "retained" and not bypass):
            assert all(other[0] != page[0] for other in held.values())
        if i in starts:
            j = starts[i]
            assert i < j < len(pages) and j not in held and page == pages[j]
            held[j] = page
        assert len(held) <= slots
        if policy != "multi":
            assert len({p[0] for p in held.values()}) == len(held)
    assert not held


def compare(pages, run=None):
    tests = 0
    for policy, bypass in product(POLICIES, (False, True)):
        for k in range(int(bool(pages) and not bypass), 4):
            opts = dict(policy=policy, bypass=bypass)
            plan = schedule(pages, k, **opts)
            legal(pages, k, plan, policy, bypass)
            target = brute_force(pages, k, **opts)
            assert len(pages) - len(plan) == target, (pages, k, opts, plan, target)
            if run is not None:
                run(plan, target)
            tests += 1
    return tests


def branch(q, read):
    if q == "constant":
        return False
    key = "route/" + q
    dest = read(key)
    again = read(key)  # Repeated reads, including missing keys.
    assert again == dest
    return read(dest) if type(dest) is str else dest


def dynamic():
    initial = {"route/A": "x", "x": 0, "route/B": "z", "z": b"ok"}
    frames = [
        ({}, ["A", "B", "A", "constant"]),
        ({"x": 0, "absent": None}, ["A"]),
        ({"x": b"0"}, []),
        ({"x": 0}, ["A"]),
        ({"route/A": "y", "y": 0}, ["A", "A"]),
        ({"x": 9}, ["A", "B"]),
        ({"y": None}, ["A", "C"]),
        ({"x": 0, "route/A": "x"}, ["A", "constant"]),
    ]
    expected = [[0, b"ok", 0, False], [0], [], [0], [0, 0], [0, b"ok"],
                [None, None], [0, False]]
    original = deepcopy((initial, frames))
    examples = 0
    for eager in (False, True):
        pages = trace(branch, initial, iter(frames), eager=eager)
        assert pages[0] == pages[2] == pages[4]
        assert (pages[4] == pages[5]) is (not eager)  # Restored between requests.
        assert pages[5] != pages[6] == pages[7] == pages[8]
        assert pages[8] != pages[10]  # An observed value was deleted.
        assert (pages[0] == pages[12]) is (not eager)
        assert pages[3][1] == () and len(pages[0][1]) == 3

        def run(plan, target):
            calls = []
            consumed = []

            def count(q, read):
                calls.append(q)
                return branch(q, read)

            def stream():
                for frame in frames:
                    consumed.append(1)
                    yield frame

            outputs = []
            for out in replay(count, initial, stream(), plan, eager=eager):
                outputs.append(out)
                assert len(outputs) == len(consumed)
            assert len(calls) == target
            assert len(set(map(id, outputs))) == len(expected)
            assert outputs == expected
            assert [list(map(type, x)) for x in outputs] == [list(map(type, x)) for x in expected]

        examples += compare(pages, run)
    assert (initial, frames) == original
    # Advice learned on one stream must never silently reuse an invalid hit.
    for edits, final, eager in (
        ({"x": "0"}, "A", False),
        ({}, "B", False),
        ({"route/A": "y", "y": 0}, "A", False),
        ({"x": 0}, "A", True),
    ):
        altered = [({}, ["A"]), ({"x": 1}, []), (edits, [final])]
        try:
            list(replay(branch, initial, iter(altered), ((0, 1),), eager=eager))
        except ValueError:
            continue
        raise AssertionError("accepted invalid retention advice")
    return examples


def examples():
    a, b, c, x = ("A", 0), ("B", 0), ("C", 0), ("A", 1)
    assert minimum((a, b, a), 1) == 2
    assert minimum((a, b, a), 1, bypass=False) == 3
    assert minimum((a, a, a), 1, bypass=False) == 1
    assert minimum((a, a), 0) == 2
    assert minimum((), 0, bypass=False) == 0
    try:
        minimum((a,), 0, bypass=False)
    except ValueError:
        pass
    else:
        raise AssertionError("compulsory admission without storage")
    versions = (a, x, a, x)
    assert [minimum(versions, 2, policy=p) for p in POLICIES] == [4, 3, 2]
    conflict = (a, b, c, c, x, a, b, x)
    assert minimum(conflict, 2, policy="retained") == 5
    return compare(versions) + compare(conflict)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--length", type=int, default=5, help="exhaustive word length limit")
    args = parser.parse_args()
    total = examples() + dynamic()
    grouped = compare_frames()
    symbols = (("A", 0), ("A", 1), ("B", 0), ("C", 0))
    for length in range(args.length + 1):
        for pages in product(symbols, repeat=length):
            total += compare(pages)
    rng = Random(127)
    pool = symbols + (("B", 1), ("C", 1))
    for _ in range(32):
        total += compare(tuple(rng.choice(pool) for _ in range(11)))
    print(f"{total} position schedules and {grouped} frame minima match exhaustive states")


if __name__ == "__main__":
    main()
