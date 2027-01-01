"""Search long runs separated by one or two bytes from a tiny alphabet.

Many terms share the same three-byte windows but require different gap lengths
or interruption orders. Dense runs followed by small documents test whether
a change of matcher preserves the current row and starts the next one clean.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    a, b, c = (bytes([v]) for v in rng.sample((0, 255, 65, 97, 128, 124), 3))

    # Distinguish an exact gap from every shorter prefix of the same run.
    gaps = rng.sample(range(15, 132), 32)
    files = tuple(b + (a * k + b) * (1 + 900 // (k + 1)) for k in gaps)
    yield files, tuple(b + a * k + b for k in range(10, 147))

    # Move a two-byte interruption through fixed-width queries. The suffix
    # needed after the interruption sometimes extends beyond the file.
    pairs = (b + c, c + b)
    files = tuple(a * 960 + pairs[i % 2] + a * rng.randrange(60) for i in range(32))
    yield files, tuple(a * k + pair + a * (60 - k)
                       for pair in pairs for k in range(61))

    # Nine consecutive gaps of five or six copies encode 512 distinct terms.
    # The initial file repeats just one gap. Later files change its spacing.
    runs = (a * 5 + b, a * 6 + b)
    terms = tuple(b + b"".join(runs[(code >> bit) & 1] for bit in range(9))
                  for code in range(512))
    selected = tuple(rng.sample(terms, 24))
    yield (b + runs[0] * 5000, b"", *selected, b + runs[1] * 800), terms

    # One interrupting byte completes many nested suffixes simultaneously.
    sizes = (1, 2, 299, 300, 301, 511, 512, 513, 1022, 1023, 1024)
    sizes += tuple(rng.randrange(480, 1001) for _ in range(44))
    files = tuple(a * n + b for n in sizes)
    terms = tuple(a * n + b for n in (*range(1, 301), 510, 511, 512, 1022, 1023))
    yield files, terms + (a, b, b + b, terms[0], terms[-1])

    # Even gaps would match if adjacent files were concatenated. Odd gaps
    # occur inside one file, with the same two bounding bytes.
    files = []
    for n in rng.sample(range(8, 120, 2), 16):
        split = rng.randrange(1, n)
        files.extend((a * 900 + b + a * split, a * (n - split) + c + a * 900,
                      a * 900 + b + a * (n + 1) + c, b""))
    yield tuple(files), tuple(b + a * k + c for k in range(8, 121))

    # Cover all six-byte strings over three symbols, including impossible
    # long interruptions. Duplicate terms occupy separate output positions.
    symbols = (a, b, c)
    terms = tuple(b"".join(symbols[(code // 3**i) % 3] for i in range(6))
                  for code in range(3**6))
    bursts = (b, c, b + b, c + c, *pairs)
    files = tuple(b"".join(a * rng.randint(12, 30) + rng.choice(bursts)
                           for _ in range(80)) for _ in range(24))
    yield files, (a, b, c, *terms, *terms[::17], a, b)
