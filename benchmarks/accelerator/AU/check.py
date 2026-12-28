"""Full frame comparisons against direct callbacks and explicit bay enumeration."""

import re

import workload


DEPOTS = ("dock", "gate", "park", "hill", "east", "west", "lake", "town")
TYPES = ("express", "wash", "detail", "partner")
COUNTS = (3, 3, 2, 2)
MINUTES = ((12, 20, None, 34), (None, 26, 37, 45), (None, None, 52, 75))


def _fields():
    for depot in DEPOTS:
        for pool, count in zip(TYPES, COUNTS):
            for i in range(1, count + 1):
                yield depot + "_" + pool + str(i)


def _integer(x):
    assert type(x) is int and abs(x) < 1 << 63


def _pairs(entries, names):
    assert type(entries) is tuple and len(entries) <= 128
    seen = set()
    for pair in entries:
        assert type(pair) is tuple and len(pair) == 2
        name, value = pair
        assert type(name) is str and re.fullmatch("[a-zA-Z0-9_]{1,32}", name)
        assert name in names and name not in seen
        seen.add(name)
        _integer(value)
        assert 0 <= value < 2880
    return seen


def _enumerate(ticket, current):
    depot = DEPOTS[ticket // 864]
    package = ticket % 864 // 288
    arrival = (ticket % 288) * 5
    ends = []
    for kind, count, duration in zip(TYPES, COUNTS, MINUTES[package]):
        if duration is None:
            continue
        for i in range(1, count + 1):
            key = depot + "_" + kind + str(i)
            ends.append(max(arrival, current[key]) + duration)
    best = min(ends)
    slot, remainder = divmod(best, 15)
    return best, 15 * (slot + int(remainder > 0)), ends.count(best) > 1


def _check(payload, hand=None):
    assert type(payload) is tuple and len(payload) == 2
    before = repr(payload).encode("ascii")
    assert len(before) <= 1 << 20
    initial, frames = payload
    names = set(_fields())
    assert 1 <= len(initial) <= 128 and _pairs(initial, names) == names
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    current = dict(initial)
    expected = []
    total = edits = tied = overlap = changed = 0
    previous = {}
    for j, frame in enumerate(frames):
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        _pairs(changes, names)
        edits += len(changes)
        current.update(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        total += len(items)
        row = []
        for item in items:
            _integer(item)
            assert 0 <= item < 6912
            raw = workload.score(item, current.__getitem__)
            out = workload.post(raw)
            _integer(raw)
            _integer(out)
            earliest, handoff, tie = _enumerate(item, current)
            assert (raw, out) == (earliest, handoff), (j, item, raw, out, earliest, handoff)
            row.append(out)
            tied += tie
        row = tuple(row)
        if hand is not None:
            assert row == hand[j], (j, row[:8], hand[j][:8])
        latest = dict(zip(items, row))
        for item, value in latest.items():
            if item in previous:
                overlap += 1
                changed += previous[item] != value
        previous = latest
        expected.append(row)
    assert 1024 <= total <= 24000
    result = workload.special(payload)
    assert type(result) is tuple and len(result) == len(frames)
    for j, (answer, want) in enumerate(zip(result, expected)):
        assert type(answer) is tuple and len(answer) == len(want)
        for value in answer:
            _integer(value)
        assert answer == want, (j, answer[:8], want[:8])
    assert repr(payload).encode("ascii") == before
    assert len(repr(result).encode("ascii")) <= 1 << 20
    return (result, tuple(expected)), (len(frames), edits, total, tied, overlap, changed)


def _hand():
    # Eight distinct frame scenarios. Repeat the request block to exercise
    # order and multiplicity at the minimum stream size.
    base = dict.fromkeys(_fields(), 0)
    base.update(dock_express1=600, dock_express2=620, dock_express3=620,
                dock_wash1=570, dock_wash2=650, dock_wash3=625,
                dock_detail1=570, dock_detail2=585, dock_partner1=540, dock_partner2=575)
    tickets = (108, 112, 118, 124, 396, 684, 287, 108) * 16
    changes = (
        (),
        (("dock_express3", 630),),
        (("dock_express1", 599),),
        (("dock_partner1", 620),),
        (("dock_wash1", 540),),
        (("dock_wash1", 650), ("dock_wash2", 540)),
        (("dock_detail2", 510),),
        tuple((key, base[key]) for key in ("dock_express3", "dock_express1",
              "dock_partner1", "dock_wash1", "dock_wash2", "dock_detail2")),
    )
    a = (585, 600, 615, 645, 585, 615, 1455, 585)
    b = (600, 600, 615, 645, 600, 630, 1455, 600)
    c = (570, 585, 615, 645, 570, 630, 1455, 570)
    d = (570, 585, 615, 645, 570, 600, 1455, 570)
    hand = tuple(row * 16 for row in (a, a, a, b, c, c, d, a))
    return _check((tuple(base.items()), tuple((edit, tickets) for edit in changes)), hand)


def _sweep():
    # Touch every depot, package and possible arrival tick. Apply the full
    # first refresh in a different order from the initial fields.
    times = ((0, 0, 0, 0), (650, 571, 523, 431), (2879, 2879, 2879, 2879),
             (20, 18, 15, 0), (1426, 1392, 1331, 1200), (553, 550, 548, 539),
             (605, 901, 721, 610), (90, 60, 30, 1))
    initial = tuple((field, 0) for field in reversed(tuple(_fields())))
    updates = []
    for depot, pool_times in zip(DEPOTS, times):
        for kind, count, free in zip(TYPES, COUNTS, pool_times):
            for i in range(1, count + 1):
                updates.append((depot + "_" + kind + str(i), free))
    frames = tuple((tuple(updates) if j == 0 else (), tuple(range(864*j, 864*(j+1))))
                   for j in range(8))
    return _check((initial, frames))


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", label)
    prior, saved = {}, []
    print("Seed / case / frames / edits / requests / ties for earliest / recurring tickets / changed quotes")
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed) and workload.label() == label
        for name, payload in cases.items():
            if name in prior:
                assert all(a != b for a, b in zip(prior[name], payload))
            answers, counts = _check(payload)
            saved.append(answers)
            print(seed, name, *counts)
        prior = cases
    saved.extend((_hand()[0], _sweep()[0]))
    assert all(answer == expected for answer, expected in saved)
    print("PASS", len(saved), "complete retained runs")


if __name__ == "__main__":
    main()
