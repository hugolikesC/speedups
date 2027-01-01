"""Four packets covering length probing, bit splits and exact equality."""


def cases():
    # Every edit leaves all previous decision bytes unchanged. The final
    # copy reaches the original through 126 successive splits.
    report = (b"order 64 | bay 12 | cut list | " * 20)[:511]
    edits = [report]
    for pos in range(192, 318):
        edits.append(report[:pos] + b"!" + report[pos + 1:])
    edits.append(bytes(bytearray(report)))

    # Lengths ending in slot 127 spill into slot zero. The last length
    # must pass all 127 occupied slots before reaching the only empty one.
    lengths = [127 + 128 * i for i in range(31)]
    lengths.extend(range(96))
    lengths.append(4095)
    distinct = tuple(b"R" * n for n in lengths)

    # Probe both sides of the final 16 bytes and the boundary at length 32.
    # The high bit alone can distinguish the close variants.
    endings = []
    for n in (17, 31, 32, 33, 34, 47, 48, 49, 65, 97):
        base = b"0" * n
        variants = [base]
        for at in (n - 17, n - 16, n - 1):
            variants.append(base[:at] + b"\xb0" + base[at + 1:])
        variants.append(base[:-1] + b"\xb1")
        endings.extend(variants)
        endings.extend(reversed(variants))

    # Occupied slots for empty requests and binary records interleave.
    flags = (0, 128, 1, 129, 255, 127, 2, 4, 8, 16, 32, 64)
    records = (None, bytes(range(256)), b"", bytes(range(128)))
    records += tuple(bytes([value]) for value in flags)
    copies = records + records[::-1] + records[1:] + (None,)

    return (
        ("A late repeat after independent middle edits", tuple(edits)),
        ("A full table with wraparound", distinct),
        ("Edits straddling the last sixteen bytes", tuple(endings)),
        ("Empty reports and repeated binary flags", copies),
    )
