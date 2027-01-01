"""Exact repeats in fixed-width shipment records."""


def cases():
    text = (b"Crates from east dock | bay assignments and transfer notes | " * 12)[:641]
    block = text[:512]

    # Five different lengths share short bucket zero. The oldest versions
    # must stay reachable after a long run of distinct 512-byte entries.
    heads = (None, b"", text[:128], text[:256], text[:384], block)
    tagged = tuple(block[:255] + bytes([i]) + block[256:] for i in range(119))
    short = heads + tagged + (b"", block, tagged[0])

    # The ascending middle byte makes each new value follow the high side.
    # Revisit the deepest and earliest leaves, then insert at index 127.
    tags = (*range(128, 253), 252, 128, 255)
    ordered = tuple(block[:256] + bytes([v]) + block[256:] for v in tags)

    # Lengths 513 through 639 occupy slots 1 through 127. Length 641
    # starts at slot 1 and must wrap around to the only free slot.
    lengths = tuple(text[:size] for size in (*range(513, 640), 641))

    # Interleave short and long requests. Force both endpoint shortcuts,
    # low-side insertion and changes around the odd-length split.
    base = text[:513]
    mixed = [block, text[:511], None, base, b""]
    for pos in (0, 512, 1, 511, 255, 256, 257, 128, 384):
        changed = base[:pos] + b"\x00" + base[pos + 1:]
        mixed.extend((changed, block, changed))
    both = base[:17] + b"\x80" + base[18:497] + b"\xfe" + base[498:]
    mixed.extend((both, base, None, both, text[:511]))

    return (
        ("Oldest short record in a crowded bucket", short),
        ("Increasing middle bytes on long records", ordered),
        ("Last length wraps to the free slot", lengths),
        ("Interleaved records at the size boundary", tuple(mixed)),
    )
