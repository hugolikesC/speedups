"""One nearly complete document followed by changing subsets of the terms."""

from random import Random


def _pages(rng, terms, missing, slot, decoy, parts):
    # No term contains this separator. Reserve the last hit for the dense
    # page and redistribute the others so later pages need restored terms.
    sep = b"\xfe"
    dense = sep.join(terms)
    subset = terms[:-1]
    rng.shuffle(subset)
    pages = [sep.join(subset[i::parts]) for i in range(parts)]

    # A long run of partial matches starts after some hits. Split the one
    # absent word across the boundary between two consecutive documents.
    cut = len(missing) // 2
    noise = (decoy * (22000 // len(decoy) + 1))[:22000]
    pages[0] += sep + noise + sep + missing[:cut]
    pages[1] = missing[cut:] + sep + pages[1]
    pages.extend((b"", sep.join(subset[::-3])))
    rng.shuffle(terms)
    terms.insert(slot, missing)
    return (dense, *pages), tuple(terms)


def cases(seed):
    rng = Random(seed)

    # Every shorter run is also a suffix. Near misses keep the longer
    # lengths live, including a single byte and the last bit in a word.
    runs = [b"a" * n for n in range(1, 32)]
    yield _pages(rng, runs, b"a" * 32, 0, b"a" * 19 + b"!", 3)
    tails = [b"\x00" * n + b"\xff" for n in range(1, 63)]
    yield _pages(rng, tails, b"\x00" * 63 + b"\xff", 62, b"\x00", 7)

    # Embedded line breaks, then a separate set with single-byte queries.
    records = [bytes((240, i, 0, 13, 10)) for i in range(63)]
    yield _pages(rng, records, b"\xf0?\0\r\n", 63, b"\xf0?\0\r!\0\r\n", 4)
    codes = [bytes([i]) for i in range(1, 33)]
    labels = codes + [b"#" + code + b"#" for code in codes]
    yield _pages(rng, labels, b"#\0#", 64, b"#\0\0#", 8)

    # Each individual pair of bytes in the absent word occurs frequently.
    band = b"A" * 48
    panels = [band + bytes([i]) + band for i in range(1, 127)]
    near = band[1:] + b"\x7f" + band[1:] + b"."
    yield _pages(rng, panels, band + b"\x7f" + band, 64, near, 11)

    # Duplicate queries land at different bit positions in each run.
    bins = [f"bin-{i}:".encode("ascii") for i in range(84)]
    repeats = bins * 3 + [b"bin-90:", b"bin-91:", b"bin-92:"]
    yield _pages(rng, repeats, b"bin-123:", 127, b"bin-12: bin-23: bin-3:\n", 19)

    # Maximum-length words differing at a single interior byte.
    zeros = b"\0" * 511
    long_words = [zeros + bytes([i]) + zeros + b"\0" for i in range(1, 29)]
    mixed = [b"x" * i for i in range(1, 36)] + long_words
    missing = zeros + b"\xff" + zeros + b"\0"
    yield _pages(rng, mixed, missing, 63, missing[1:] + b"!", 5)

    # Exhaust the term and document counts with a dense two-byte alphabet.
    pairs = [bytes(divmod(i, 32)) for i in range(639)]
    yield _pages(rng, pairs, b"\x13\x1f", 511, b"\x13\x13\0\x1f", 189)
