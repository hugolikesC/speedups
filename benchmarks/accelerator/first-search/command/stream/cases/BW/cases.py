"""Challenge a matcher that changes algorithms in the middle of a batch.

The central burst contains all eight triples on a two-symbol alphabet.
Every long query includes four consecutive copies of the second symbol.
That run never occurs in the burst, so pair and triple filters face many
false candidates. A fallback might forget earlier hits, skip later hits,
or carry state into the next file. Duplicate queries and a query split
across files test bitmap updates and scan resets. Whether a switch occurs
depends on the matcher.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    # Number of distinct long queries, their width, and number of duplicates.
    shapes = (
        (96, 19, 32),
        (173, 89, 20),
        (133, 22, 0),
        (319, 53, 62),
        (2048, 15, 2048),
        (49, 1024, 12),
    )
    pool = bytes(i for i in range(1, 255) if i not in (10, 13))
    for mode, (count, width, repeats) in enumerate(shapes):
        symbols = bytes(rng.sample(pool, 2)) if mode != 5 else b"\x00\xff"
        a, b = symbols[:1], symbols[1:]
        # A period of 17 visits every phase at strides of two and three.
        cycle = (a * 3 + b + a + b * 3) * 2 + a
        phase = rng.randrange(len(cycle))
        burst = (cycle * 1800)[phase:phase + rng.randrange(24000, 30000)]
        bits = (count - 1).bit_length()
        prefix = width - bits - 4
        core = []
        for i in range(count):
            offset = i % len(cycle)
            tag = bytes(symbols[(i >> k) & 1] for k in range(bits))
            core.append(burst[offset:offset + prefix] + b * 4 + tag)

        terms = core + core[:repeats]
        if mode == 2:
            terms.extend((a + b, a + a + b, b + b"\xff"))
        if mode == 3:
            terms.extend((a, b, b"\x00", a, b"\xff"))
        rng.shuffle(terms)

        quiet = bytes(c for c in pool if c not in symbols)
        noise = bytes(rng.choices(quiet, k=3072))
        join = b"\n".join
        first = join((noise, core[0]))
        before = join((core[1], noise[::-1], core[2]))
        split = width - 1 - mode % 3
        middle = join((core[3], noise[:rng.randrange(len(noise))], core[4],
                       burst, core[5], b + b"\xff", core[6], core[7][:split]))
        later = join((core[7][split:], core[8], b"\x00", noise, core[5]))
        final = join((burst[:8000], core[9])) if mode % 2 else first
        files = (first, noise, b"", before, middle, later, b"", noise, final)
        yield files, tuple(terms)
