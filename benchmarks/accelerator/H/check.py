"""Validate payloads and check every work order against two calculations."""

import re
import workload


def integer(value):
    return type(value) is int and abs(value) < 1 << 63


def validate_changes(changes, state=None):
    assert type(changes) is tuple
    seen = set()
    for pair in changes:
        assert type(pair) is tuple and len(pair) == 2
        key, value = pair
        assert type(key) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", key)
        assert key not in seen and (state is None or key in state)
        seen.add(key)
        assert integer(value) and value >= 0
        if key.startswith(("campers_", "visitors_")):
            assert value <= 9999
        else:
            assert value in (0, 1)


def independent(item, state):
    park = item // 1000
    kind = (item // 100) % 10
    minutes = item % 100
    assert kind in (1, 2, 3) and 1 <= minutes <= 99
    c = state[f"campers_{park}"]
    d = state[f"visitors_{park}"]
    if state[f"open_{park}"] == 0:
        return 0
    if kind == 1:
        visits = 1 + state["late"] + sum(c+d >= t for t in (80, 160, 240, 320))
    elif kind == 2:
        visits = 0
        if state[f"kitchen_{park}"] and c:
            visits = state["late"] + sum(c > t for t in (0, 60, 120, 180))
    else:
        visits = sum(d > t for t in (0, 35, 70, 105))
    return minutes * visits


def verify(payload, label):
    assert type(payload) is tuple and len(payload) == 2
    stored = repr(payload)
    assert stored.isascii() and len(stored) <= 1 << 20
    initial, frames = payload
    validate_changes(initial)
    assert 1 <= len(initial) <= 128
    live = dict(initial)
    parks = [name[5:] for name in live if name.startswith("open_")]
    assert parks and all(1 <= int(p) <= 99 and p == str(int(p)) for p in parks)
    keys = {f"{field}_{p}" for p in parks
            for field in ("campers", "visitors", "open", "kitchen")}
    assert live.keys() == keys | {"late"}
    assert type(frames) is tuple and 8 <= len(frames) <= 48

    expected = []
    total = single = stable = most = affected = 0
    previous = None
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        validate_changes(changes, live)
        edits = [key for key, val in changes if live[key] != val]
        if previous is None or "late" in edits:
            affected += len(parks)
        else:
            affected += len({key.split("_")[1] for key in edits})
        live.update(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        total += len(items)
        row = []
        for item in items:
            assert integer(item) and item > 0
            score = workload.score(item, live.__getitem__)
            assert integer(score) and score == independent(item, live)
            result = workload.post(score)
            assert integer(result) and result == (0 if not score else 1 + (score-1)//15)
            row.append(result)
        row = tuple(row)
        if len(edits) == 1 and previous == items:
            single += 1
            diff = sum(x != y for x, y in zip(expected[-1], row))
            most = max(most, diff)
            stable += diff == 0
        previous = items
        expected.append(row)
    assert 1024 <= total <= 24000
    answers = workload.special(payload)
    assert type(answers) is tuple and answers == tuple(expected)
    assert all(type(row) is tuple and all(integer(x) for x in row) for row in answers)
    assert repr(answers).isascii() and len(repr(answers)) <= 1 << 20
    assert repr(payload) == stored
    print(label, "frames", len(frames), "items", total, "affected park profiles", affected)
    if single:
        print("  one changed field with the same roster", single,
              "stable replies", stable, "most positions changed", most)
    return answers


def by_hand():
    initial = (("campers_2", 59), ("open_2", 1), ("kitchen_2", 1),
               ("visitors_2", 20), ("late", 0))
    route = (2115, 2208, 2316, 2107, 2299, 2301, 2199, 2115)
    off = (0,) * 8
    reopened = (6, 0, 5, 3, 0, 1, 40, 6)
    examples = (
        ((("campers_2", 60),), route, (2, 1, 2, 1, 7, 1, 14, 2)),
        ((("late", 1),), route, (3, 2, 2, 2, 14, 1, 20, 3)),
        ((("visitors_2", 0),), route, (2, 2, 0, 1, 14, 0, 14, 2)),
        ((("open_2", 0),), route, off),
        ((("campers_2", 300), ("visitors_2", 300), ("kitchen_2", 0)), route, off),
        ((("open_2", 1),), route, reopened),
        ((), route[::-1], reopened[::-1]),
        ((("kitchen_2", 1),), route, (6, 3, 5, 3, 33, 1, 40, 6)),
    )
    frames = tuple((edits, items * 16) for edits, items, _ in examples)
    answers = verify((initial, frames), "hand")
    assert answers == tuple(row * 16 for _, _, row in examples)


def boundaries():
    initial = (("open_99", 1), ("kitchen_1", 1), ("open_1", 1), ("visitors_99", 0),
               ("campers_1", 75), ("late", 1), ("campers_99", 10), ("kitchen_99", 1),
               ("visitors_1", 85))
    all_items = tuple(99000 + 100*k + m for k in (3, 1, 2) for m in range(1, 100))
    route = (1115, 1230, 1308) + all_items + (1115,)
    limits = ((0, 0), (1, 1), (59, 20), (60, 20), (61, 34), (120, 35), (121, 36),
              (179, 70), (180, 71), (181, 105), (240, 106), (241, 0), (300, 20), (9999, 9999))
    frames = []
    for i, (c, d) in enumerate(limits):
        changes = (("campers_99", c), ("visitors_99", d), ("late", i % 2))
        frames.append((changes, route if i else (route * 7)[:2048]))
    verify((initial, tuple(frames)), "boundaries")


def main():
    if not __debug__:
        raise SystemExit("enable assertions")
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", label)
    for value in range(595):
        output = workload.post(value)
        assert integer(output) and output == (0 if value == 0 else 1 + (value-1)//15)
    first = None
    for seed in (1, 2):
        jobs = workload.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == workload.cases(seed)
        for name, payload in jobs.items():
            if first is not None:
                assert payload != first[name]
            assert 3000 <= sum(len(items) for _, items in payload[1]) <= 8000
            replies = verify(payload, f"{seed} {name}")
            assert replies == workload.special(payload)
        first = jobs
    by_hand()
    boundaries()
    print("PASS ordered replies, types, bounds and deterministic generation")


if __name__ == "__main__":
    main()
