"""Validate every frame against fresh scoring and a stable full sort."""

import re

from workload import cases, k, label, post, score, special


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def integer(value):
    return type(value) is int and -(1 << 63) < value < (1 << 63)


def field_domains():
    return {**{f"order{p}": range(7) for p in range(6)},
            **{f"quota{p}": range(1, 5) for p in range(6)},
            **{f"award{g}": range(1, 6) for g in range(1, 7)}}


def validate_pairs(pairs, domains):
    require(type(pairs) is tuple, "field list")
    names = set()
    for pair in pairs:
        require(type(pair) is tuple and len(pair) == 2, "field pair")
        key, value = pair
        require(type(key) is str and re.fullmatch("[a-zA-Z0-9_]{1,32}", key), key)
        require(key in domains and key not in names, key)
        require(integer(value) and value in domains[key], pair)
        names.add(key)
    return names


def validate(payload):
    require(type(payload) is tuple and len(payload) == 2, "payload")
    initial, frames = payload
    domains = field_domains()
    require(validate_pairs(initial, domains) == set(domains), "initial fields")
    require(1 <= len(initial) <= 128, "field count")
    require(type(frames) is tuple and 8 <= len(frames) <= 48, "frames")
    require(integer(k()) and 1 <= k() <= 256, "k")
    total = 0
    for frame in frames:
        require(type(frame) is tuple and len(frame) == 2, "frame")
        changes, items = frame
        validate_pairs(changes, domains)
        require(type(items) is tuple and max(8, k()) <= len(items) <= 2048, "turns")
        total += len(items)
        for item in items:
            require(integer(item) and item >> 24 in (1, 2, 4, 8, 16, 32), item)
            require(1 <= (item & 0xffffff).bit_count() <= 8, "cargo count")
    require(1024 <= total <= 24000, total)
    require(len(repr(payload).encode("ascii")) <= 1048576, "payload size")
    return total


def coins_by_tile(item, fields):
    # Decode the actual pieces, separately from the mask arithmetic.
    port = (1, 2, 4, 8, 16, 32).index(item >> 24)
    wanted = fields[f"order{port}"]
    gross = matching = 0
    for tile in range(24):
        if item & (1 << tile):
            gross += 3
            if 1 + tile // 4 == wanted:
                matching += 1
    if wanted and matching >= fields[f"quota{port}"]:
        gross += fields[f"award{wanted}"]
    return gross


def direct(payload):
    initial, frames = payload
    fields = dict(initial)
    result = []
    for changes, items in frames:
        fields.update(changes)
        points = []
        for item in items:
            raw = score(item, fields.__getitem__)
            grade = post(raw)
            require(integer(raw) and raw == coins_by_tile(item, fields), ("coins", item))
            require(integer(grade) and grade == divmod(raw, 4)[0], ("points", item))
            points.append(grade)
        # Equal scores stay in their original order, including repeated items.
        order = sorted(range(len(items)), key=points.__getitem__, reverse=True)
        result.append(tuple(order[:k()]))
    return tuple(result)


def verify(actual, expected):
    require(type(actual) is tuple and len(actual) == len(expected), "frame count")
    for t, (got, wanted) in enumerate(zip(actual, expected)):
        require(type(got) is tuple and len(got) == k(), ("rank length", t))
        require(all(integer(pos) for pos in got), ("rank type", t))
        require(got == wanted, ("frame", t, got, wanted))
    require(len(repr(actual).encode("ascii")) <= 1048576, "result size")


def exercise(payload, saved):
    total = validate(payload)
    expected = direct(payload)
    result = special(payload)
    verify(result, expected)
    saved.append((result, expected))
    return total, result


def play(port, *tiles):
    return (1 << (24 + port)) + sum(1 << tile for tile in tiles)


def edge_cases(saved):
    fields = {name: options.start for name, options in field_domains().items()}
    initial = tuple(reversed(tuple(fields.items())))
    eligible = play(0, 0, 1, 4, 5, 6, 7, 8)
    log = (eligible, play(1, *range(8)), play(0, *range(4, 11)),
           play(0, 0, 1, 4, 5, 6, 7), play(1, *range(5)), eligible,
           play(1, *range(4)), play(1, *range(3)), play(1, 0, 1),
           play(0, 0, *range(4, 10)))
    extended = log + (play(0, 0), play(0, 1))
    tiny = play(5, 23)
    last = play(5, *range(16, 24))
    tied = (eligible,) * 16 + (log[1],) * 16
    longer = tied + (log[1],) * 8
    frames = (
        ((("order0", 1), ("quota0", 2), ("award1", 3)), log),
        ((("award1", 2),), log),
        ((("order0", 0),), log),
        ((("quota0", 1), ("award1", 5)), extended),
        ((("order0", 1),), extended + (play(0, *range(8)),)),
        ((), log[::-1][:8]),
        ((), (tiny,) * 2048),
        ((("order5", 6), ("quota5", 4), ("award6", 5)), (tiny,) * 2047 + (last,)),
        ((("order5", 0), ("award1", 3)), tied),
        ((), longer),
        ((("award1", 2),), longer),
    )
    _, answer = exercise((initial, frames), saved)
    # Hand tally. In the first frame the two eligible seven-tile turns
    # tie an eight-tile turn at six points. The award then falls by one.
    require(answer[:3] == ((0, 1, 5, 2, 3, 9, 4, 6),
                           (1, 0, 2, 3, 5, 9, 4, 6),
                           (1, 0, 2, 5, 9, 3, 4, 6)), "hand ranking")
    require(answer[3] == answer[2] and answer[4][0] == 12, "suspended rule")
    require(answer[6] == tuple(range(8)), "same item repeated")
    require(answer[7] == (2047, 0, 1, 2, 3, 4, 5, 6), "last position")
    require(answer[8:] == (tuple(range(8)), tuple(range(8)), tuple(range(16, 24))),
            "earlier ties from a smaller shipment and an appended tie")

    # All sizes, ports and cargo families with reorders and rule changes.
    plays = tuple(play(p, *((start + j) % 24 for j in range(size)))
                  for p in range(6) for start in range(0, 24, 4) for size in range(1, 9))
    sweep = []
    for t in range(48):
        changes = ((f"order{t % 6}", t % 7), (f"quota{t % 6}", 1 + t % 4),
                   (f"award{1 + t % 6}", 1 + t % 5))
        cut = (t * 43) % len(plays)
        sweep.append((changes, plays[cut:] + plays[:cut]))
    exercise((initial, tuple(sweep)), saved)


def main():
    name = label()
    require(type(name) is str and re.fullmatch(r"[a-zA-Z0-9 -]{1,60}", name), "label")
    require(k() == 8, "number of winners")
    saved = []
    previous = None
    for seed in (1, 2):
        streams = cases(seed)
        require(type(streams) is dict and tuple(streams) == ("ordinary", "adverse"), "cases")
        require(streams == cases(seed) and label() == name, "determinism")
        for kind, payload in streams.items():
            if previous is not None:
                require(payload[1] != previous[kind][1], "seed variation")
            total, answer = exercise(payload, saved)
            require(len(set(answer)) > 1, "unchanging ranking")
            unique = {item for _, items in payload[1] for item in items}
            print(seed, kind, len(answer), "frames", total, "turns", len(unique), "codes")
        previous = streams
    edge_cases(saved)
    for result, expected in saved:
        verify(result, expected)
    print("All comparisons passed, including retained answers.")


if __name__ == "__main__":
    main()
