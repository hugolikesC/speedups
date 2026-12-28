"""Independent field, order and whole-batch checks."""

import application


def unpack(word):
    stats, club = divmod(word, 8192)
    attack, defence = divmod(stats, 4096)
    wins, made = divmod(attack, 256)
    losses, allowed = divmod(defence, 256)
    return club, wins, losses, made, allowed


def order(word):
    club, wins, losses, made, allowed = unpack(word)
    return (15 + wins - losses, made - allowed, -club)


def batch(items):
    expected = tuple(map(application.convert, items))
    actual = application.fast(items)
    for values in (actual, expected):
        assert type(values) is tuple and len(values) == len(items)
        assert all(type(x) is int and abs(x) < 2**62 for x in values)
    assert actual == expected
    for word, result in zip(items, actual):
        upper, low = divmod(result, 8192)
        points, difference = divmod(upper, 256)
        assert (points, difference - 128, low - 8191) == order(word)


def hand():
    # In order, fifteen draws, all losses, all wins and a 6-5-4 record.
    cases = (
        ((0, 0, 0, 45, 45), 32514047),
        ((8191, 0, 15, 0, 105), 188416),
        ((8191, 15, 0, 105, 0), 64823296),
        ((9, 6, 4, 42, 30), 36806646),
    )
    items = []
    for (club, won, lost, made, allowed), expected in cases:
        word = (((won * 256 + made) * 16 + lost) * 256 + allowed) * 8192 + club
        assert application.convert(word) == expected
        assert application.fast((word,)) == (expected,)
        items.append(word)
    batch(tuple(items) * 100)


def generate(seed):
    full = application.unique(seed, 8192)
    for n in (0, 1, 15, 16, 17, 127, 128, 513, 8192):
        items = application.unique(seed, n)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert items == full[:n]
        assert all(type(x) is int and 0 <= x <= 10**12 for x in items)
        batch(items)
    for base in range(0, 8192, 16):
        group = tuple(map(unpack, full[base:base + 16]))
        assert all(club == base + i and won + lost <= 15 and max(a, b) <= 105
                   for i, (club, won, lost, a, b) in enumerate(group))
        assert sum(won - lost for _, won, lost, _, _ in group) == 0
        assert sum(a - b for _, _, _, a, b in group) == 0
    assert sorted(full, key=application.convert) == sorted(full, key=order)
    return full


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    hand()
    a, b = generate(1), generate(2)
    assert a != b
    mixed = a[::2] + b[1::2]
    batch(())
    batch(a[::-1])
    batch(mixed)
    batch(mixed[::2] + mixed[1::2])
    batch(mixed[:37] * 40)
    batch((b[17],) * 512)
    batch(mixed[:32] * 16 + a[512:])
    batch(a[:512] + (a[0],) * 2000)
    print("PASS hand results, both complete leagues, ordering and mixed batches")


if __name__ == "__main__":
    main()
