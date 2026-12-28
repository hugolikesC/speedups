"""Check full cycling previews by fresh evaluation and stable positional sorting."""

import re

import workload


def schema():
    bounds = {}
    for prefix, count, low, high in (("detour", 12, 0, 1), ("ride", 24, 600, 7200),
                                     ("stop", 24, 0, 11), ("closed", 12, 0, 1),
                                     ("link", 12, 0, 1200), ("wait", 16, 0, 1800)):
        for i in range(count):
            bounds[f"{prefix}_{i}"] = low, high
    return bounds


def integer(value):
    return type(value) is int and abs(value) < 2**63


def pairs(entries, bounds):
    assert type(entries) is tuple
    names = set()
    for pair in entries:
        assert type(pair) is tuple and len(pair) == 2
        field, value = pair
        assert type(field) is str and re.fullmatch("[A-Za-z0-9_]{1,32}", field)
        assert field in bounds and field not in names
        lo, hi = bounds[field]
        assert integer(value) and lo <= value <= hi
        names.add(field)


def representation(obj):
    text = repr(obj)
    assert text.isascii() and len(text) <= 1024 * 1024
    return text


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    bounds = schema()
    pairs(initial, bounds)
    assert 1 <= len(initial) <= 128 and set(dict(initial)) == set(bounds)
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        pairs(changes, bounds)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert all(integer(item) and 0 <= item < 192 for item in items)
    sizes = [len(items) for _, items in frames]
    assert 1024 <= sum(sizes) <= 24000
    assert integer(workload.k()) and workload.k() == 6 <= min(256, min(sizes))
    return sum(sizes)


def direct(payload):
    initial, frames = payload
    live = dict(initial)
    answers = []
    visits = 0
    prior = {}
    redirects = ties = 0
    for changes, items in frames:
        live.update(changes)
        current = {}
        scores = []
        for item in items:
            trace = []

            def read(name):
                trace.append(name)
                return live[name]

            seconds = workload.score(item, read)
            value = workload.post(seconds)
            assert integer(seconds) and integer(value)
            visits += len(trace)
            hub, local = divmod(item, 16)
            path = 2 * hub + live[f"detour_{hub}"]
            station = live[f"stop_{path}"]
            queue = station
            expected = live[f"ride_{path}"] + 60 * (10 + local)
            if live[f"closed_{station}"]:
                expected += live[f"link_{station}"]
                queue = station // 3 + 12
            expected += live[f"wait_{queue}"]
            assert seconds == expected
            q, r = divmod(expected, 300)
            assert value == -5 * (q + (r != 0))
            scores.append(value)
            current[hub] = tuple(trace)
        redirects += sum(h in prior and prior[h] != trail for h, trail in current.items())
        prior = current
        order = sorted(range(len(items)), key=scores.__getitem__, reverse=True)
        ties += scores[order[workload.k() - 1]] == scores[order[workload.k()]]
        answers.append(tuple(order[:workload.k()]))
    return tuple(answers), visits, redirects, ties


def verify(payload, name):
    count = validate(payload)
    frozen = representation(payload)
    expected, visits, redirects, ties = direct(payload)
    result = workload.special(payload)
    assert type(result) is tuple and len(result) == len(payload[1])
    for i, (actual, wanted) in enumerate(zip(result, expected)):
        assert type(actual) is tuple and len(actual) == workload.k()
        assert all(integer(index) for index in actual)
        assert actual == wanted, (name, i, actual, wanted)
    assert workload.special(payload) == expected and representation(payload) == frozen
    size = len(representation(result))
    changed = sum(x != y for x, y in zip(result, result[1:]))
    passes = 1 + sum(bool(changes) for changes, _ in payload[1][1:])
    print(f"{name} frames={len(result)} items={count} direct_reads={visits} "
          f"special_hub_totals={12 * passes} "
          f"redirects={redirects} cutoff_ties={ties} changed={changed} "
          f"repr={len(frozen)}/{size}")
    return result


def hand_check():
    # Eight close cards and 120 destinations beyond the short list.
    live = {name: low for name, (low, _) in schema().items()}
    for path in range(24):
        live[f"ride_{path}"] = 7200
        live[f"stop_{path}"] = path // 2
    live.update(ride_0=600, ride_2=900, ride_4=1200, link_0=600, link_1=600)
    initial = tuple(live.items())
    cards = (32, 0, 1, 16, 0, 21, 2, 33) + tuple(range(48, 168))
    changes = (
        (), (("wait_0", 1),), (("closed_0", 1),),
        (("wait_0", 1800), ("ride_1", 600), ("stop_1", 1)),
        (("detour_0", 1),), (("closed_1", 1),), (("wait_12", 300),),
        (("detour_0", 0), ("closed_0", 0)),
    )
    frames = tuple((edit, cards) for edit in changes)
    assert verify((initial, frames), "hand") == (
        (1, 4, 2, 3, 6, 0), (1, 2, 3, 4, 6, 0),
        (3, 0, 1, 4, 5, 2), (3, 0, 1, 4, 5, 2),
        (1, 4, 2, 3, 6, 0), (0, 1, 4, 2, 3, 6),
        (0, 1, 4, 7, 2, 3), (0, 7, 3, 5, 1, 4),
    )

    # Position zero can enter solely by tying the old sixth score.
    close = (48, 0, 0, 0, 0, 0, 16, 32)
    maximum = tuple((name, high) for name, (_, high) in schema().items())
    all_codes = tuple(range(192))
    extra = (
        ((), close), ((("ride_6", 900),), close), ((("ride_6", 901),), close),
        ((), close[::-1]), (maximum, (191,) * 2048), ((), all_codes),
        ((("wait_15", 1799),), all_codes[::-1]), (initial, all_codes),
    )
    answers = verify((initial[::-1], extra), "edges")
    assert answers[0] == answers[2] == (1, 2, 3, 4, 5, 6)
    assert answers[1] == (1, 2, 3, 4, 5, 0)
    assert answers[4] == tuple(range(6))
    assert workload.score(191, dict(maximum).__getitem__) == 11700
    assert workload.post(11700) == -195


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", label)
    previous = {}
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed) and label == workload.label()
        for name, payload in cases.items():
            result = verify(payload, f"seed={seed} {name}")
            if name in previous:
                old_payload, old_result = previous[name]
                assert old_payload[0] != payload[0] and old_payload[1] != payload[1]
                assert old_result != result and old_result == workload.special(old_payload)
            previous[name] = payload, result
    hand_check()
    print("All checks passed.")


if __name__ == "__main__":
    main()
