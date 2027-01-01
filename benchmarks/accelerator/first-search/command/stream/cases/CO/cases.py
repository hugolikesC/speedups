"""Reverse the order of first hits after a matcher retires successful terms.

The long pages reverse each selection, then drop candidates or bring others
back. Near matches in the middle have the shared zero replaced. An incorrectly
restored bucket can lose a later hit. The final two short pages also reverse
the outer hits but truncate a middle term to expose a stale result bit.
"""

from random import Random


def _batch(rng, pool, width, extra=(), copies=1):
    # Hold one literal out even when the two selections overlap.
    order = pool[:-1]
    rng.shuffle(order)
    front = order[:width]
    foil = b"|".join(order).replace(b"\x00", b"~") + b"|"
    foil *= 1 + 3202 // len(foil)
    files = []
    for group in (front, front[::2], front[1::2], order[-width:]):
        for route in (group, group[::-1]):
            # Keep the outer hits flush with the file ends. Vary the phase
            # of the second half relative to a two- or three-byte stride.
            mid = len(route) // 2
            size = sum(len(word) + 1 for word in route)
            pad = max(3200 - size, 300) + len(files) % 3
            files.append(b"|".join(route[:mid] + [foil[:pad]] + route[mid:]))
    files.insert(4, b"")
    # Where possible put the disappearing hit in the next bitmap word.
    pivot = front[64] if width > 65 else front[width // 2]
    files.append(b"|".join((front[0], pivot, front[-1])))
    files.append(b"|".join((front[-1], pivot[:-1], front[0])))
    queries = order + [pool[-1]] + list(extra)
    for _ in range(copies - 1):
        queries.extend(rng.sample(pool, len(pool)))
    return tuple(files), tuple(queries)


def cases(seed):
    rng = Random(seed)

    # Different ends surround a common, locally rare window.
    labels = [b"p%03xK==\x00==K%03xs" % (i, 96 - i) for i in range(97)]
    yield _batch(rng, labels, 74)

    # Simultaneous prefix and suffix hits. Two adjacent zeros occur only
    # if a matcher carries a partial match across page boundaries.
    tags = [b"\x00%03x\x00" % i for i in range(53)]
    edges = [part for tag in tags for part in (tag[:-1], tag[1:])]
    yield _batch(rng, tags, 40, edges + [b"\x00\x00"])

    # Long common prefixes with distinguishing bytes near the end.
    stem = b"r" * 509 + b"\x00" + b"z" * 508
    long_tags = [stem + b"%04x" % i + b"x" * (i % 3) for i in range(39)]
    yield _batch(rng, long_tags, 9)

    # Reverse both orientations of a binary pair, with singleton queries.
    alphabet = [bytes([i]) for i in range(256) if i not in (0, 10, 13, 124)]
    pairs = [pair for c in alphabet for pair in (c + b"\x00", b"\x00" + c)]
    yield _batch(rng, pairs, 384, [b"\x00", b"\xff", b"\x00", b"|"])

    # Case alone distinguishes neighbours. Vary lengths across all phases.
    names = [letter + b"v" * (i % 3) + b"xy\x00yx%03x" % i
             for i in range(256) for letter in (b"A", b"a")]
    yield _batch(rng, names, 336)

    # The same hit must also set scattered bits in three shuffled copies.
    codes = [b"%03xzz\x00zz%03x" % (i, 1023 - i) for i in range(1024)]
    yield _batch(rng, codes, 681, copies=4)
