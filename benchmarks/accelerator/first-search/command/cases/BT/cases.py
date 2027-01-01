"""Short overlapping byte patterns with duplicate queries across documents."""

from random import Random


def cases(seed):
    rng = Random(seed)
    a, b, c, d = (bytes([x]) for x in rng.sample(range(1, 127), 4))
    ab, ba, cd = a + b, b + a, c + d

    def prefixes(pair):
        return tuple((pair * 9)[:n] for n in range(1, 19))

    def copies(terms, count=2):
        queries = list(terms) * count
        rng.shuffle(queries)
        return tuple(queries)

    # Both phases occur in a long run, but shorter runs separate them.
    waves = prefixes(ab) + prefixes(ba)
    files = (ab * 5000, b"", ba * 8, a, ab * 8, ba * 5000, b)
    yield files, copies(waves + (c, ab + c, ba + c))

    # A single mark at the beginning, middle or last byte of a zero run.
    z, mark = b"\x00", b"\xff"
    files = (z * 65536, z * 17 + mark, mark + z * 16, z * 4 + mark + z * 4, z)
    marked = tuple(z * i + mark + z * j for i in range(6) for j in range(6))
    yield files, copies(prefixes(z + z) + marked + (mark * 2,))

    # Each transition between documents would complete several false hits.
    files = tuple((cd if k % 2 else ab) * rng.randint(50, 90) for k in range(192))
    cross = tuple(ab * i + cd * j for i in range(1, 5) for j in range(1, 5))
    yield files, copies(prefixes(ab) + prefixes(cd) + cross + (d + a,))

    # Every binary pair is common. Many longer words occur only after the run.
    binary = (a, b)
    for _ in range(5):
        binary = (a, b) + tuple(w + tail for w in binary for tail in (a, b))
    run = (a + a + b + b) * 5500
    files = (run, run + ab * 3, b"", b * 6 + a * 6, ba * 4, run)
    yield files, copies(binary + (c, c + c))

    # Pairs sharing a zero byte in opposite positions, on either side of 128.
    values = (1, 2, 127, 128, 254, 255)
    files = tuple(bytes([x, 0]) * 2000 for x in values)
    terms = tuple(bytes([x, 0, y]) for x in values for y in values)
    yield files, copies(terms + tuple(bytes([0, x, 0]) for x in values) + (z,))

    # Place the only mark near a block boundary and vary the remaining suffix.
    edges = (32, 64, 256, 4096, 8192)
    files = tuple(d * (edge + shift - 8) + ab * 4 + c + ab * ((edge + shift) % 5)
                  for edge in edges for shift in (-1, 0, 1))
    terms = tuple(ab * i + c + ab * j for i in range(5) for j in range(6))
    yield files, copies(terms + (d + ab, ab * 2)) + (c + c,)

    # Suffixes and prefixes of different lengths qualify at each separator.
    files = tuple((ab * k + c) * (1500 // (2 * k + 1)) for k in range(1, 15))
    terms = tuple(word for k in range(1, 16) for word in (ab * k + c, c + ab * k))
    yield files, copies(terms + (ab + a, ba + b))

    # Reuse the same vocabulary after files with disjoint or partial matches.
    files = (ab * 6000, c * 3000, ba * 5 + c, b * 3000, b"", ab * 6000)
    yield files, copies(waves + (c, d, ab + d, ab + c), 16)
