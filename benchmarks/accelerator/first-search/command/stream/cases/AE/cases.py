"""Large files alternate with tiny fragments and end in empty rows.

A matcher that carries state or stale result bits forward can invent hits
in short files. These batches also test final windows, restoration after
dense matches, joins across file boundaries and duplicate result positions.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    pool = bytes(i for i in range(1, 254) if i not in (10, 13))
    noise = bytes(rng.choices(pool, k=65536))

    # A single busy first row followed by the maximum possible empty tail.
    tags = tuple(b"\xff" + f"{i:02x}".encode() + noise[8*i:8*i+8]
                 for i in range(67))
    missing = rng.randrange(1, 64)
    first = noise[:65000] + b"".join(tags[:missing] + tags[missing+1:])
    yield (first,) + (b"",) * 63, tags + (tags[0], tags[64])

    # End every file with as much of a 1024-byte marker as will fit.
    # The longer files shift its start through all three alignments.
    marker = noise[450:1473] + b"\xff"
    sizes = (1, 2, 4, 5, 8, 63, 64, 127, 255, 511, 1023, 1024, 1025,
             4095, 4096, 4097, 32768)
    files = tuple(noise[:max(0, n-1024)] + marker[-n:] for n in sizes)
    suffixes = tuple(marker[-n:] for n in range(5, 1024, 9))
    yield files + (b"", b""), suffixes + (marker, b"\xfe" * 5)

    # Every pair from a 64-byte alphabet. The final bit is set at EOF.
    alphabet = b"\x00" + bytes(rng.sample(pool, 62)) + b"\xff"
    pairs = tuple(bytes((a, b)) for a in alphabet for b in alphabet)
    body = bytes(rng.choices(alphabet[1:], k=24577)) + b"\xff\xff"
    small = tuple(body[i:i+1+i%3] for i in range(59))
    yield (body,) + small + (body[::-1], b"", b"", b""), pairs

    # Repeated bytes give long chains of overlapping prefixes and suffixes.
    unit = noise[:1]
    runs = tuple(unit * n for n in range(1, 289))
    files = (unit * 30000, unit * rng.randint(2, 287), b"", unit, unit * 1023,
             unit * 1024, unit * 32770, b"", b"")
    yield files, runs + (unit * 1024, b"\xfe", unit, runs[63], runs[-1])

    # Split one token at every interior position between two large files.
    tokens = tuple(b"\x00" + f"{i:02x}".encode() + noise[i:i+20] + b"\xff"
                   for i in range(130))
    token = tokens[0]
    order = rng.sample(tokens[1:], len(tokens) - 1)
    left = noise[:28000] + b"".join(order[::2])
    right = b"".join(order[1::2]) + noise[:28000]
    parts = []
    for cut in range(1, len(token)):
        parts.extend((token[:cut], token[cut:]))
    files = (left,) + tuple(parts) + (right, b"", b"", b"")
    yield files, tokens + (token, tokens[-1])

    # Repeat each single-byte query in reverse order across bitmap words.
    singles = tuple(bytes((c,)) for c in pool + b"\x00\xfe\xff")
    tiny = tuple(rng.sample(singles, 24))
    large = b"\xff" + noise + b"\x00"
    files = tiny + (large,) + tiny[::-1] + (b"",) * 15
    extra = (b"\xff", b"\x00", b"\xfe\xfe", b"\x00\xff", b"\xff")
    yield files, singles + singles[::-1] + extra
