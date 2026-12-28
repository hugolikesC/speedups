"""Direct replay, independent path arithmetic and workload checks."""

from random import Random
from string import ascii_letters, digits

import workload


KINDS = ("pace", "front", "rear", "pick")
FIELDS = tuple(f"{kind}_{a}" for kind in KINDS for a in range(16))


def scalar(x):
    assert type(x) is int and abs(x) < 2**63


def pairs(entries):
    assert type(entries) is tuple
    names = set()
    for pair in entries:
        assert type(pair) is tuple and len(pair) == 2
        field, value = pair
        assert type(field) is str and 0 < len(field) <= 32
        assert all(c in ascii_letters + digits + "_" for c in field)
        assert field in FIELDS and field not in names
        names.add(field)
        scalar(value)
        kind = field.split("_")[0]
        lower = 1 if kind == "pace" else -1 if kind == "front" else 0
        assert lower <= value <= 36000
    return names


def explicit_leg(u, v, data):
    """Compare both permissible cross aisles with no early exit."""
    a, m = divmod(u, 16)
    b, n = divmod(v, 16)
    if a == b:
        return abs(m - n) * data[f"pace_{a}"]
    routes = []
    for side, end in (("front", -1), ("rear", 16)):
        x = data[f"{side}_{a}"]
        y = data[f"{side}_{b}"]
        if x >= 0 and y >= 0:
            walk = abs(m - end) * data[f"pace_{a}"] + abs(n - end) * data[f"pace_{b}"]
            routes.append(walk + x + y + 20 * abs(a - b))
    return min(routes)


def verify(payload):
    before = repr(payload)
    assert before.isascii() and len(before) <= 2**20
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert len(initial) <= 128 and pairs(initial) == set(FIELDS)
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    data = dict(initial)
    revisions = [0] * 16
    requests, legs = set(), set()
    total = 0
    expected = []
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        pairs(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        for key, value in changes:
            kind, aisle = key.split("_")
            if kind != "pick" and data[key] != value:
                revisions[int(aisle)] += 1
        data.update(changes)
        total += len(items)
        row = []
        for item in items:
            scalar(item)
            assert 0 <= item < 2**32
            requests.add(item)
            stops = item.to_bytes(4, "big")
            duration = 0
            for a, b in zip(stops, stops[1:]):
                duration += explicit_leg(a, b, data) + data[f"pick_{b // 16}"]
                lo, hi = sorted((a, b))
                legs.add((lo, hi, revisions[lo // 16], revisions[hi // 16]))
            score = workload.score(item, data.__getitem__)
            scalar(score)
            assert score == duration
            slots = workload.post(score)
            scalar(slots)
            assert slots == -(-duration // 100)
            row.append(slots)
        expected.append(tuple(row))
    assert 1024 <= total <= 24000
    answers = workload.special(payload)
    assert type(answers) is tuple and answers == tuple(expected)
    for row in answers:
        assert type(row) is tuple
        for value in row:
            scalar(value)
    result = repr(answers)
    assert result.isascii() and len(result) <= 2**20
    assert repr(payload) == before
    return total, len(requests), 3 * total, len(legs)


def example():
    defaults = {"pace": 10, "front": 0, "rear": 0, "pick": 50}
    initial = tuple((key, defaults[key.split("_")[0]]) for key in FIELDS)
    route, reverse, stationary = 0x0001111F, 0x1F110100, 0x11111111
    items = (route, reverse, stationary, route)
    edits = ((), (("front_0", -1),), (("pick_1", 100),), (("rear_0", 81),),
             (("front_0", 0),))
    data = dict(initial)
    durations = ((360, 360, 150, 360), (620, 620, 150, 620), (720, 670, 300, 720),
                 (801, 751, 300, 801), (460, 410, 300, 460))
    for batch, row in zip(edits, durations):
        data.update(batch)
        assert tuple(workload.score(i, data.__getitem__) for i in items) == row
    frames = tuple((batch, items) for batch in edits)
    assert workload.special((initial, frames)) == (
        (4, 4, 2, 4), (7, 7, 2, 7), (8, 7, 3, 8), (9, 8, 3, 9), (5, 5, 3, 5)
    )


def stress(seed):
    rng = Random(seed)
    initial = tuple((key, 36000) for key in reversed(FIELDS))
    frames = []
    for i, size in enumerate((7, 8, 16, 0, 1, 7, 8, 0)):
        edits = tuple((f"front_{a}", -1 if i % 2 == 0 else 0) for a in range(size))
        edits += ((f"pick_{i}", 0), (f"pace_{i}", 1), (f"rear_{i}", 0))
        fixed = (0, 0xffffffff, 0x00ff00ff, 0xff00ff00, 0x0f0010ff, 0xff10000f)
        items = fixed * 8 + tuple(rng.randrange(2**32) for _ in range(80))
        frames.append((edits, items))
    verify((initial, tuple(frames)))


def main():
    name = workload.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert all(c in ascii_letters + digits + " -" for c in name)
    example()
    streams = []
    print("seed case orders distinct-orders legs distinct-legs-by-aisle-revision")
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        for key, payload in cases.items():
            print(seed, key, *verify(payload))
        stress(seed)
        assert workload.cases(seed) == cases
        streams.append(cases)
    for key in streams[0]:
        assert streams[0][key] != streams[1][key]
    print("All checks passed.")


if __name__ == "__main__":
    main()
