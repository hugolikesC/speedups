"""Short repeating binary motifs, with sparse changes and clipped copies."""

from random import Random


def cases(seed):
    rng = Random(seed)
    a, b = rng.sample((b"\x00", b"\xff"), 2)
    c = bytes([rng.randrange(1, 255)])
    stripe = (a + b) * 4096
    block = a + a + b + b

    # Long overlapping prefixes occur in both phases of an alternating run.
    prefixes = tuple(stripe[j:j + k] for k in range(1, 236) for j in (0, 1))
    yield (stripe, stripe[1:], stripe[:-1], b""), prefixes + (a + a, b + b, a)

    # Every suffix ends at the same marker. Two markers touch across files.
    ends = tuple(a * k + b for k in range(1, 241))
    files = (a * 12000 + b, b + a * 12000, b"", (a * 240 + b) * 40)
    yield files, ends + tuple(w[::-1] for w in ends) + (b + b, b, ends[-1])

    # All four adjacent pairs recur, but very few nine-byte patterns do.
    binary = tuple(b"".join((a, b)[(n >> i) & 1] for i in range(9))
                   for n in range(512))
    files = tuple((block * 34)[i % 4:132] for i in range(190))
    yield (b"", a) + files, binary + binary[::4]

    # A single flipped byte distinguishes maximum-length candidates.
    core = block * 256
    flipped = core[::-1]
    changes = [0, 1, 511, 512, 1022, 1023]
    changes += rng.sample(range(2, 511), 27) + rng.sample(range(513, 1022), 27)
    variants = tuple(core[:i] + flipped[i:i + 1] + core[i + 1:] for i in changes)
    files = (core * 63 + variants[5], variants[0] + core, core * 8,
             variants[5], core[:511], core[511:])
    yield files, (core,) + variants + (c + c, core, variants[0])

    # Disjoint groups recur in reverse order after an empty file.
    codes = tuple(c + word + c for word in binary[::2])
    even = b"".join(codes[::2])
    odd = b"".join(codes[1::2])
    files = (even * 5, odd * 5, b"", odd * 4, even * 4)
    yield files, codes + (c, c + c, c * 3) + codes[::-1]

    # Long pieces on opposite sides of a marker belong to different files.
    bridges = tuple(stripe[-k:] + c + stripe[:k] for k in range(1, 181))
    yield (stripe + c, stripe, c + stripe, bridges[62]), bridges + (c, bridges[62])

    # A rare third byte suddenly becomes common in the later documents.
    pulse = a + c + b
    words = tuple(pulse * k + a + c for k in range(1, 150))
    files = (block * 4096, pulse * 4096, (pulse + c) * 2048, pulse * 33)
    yield files, (c, c * 2) + words + (words[31], words[0])

    # Cut a stream of short motifs into pages with uneven boundaries.
    motifs = (a + b, a + a + b, a + b + b, a + c + b)
    stream = b"".join(rng.choices(motifs, k=10000))
    cuts = [0] + sorted(rng.sample(range(1, len(stream)), 62)) + [len(stream)]
    files = tuple(stream[i:j] for i, j in zip(cuts, cuts[1:]))
    samples = tuple(stream[i - 8:i + 9] for i in cuts[1:-1] if i >= 8)
    yield files, binary[:64] + samples + (a + b, c + c, a, b, c)
