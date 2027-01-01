"""Packets with exact byte differences at grouping and scan boundaries."""


def cases():
    text = (b"west depot loading schedule  " * 300)[:8209]

    def edit(line, at, value):
        return line[:at] + bytes((value,)) + line[at+1:]

    # Adjacent increasing bytes split the high child all the way to cut 255.
    rising = tuple(edit(text[:512], 256, value) for value in range(128, 256))

    # Fill every residue except 126, then probe from 127 around to 126.
    sizes = (*range(256, 382), 383, 511)
    crowded = tuple(text[:n] for n in sizes)

    # Two full 4096-byte blocks leave a 17-byte leading fragment.
    changed = tuple(edit(text, i, 0) for i in (17, 16, 4113, 4112, 0, 8208))
    blocks = (text, *changed, edit(text, 4112, 0), text)

    # Both size classes revisit their first entry after many insertions.
    mixed = [text[:255], None, text[:256], b"", b"\x00"]
    for code in range(128, 188):
        mixed.extend((edit(text[:255], 127, code), edit(text[:256], 127, code)))
    mixed.extend((text[:256], None, text[:255]))
    return (
        ("Ascending middle bytes", rising),
        ("Last free length bucket", crowded),
        ("Changes flanking reverse block boundaries", blocks),
        ("Distant repeats across the short line cutoff", tuple(mixed)),
    )
