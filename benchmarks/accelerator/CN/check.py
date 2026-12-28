"""Verify the direct pipeline, fixed-point arithmetic and cached previews."""

import re

import workload


def integer(value, lo, hi):
    assert type(value) is int and lo <= value <= hi and abs(value) < 1 << 63


def limits():
    result = {"solo": (-1, 15)}
    for family, n, high in (("folder", 4, 255), ("show", 16, 1), ("opacity", 16, 255),
                            ("masked", 16, 1), ("mask", 16, 255), ("flow", 8, 255),
                            ("curve", 8, 3), ("floor", 8, 63)):
        for i in range(n):
            result[f"{family}_{i}"] = 0, high
    return result


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and 1 <= len(initial) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    bounds = limits()

    def check_fields(pairs):
        assert type(pairs) is tuple
        names = set()
        for pair in pairs:
            assert type(pair) is tuple and len(pair) == 2
            key, value = pair
            assert type(key) is str and re.fullmatch("[a-zA-Z0-9_]{1,32}", key)
            assert key in bounds and key not in names
            integer(value, *bounds[key])
            names.add(key)
        return names

    assert check_fields(initial) == set(bounds)
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        check_fields(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        for item in items:
            integer(item, 0, 8191)
        total += len(items)
    assert 1024 <= total <= 24000
    assert len(repr(payload).encode("ascii")) <= 1 << 20


def arithmetic(item, config):
    context, p = divmod(item, 64)
    layer, tool = divmod(context, 8)
    if not config[f"show_{layer}"] or config["solo"] not in (-1, layer):
        return 0, 0
    curve = config[f"curve_{tool}"]
    # Inverse quadratic evaluated as a polynomial before rounding.
    numerator = (3969, p * 63, p * p, p * (126 - p))[curve]
    response = (2 * numerator + 63) // 126
    weight = 63 * response + (63 - response) * config[f"floor_{tool}"]
    mask = config[f"mask_{layer}"] if config[f"masked_{layer}"] else 255
    raw = (weight * config[f"flow_{tool}"] * config[f"opacity_{layer}"]
           * mask * config[f"folder_{layer // 4}"])
    unit = 255 ** 3 * 63 ** 2
    return raw, (2 * raw + unit) // (2 * unit)


def direct(payload):
    initial, frames = payload
    config = dict(initial)
    answers = []
    for changes, items in frames:
        config.update(changes)
        row = []
        for item in items:
            raw = workload.score(item, config.__getitem__)
            value = workload.post(raw)
            integer(raw, 0, 255 ** 4 * 3969)
            integer(value, 0, 255)
            assert (raw, value) == arithmetic(item, config)
            row.append(value)
        answers.append(tuple(row))
    return tuple(answers)


def exact(got, want):
    assert type(got) is tuple and len(got) == len(want)
    for index, (a, b) in enumerate(zip(got, want)):
        assert type(a) is tuple and len(a) == len(b)
        assert all(type(v) is int for v in a)
        assert a == b, (index, a, b)
    assert len(repr(got).encode("ascii")) <= 1 << 20


def verify(payload, hand=None):
    validate(payload)
    wanted = direct(payload)
    if hand is not None:
        exact(wanted, hand)
    got = workload.special(payload)
    exact(got, wanted)
    initial, frames = payload
    exact(workload.special((initial[::-1], frames)), wanted)
    exact(got, wanted)
    return got, wanted


def edges():
    config = {name: high for name, (_, high) in limits().items()}
    config["solo"] = -1
    for layer in range(16):
        config[f"masked_{layer}"] = 0
    for tool in range(8):
        config[f"curve_{tool}"] = tool % 4
        config[f"floor_{tool}"] = 0
    initial = tuple(config.items())
    items = (0, 64, 85, 127, 639, 597, 2048, 85)
    changes = ((), (("opacity_0", 128),), (("mask_0", 0),), (("masked_0", 1),),
               (("solo", 1), ("floor_1", 63)), (("show_1", 0),),
               (("solo", -1), ("show_1", 1), ("opacity_0", 255),
                ("masked_0", 0), ("flow_1", 85), ("folder_1", 0)),
               (("curve_1", 0), ("floor_1", 0)))
    expected = ((255, 0, 85, 255, 255, 85, 255, 85),
                (128, 0, 43, 128, 255, 85, 255, 43),
                (128, 0, 43, 128, 255, 85, 255, 43),
                (0, 0, 0, 0, 255, 85, 255, 0),
                (0, 0, 0, 0, 255, 255, 0, 0),
                (0,) * 8,
                (255, 85, 85, 85, 85, 85, 0, 85),
                (85, 0, 85, 85, 85, 85, 85, 255))
    # Repeat the hand-worked eight-sample swatch to meet the batch minimum.
    frames = tuple((patch, (items if j < 7 else items[::-1]) * 16)
                   for j, patch in enumerate(changes))
    verify((initial, frames), tuple(row * 16 for row in expected))

    # Revisit earlier selections after changes on a different selection.
    head, tail = tuple(range(512)), tuple(range(7680, 8192))
    verify((initial, (
        ((), head), ((("opacity_0", 1), ("folder_0", 1)), tail),
        ((("masked_15", 1), ("mask_15", 1)), head),
        ((("flow_7", 1),), tail), ((("show_15", 0),), tail),
        ((("folder_0", 255), ("opacity_0", 255)), head),
        ((("curve_3", 2), ("floor_3", 31)), head),
        ((("show_15", 1), ("flow_7", 255)), tail),
    )))


def main():
    title = workload.label()
    assert type(title) is str and re.fullmatch("[a-zA-Z0-9 -]{1,60}", title)
    previous = None
    retained = []
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed)
        for name, payload in cases.items():
            assert previous is None or previous[name] != payload
            pair = verify(payload)
            retained.append(pair)
            answers = pair[0]
            selections = [items for _, items in payload[1]]
            print(seed, name, len(answers), "frames", sum(map(len, selections)), "items",
                  len(set(selections)), "distinct selections",
                  sum(a == b for a, b in zip(answers, answers[1:])), "unchanged replies")
        assert cases == workload.cases(seed)
        previous = cases
    edges()
    for pair in retained:
        exact(*pair)
    print("PASS direct, arithmetic, specialist, hand example and pressure sweeps")


if __name__ == "__main__":
    main()
