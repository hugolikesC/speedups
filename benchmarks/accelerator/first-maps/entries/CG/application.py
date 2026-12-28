"""Descending sort keys for a shootout league qualification board."""


def label():
    return "Shootout league qualification standings"


def unique(seed, n):
    """Play complete groups of sixteen, returning the requested club records."""
    records = []
    for base in range(0, n, 16):
        rows = [[0, 0, 0, 0] for _ in range(16)]
        for home in range(15):
            for away in range(home + 1, 16):
                # Each fixture has fourteen attempts, seven per side.
                fixture = (base + home) * 16 + away
                bits = (seed * 101 + fixture * 7919) ** 2 % 2147483647
                a = (bits & 127).bit_count()
                b = ((bits >> 7) & 127).bit_count()
                for club, made, allowed in ((home, a, b), (away, b, a)):
                    row = rows[club]
                    row[0] += made > allowed
                    row[1] += made
                    row[2] += made < allowed
                    row[3] += allowed
        for club, (wins, made, losses, allowed) in enumerate(rows, base):
            attack = (wins << 8) | made
            defence = (losses << 8) | allowed
            records.append((attack << 25) | (defence << 13) | club)
    return tuple(records[:n])


def convert(item):
    """Order by more league points, better goal difference, then lower club ID."""
    club = item & 8191
    allowed = (item >> 13) & 255
    losses = (item >> 21) & 15
    made = (item >> 25) & 255
    wins = item >> 33
    draws = 15 - wins - losses
    points = 2 * wins + draws
    difference = made - allowed
    return (points << 21) + ((difference + 128) << 13) + (8191 - club)


def fast(items):
    # Subtract losses, goals allowed and ID together. The bias keeps
    # the goal difference and ID within their own fields.
    bias = (15 << 21) + (128 << 13) + 8191
    low = (1 << 25) - 1
    n = len(items)
    if n >= 128:
        if items[0] == items[-1] and items.count(items[0]) == n:
            return (convert(items[0]),) * n
        sample = items[:512]
        if len(set(sample)) * 4 <= len(sample) * 3:
            table = dict.fromkeys(items)
            for x in table:
                table[x] = bias + ((x >> 25) << 13) - (x & low)
            return tuple(map(table.__getitem__, items))
    return tuple([bias + ((x >> 25) << 13) - (x & low) for x in items])
