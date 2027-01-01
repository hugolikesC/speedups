"""Exercise both ways of finding the first equal request in a packet."""


def cases():
    text = b"Parcel transfer ledger for the morning round. " * 28

    def mark(size, at, value):
        return text[:at] + bytes((value,)) + text[at+1:size]

    # Each fresh tag follows the other branch at the same middle byte.
    # Revisit both ends of the chain before inserting the last possible leaf.
    ledger = tuple(mark(512, 256, 255-i) for i in range(125))
    ledger += (ledger[0], ledger[-1], mark(512, 256, 0))

    # Different lengths collide. Introduce longer and shorter prefixes,
    # then vary exactly the byte where the shorter record ran out.
    prefixes = (text[:640], text[:768], text[:512], text[:896],
                mark(768, 640, 0), mark(640, 512, 0), text[:1024],
                mark(1024, 768, 255), mark(896, 512, 0), text[:1152])
    prefixes += prefixes[::-1]

    # These short requests all have length 127 modulo 128.
    short = tuple(mark(127 + 128*(i % 4), 90, i) for i in range(124))
    short += (short[3], short[0], short[3], short[123])

    # Empty and 512-byte records share the low length bits. Probe both
    # endpoint shortcuts and the first and last interior positions.
    boundary = (None, text[:511], text[:512], b"", text[:128],
                mark(512, 511, 0), mark(512, 0, 255), text[:513],
                mark(512, 1, 0), mark(512, 510, 255), text[:384],
                text[:256], b"", mark(511, 510, 0), text[:512], None)
    boundary += boundary[::-1]

    return (
        ("One changing byte in a long ledger", ledger),
        ("Nested prefixes and changed extension bytes", prefixes),
        ("Four short lengths in one bucket", short),
        ("Empty reports and the 512-byte boundary", boundary),
    )
