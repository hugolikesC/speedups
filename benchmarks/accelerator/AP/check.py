"""Check whole booking shortlists against fresh scoring and a stable full sort."""

import re

import workload as w


ROOMS = ("main", "loft", "studio", "hall")
RUNS = ("blocking", "scene", "cues", "dress")
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
FIELDS = ({f"open_{i}" for i in range(84)} | set(RUNS)
          | {"prep_" + room for room in ROOMS} | {"crew_" + day for day in DAYS})


def integer(value):
    assert type(value) is int and abs(value) < 2**63


def apply(fields, pairs):
    assert type(pairs) is tuple
    seen = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        field, value = pair
        assert type(field) is str and re.fullmatch("[A-Za-z0-9_]{1,32}", field)
        assert field in FIELDS and field not in seen
        seen.add(field)
        integer(value)
        if field.startswith("crew_"):
            assert value in (0, 1)
        elif field in RUNS:
            assert 1 <= value <= 1440
        else:
            assert 0 <= value <= 1440
        fields[field] = value


def direct_band(item, fields):
    integer(item)
    assert 0 <= item < 336
    day = item // 48
    room = (item // 4) % 4
    session = item % 4
    opened = fields["open_" + str(item // 4)]
    staffed = session < 2 or fields["crew_" + DAYS[day]] == 1
    spare = opened - fields["prep_" + ROOMS[room]] - fields[RUNS[session]]
    raw = w.score(item, fields.__getitem__)
    integer(raw)
    assert raw == (spare if opened and staffed else -1)
    band = w.post(raw)
    integer(band)
    assert band == (sum(spare >= threshold for threshold in (0, 15, 30))
                    if opened and staffed else 0)
    return band


def verify(payload, name):
    assert type(payload) is tuple and len(payload) == 2
    saved = repr(payload)
    assert len(saved.encode("ascii")) <= 2**20
    initial, frames = payload
    fields = {}
    assert type(initial) is tuple and 1 <= len(initial) <= 128
    apply(fields, initial)
    assert fields.keys() == FIELDS
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    count = w.k()
    integer(count)
    assert count == 8
    expected = []
    total = scanned = saturated = changed = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        edits, items = frame
        apply(fields, edits)
        assert type(items) is tuple and max(8, count) <= len(items) <= 2048
        bands = [direct_band(item, fields) for item in items]
        winners = tuple(sorted(range(len(items)), key=lambda p: (-bands[p], p))[:count])
        if expected and winners != expected[-1]:
            changed += 1
        expected.append(winners)
        total += len(items)
        if bands[winners[-1]] == 3:
            saturated += 1
            scanned += winners[-1] + 1
        else:
            scanned += len(items)
    assert 1024 <= total <= 24000
    actual = w.special(payload)
    assert type(actual) is tuple and len(actual) == len(frames)
    assert len(repr(actual).encode("ascii")) <= 2**20
    for answer, (_, items), wanted in zip(actual, frames, expected):
        assert type(answer) is tuple and len(answer) == count
        for i in answer:
            integer(i)
            assert 0 <= i < len(items)
        assert answer == wanted, (answer, wanted)
    assert repr(payload) == saved
    print(name, "frames", len(frames), "shortlist changes", changed,
          "filled at maximum", saturated, "prefix positions", scanned, "of", total)
    return actual


def examples():
    openings = {0: 100, 1: 85, 2: 70, 3: 69, 12: 130, 13: 145}
    calendar = {f"open_{i}": openings.get(i, 0) for i in range(84)}
    calendar.update(("prep_" + room, 10) for room in ROOMS)
    calendar.update(zip(RUNS, (60, 75, 90, 105)))
    calendar.update(("crew_" + day, int(day != "mon")) for day in DAYS)
    small = (0, 1, 2, 3, 4, 5, 8, 12, 50, 55, 0, 16)
    codes = tuple(range(336))
    # Change a cached item while it is outside a winning prefix, then
    # put it first. Force the last window to depend on the last crew flag.
    frames = (
        ((), small),
        ((("open_0", 0), ("crew_mon", 1), ("open_3", 100)), small),
        ((), codes[::-1]),
        ((("open_83", 145),), (12,) * 8 + codes),
        ((), codes[::-1]),
        ((("crew_sun", 0), ("prep_hall", 11)), codes[::-1]),
        ((("blocking", 116), ("crew_sun", 1), ("prep_hall", 10)), codes),
        ((("dress", 115), ("crew_sun", 1)), codes[::-1]),
    )
    got = verify((tuple(reversed(tuple(calendar.items()))), frames), "examples")
    assert got[0] == (0, 8, 9, 10, 1, 4, 5, 6)
    assert got[1] == (7, 8, 9, 4, 5, 6, 0, 1)
    assert got[3] == tuple(range(8))
    assert got[4][:4] == (0, 1, 2, 3)
    assert got[5][:2] == (2, 3)


def main():
    title = w.label()
    assert type(title) is str and re.fullmatch("[A-Za-z0-9 -]{1,60}", title)
    for raw, grade in ((-1, 0), (0, 1), (14, 1), (15, 2), (29, 2), (30, 3)):
        integer(w.post(raw))
        assert w.post(raw) == grade
    examples()
    previous = {}
    records = []
    for seed in (1, 2):
        series = w.cases(seed)
        assert type(series) is dict and tuple(series) == ("ordinary", "adverse")
        assert series == w.cases(seed)
        assert series["ordinary"] != series["adverse"]
        for kind, payload in series.items():
            assert previous.get(kind) != payload
            previous[kind] = payload
            records.append((payload, verify(payload, f"{seed} {kind}")))
    for payload, expected in reversed(records):
        assert w.special(payload) == expected
    assert w.label() == title and w.k() == 8
    print("All booking checks passed")


if __name__ == "__main__":
    main()
