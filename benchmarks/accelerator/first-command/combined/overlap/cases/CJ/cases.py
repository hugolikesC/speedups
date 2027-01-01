"""Exact repeats and changes on both sides of the directory cutoff."""


def cases():
    # At 255 bytes, the final lookup must pass every newer entry.
    prefix = (b"crate allocation per destination " * 9)[:253]
    short = tuple(prefix + bytes((i, 255 - i)) for i in range(127))
    short += (short[0],)

    # At 256 bytes the last block starts at 224. Its first byte orders
    # every new row before all others, despite the preceding byte.
    base = (b"scheduled collection per loading bay " * 64)[:2053]
    newest = tuple(base[:223] + bytes((i, 255 - i)) + base[225:256]
                   for i in range(128))

    # Bracket every block boundary, including the short block next to the header.
    positions = (0, 15, 16, 36, 37, 1026, 1060, 1061, 1572, 1573,
                 1828, 1829, 1956, 1957, 2020, 2021, 2052)
    edits = tuple(base[:i] + b"\x00" + base[i+1:] for i in positions)
    reports = (base,) + edits + edits[::-1] + (base, edits[5])

    # Some requests have blank bodies. Others differ in length alone.
    payload = bytes(range(256)) * 4
    batches = tuple(payload[:i] for i in (256, 1, 768, 255, 16, 512, 257, 254, 511))
    mixed = (None, b"") + batches + (None,) + batches[::-1] + (b"", batches[0])

    return (
        ("Oldest short report repeated last", short),
        ("Reverse order at the directory cutoff", newest),
        ("One changed byte around each block boundary", reports),
        ("Blank reports and shared binary prefixes", mixed),
    )
