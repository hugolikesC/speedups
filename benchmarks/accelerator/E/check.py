"""Check the WATCH contract, a hand calculation and all generated answers."""

import re
from itertools import permutations

import workload as w


def plain_tuple(value, lo, hi):
    assert type(value) is tuple and lo <= len(value) <= hi


def integer(value, lo, hi):
    assert type(value) is int and lo <= value <= hi and abs(value) < 2**63


def fits(value):
    text = repr(value)
    assert text.isascii() and len(text) <= 2**20


def records(pairs):
    plain_tuple(pairs, 0, 128)
    result = {}
    for pair in pairs:
        plain_tuple(pair, 2, 2)
        name, value = pair
        assert type(name) is str and re.fullmatch(r"[a-zA-Z0-9_]{1,32}", name)
        assert name not in result
        suffix = name.split("_")[1]
        if suffix == "on":
            integer(value, 0, 1)
        elif suffix == "g":
            integer(value, 0, 65535)
        else:
            integer(value, 1, 2000)
        result[name] = value
    return result


def enumerate_capacity(item, fields):
    """Independent model using all allowed permutations and a divisor search."""
    grams, routing = divmod(item, 256)
    lane, kind = divmod(routing, 32)
    profile, tip = divmod(kind, 2)
    line = f"L{lane}_"
    x, y, z = (fields[line + axis] for axis in "xyz")
    a, b, c = (fields[f"C{profile}_{axis}"] for axis in "xyz")
    rotations = permutations((a, b, c)) if tip else ((a, b, c), (b, a, c))
    space = max((x // u) * (y // v) * (z // h) for u, v, h in rotations)
    lift = fields[line + "on"] * fields[line + "g"] // grams
    count = min(space, lift)
    group = max((p for p in range(1, min(48, count) + 1) if 48 % p == 0), default=0)
    return count, group


def direct(payload):
    plain_tuple(payload, 2, 2)
    fits(payload)
    initial, frames = payload
    fields = records(initial)
    expected = {f"L{i}_{a}" for i in range(8) for a in ("x", "y", "z", "on", "g")}
    expected.update(f"C{i}_{a}" for i in range(16) for a in "xyz")
    assert fields.keys() == expected
    plain_tuple(frames, 8, 48)
    replies = []
    for frame in frames:
        plain_tuple(frame, 2, 2)
        changes, items = frame
        delta = records(changes)
        assert delta.keys() <= fields.keys()
        fields.update(delta)
        plain_tuple(items, 8, 2048)
        row = []
        for item in items:
            integer(item, 256, (1 << 24) - 1)
            value = w.score(item, fields.__getitem__)
            integer(value, 0, 65535)
            group = w.post(value)
            integer(group, 0, 48)
            assert (value, group) == enumerate_capacity(item, fields)
            row.append(group)
        replies.append(tuple(row))
    assert 1024 <= sum(map(len, replies)) <= 24000
    result = tuple(replies)
    fits(result)
    return result


def checked(payload):
    before = repr(payload)
    answer = direct(payload)
    got = w.special(payload)
    assert repr(payload) == before
    plain_tuple(got, len(answer), len(answer))
    for row, wanted in zip(got, answer):
        plain_tuple(row, len(wanted), len(wanted))
        for value in row:
            integer(value, 0, 48)
        assert row == wanted
    fits(got)
    return got, answer


def example():
    tote = (("x", 300), ("y", 200), ("z", 120), ("g", 3600), ("on", 1))
    carton = (("x", 100), ("y", 60), ("z", 150))
    initial = (tuple((f"L{i}_{a}", n) for i in range(8) for a, n in tote)
               + tuple((f"C{i}_{a}", n) for i in range(16) for a, n in carton))
    # At most eight tipped cartons in two layers. Upright cartons are too tall.
    small = tuple((m << 8) | bit for m, bit in (
        (450, 1), (450, 0), (451, 1), (600, 1), (601, 1), (3600, 1), (3601, 1), (450, 1)))
    fields = dict(initial)
    assert tuple(w.score(i, fields.__getitem__) for i in small) == (8, 0, 7, 6, 5, 1, 0, 8)

    # Exercise each routing byte, including mass extremes and simultaneous edits.
    probes = tuple((m << 8) | key for key in range(256)
                   for m in (1, 450, 451, 3600, 3601, 65535))
    loads = (65535, 47, 1, 0, 3600, 48, 700, 1800)
    reset = (tuple((f"C{i}_{a}", 1) for i in range(16) for a in "xyz")
             + tuple((f"L{i}_g", g) for i, g in enumerate(loads)) + (("L0_on", 1),))
    edges = tuple((m << 8) | (lane << 5) | low
                  for lane, g in enumerate(loads) for low in (0, 31)
                  for p in range(1, 49) if 48 % p == 0
                  for m in (g // p - 1, g // p, g // p + 1) if 1 <= m <= 65535)
    # 451 g still permits six after a one-gram edit, but 600 g no longer does.
    pair = (small[3], small[2]) * 4
    frames = (
        ((), small),
        ((("L0_g", 1800),), small),
        ((("L0_on", 0),), small),
        ((), probes),
        (reset, edges),
        ((("L0_x", 1), ("L7_g", 65535), ("C15_x", 2000), ("C0_y", 2000)), probes),
        ((("L0_y", 1), ("L0_z", 1), ("C15_x", 1), ("C0_y", 1)), probes[::-1]),
        (initial[::-1], probes),
        ((), pair),
        ((("L0_g", 3599),), pair),
    )
    got, _ = checked((initial[::-1], frames))
    assert got[:3] == ((8, 0, 6, 6, 4, 1, 0, 8), (4, 0, 3, 3, 2, 0, 0, 4), (0,) * 8)
    assert got[-2:] == ((6,) * 8, (4, 6) * 4)


def fresh_hits(payload, answer):
    """Count provable positive interval hits on previously unseen request codes."""
    initial, frames = payload
    fields = dict(initial)
    last = {}
    seen = set()
    count = 0
    for (changes, items), row in zip(frames, answer):
        edited = {name.split("_")[0] for name, n in changes if fields[name] != n}
        fields.update(changes)
        if edited:
            last = {key: group for key, group in last.items()
                    if f"L{key >> 5}" not in edited and f"C{(key >> 1) & 15}" not in edited}
        for item, group in zip(items, row):
            key = item & 255
            if item not in seen and group > 0 and last.get(key) == group:
                count += 1
            last[key] = group
            seen.add(item)
    return count, len(seen)


def main():
    if not __debug__:
        raise RuntimeError("Checks require assertions")
    title = w.label()
    assert type(title) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", title)
    for n in (*range(65), 65535):
        out = w.post(n)
        integer(out, 0, 48)
        assert out == max((p for p in range(1, 49) if p <= n and 48 % p == 0), default=0)
    example()
    saved = []
    first = {}
    for seed in (1, 2):
        streams = w.cases(seed)
        assert type(streams) is dict and tuple(streams) == ("ordinary", "adverse")
        assert streams == w.cases(seed)
        assert streams["ordinary"] != streams["adverse"]
        for name, payload in streams.items():
            saved.append(checked(payload))
            if seed == 1:
                first[name] = payload
            else:
                assert first[name][1] != payload[1]
            answer = saved[-1][1]
            hits, distinct = fresh_hits(payload, answer)
            print(f"seed {seed} {name}   {sum(map(len, answer))} requests, "
                  f"{hits}/{distinct} first occurrences covered by positive intervals")
    assert first == w.cases(1) and w.label() == title
    assert all(actual == expected for actual, expected in saved)
    assert w.special(first["ordinary"]) == saved[0][1]
    print("All checks passed")


if __name__ == "__main__":
    main()
