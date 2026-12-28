"""Validate complete boards by fresh scoring, independent rules and stable sorting."""

from bisect import bisect_left
import re

import workload


_NAMES = ("lake", "pines", "ridge", "grove", "creek", "dunes")


def integer(value):
    assert type(value) is int and abs(value) < 2**63


def check_pairs(pairs):
    assert type(pairs) is tuple
    seen = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        field, value = pair
        assert type(field) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", field)
        assert field not in seen
        seen.add(field)
        integer(value)
        limit = 8 if field.endswith("_staff") else 240 if field == "relief_eta" else 1440
        assert 0 <= value <= limit
    return seen


def check_shape(payload, small=False):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    fields = check_pairs(initial)
    assert 1 <= len(fields) <= 128
    required = {zone + suffix for zone in _NAMES for suffix in ("_work", "_staff")}
    assert fields == required | {"relief_eta"}
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    size = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert check_pairs(changes) <= fields
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert 1 <= workload.k() <= min(256, len(items))
        size += len(items)
        for item in items:
            integer(item)
            assert 0 <= item < 600000 and 1 <= item % 100 <= 99
    if not small:
        assert 1024 <= size <= 24000
    assert len(repr(payload).encode("ascii")) <= 2**20
    return size


def fresh(item, state):
    reads = []

    def read(field):
        reads.append(field)
        return state[field]

    raw = workload.score(item, read)
    band = workload.post(raw)
    integer(raw)
    integer(band)
    zone = _NAMES[item // 100000]
    staff, work = zone + "_staff", zone + "_work"
    crew = state[staff]
    if crew:
        wait = -(-state[work] // crew)
        assert reads == [staff, work]
    else:
        wait = state["relief_eta"]
        assert reads == [staff, "relief_eta"]
    assert raw == wait + item % 100 - item // 100 % 1000
    assert band == bisect_left((0, 15, 30, 45, 60, 75), raw)
    return raw, band


def dominated_positions(items):
    """Count earlier competitors directly, without building a search index."""
    seen = [[] for _ in _NAMES]
    excluded = set()
    for pos, item in enumerate(items):
        area = item // 100000
        margin = item // 100 % 1000 - item % 100
        if sum(other <= margin for other in seen[area]) >= workload.k():
            excluded.add(pos)
        seen[area].append(margin)
    return excluded


def check(payload, small=False, name=None):
    size = check_shape(payload, small)
    initial, frames = payload
    state = dict(initial)
    expected = []
    previous = previous_raw = None
    max_affected = changed = ties = repeats = 0
    for changes, items in frames:
        state.update(changes)
        pairs = [fresh(item, state) for item in items]
        raw, bands = zip(*pairs)
        order = sorted(range(len(items)), key=bands.__getitem__, reverse=True)
        answer = tuple(order[:workload.k()])
        if len(order) > workload.k():
            ties += bands[order[workload.k() - 1]] == bands[order[workload.k()]]
        if items == previous:
            repeats += 1
            if len(changes) == 1:
                affected = sum(a != b for a, b in zip(raw, previous_raw))
                max_affected = max(max_affected, affected)
        if expected and answer != expected[-1]:
            changed += 1
        expected.append(answer)
        previous, previous_raw = items, raw

    before = repr(payload)
    actual = workload.special(payload)
    assert repr(payload) == before
    assert type(actual) is tuple and len(actual) == len(frames)
    assert len(repr(actual).encode("ascii")) <= 2**20
    for index, (answer, correct) in enumerate(zip(actual, expected)):
        assert type(answer) is tuple and len(answer) == workload.k()
        assert len(set(answer)) == len(answer)
        for pos in answer:
            integer(pos)
            assert 0 <= pos < len(frames[index][1])
        assert answer == correct, (name, index, answer, correct)
    if name:
        print(name, "frames", len(frames), "tickets", size, "same board", repeats,
              "changed replies", changed, "ties at cutoff", ties,
              "largest single-field score change count", max_affected)
        assert changed and ties
        if name.endswith("ordinary"):
            assert repeats == len(frames) - 1 and max_affected >= 80
            board = frames[0][1]
            excluded = dominated_positions(board)
            assert all(excluded.isdisjoint(answer) for answer in actual)
            print("  fixed board", len(board), "dominated positions", len(excluded))
        else:
            assert repeats == 0
    return actual, tuple(expected)


def edges():
    values = {"relief_eta": 0}
    for name in _NAMES:
        values[name + "_staff"] = 1
        values[name + "_work"] = 15
    values.update(lake_staff=2, lake_work=28)
    initial = tuple(values.items())
    # Even positions use lake, odd positions use pines. Ticket 2 needs
    # one extra minute. At 14 minutes of waiting they all share band one.
    items = (1010, 101010, 1011, 101010, 1010, 101010, 1010, 101010, 1010, 101010)
    changes = ((), (("lake_work", 29),), (("lake_work", 31),),
               (("lake_staff", 0),), (("lake_work", 300),), (("relief_eta", 76),),
               (("lake_staff", 2), ("pines_work", 76)), (("lake_work", 1),))
    frames = tuple((edit, tuple(list(items))) for edit in changes)
    first = tuple(range(8))
    lake = (0, 2, 4, 6, 8, 1, 3, 5)
    mixed = (1, 2, 3, 5, 7, 9, 0, 4)
    expected = (first, (2, 0, 1, 3, 4, 5, 6, 7), lake, mixed, mixed,
                lake, first, (1, 3, 5, 7, 9, 0, 2, 4))
    answer, _ = check((initial, frames), small=True)
    assert answer == expected

    # Exercise the maximum board size, a reversed order, empty groups,
    # all-zero urgency, and a board with exactly eight eligible positions.
    wide = tuple((i % 6) * 100000 + (i % 160) * 100 + 1 + i % 40 for i in range(2048))
    quiet = (99901,) * 2048
    boards = (wide, wide, wide[::-1], wide[::-1], quiet, quiet, items[:8], items[:8])
    check((initial, tuple(zip(changes, boards))))

    # The final three positions can win a higher band even when absent
    # from the earliest eight positions of a broader qualifying set.
    dense = (1010,) * 125 + (1016,) * 3
    shifts = ((), (("lake_work", 18),), (("lake_work", 19),),
              (("lake_work", 0),), (("lake_staff", 0),),
              (("relief_eta", 76),), (("relief_eta", 75),),
              (("lake_staff", 2), ("lake_work", 200)))
    ordered, _ = check((initial, tuple((edit, dense) for edit in shifts)))
    tail = (125, 126, 127, 0, 1, 2, 3, 4)
    assert ordered == (tail, first, tail, tail, tail, first, tail, first)
    assert answer == expected


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", label)
    assert type(workload.k()) is int and workload.k() == 8
    saved = []
    prior = None
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert all(type(key) is str for key in cases)
        assert cases == workload.cases(seed)
        for kind, payload in cases.items():
            if prior is not None:
                assert payload[0] != prior[kind][0] and payload[1] != prior[kind][1]
            actual, expected = check(payload, name=f"{seed} {kind}")
            assert workload.special((payload[0], payload[1][:8])) == actual[:8]
            saved.append((actual, expected))
        assert label == workload.label() and workload.k() == 8
        prior = cases
    edges()
    for actual, expected in saved:
        assert actual == expected
    print(label, "checks passed")


if __name__ == "__main__":
    main()
