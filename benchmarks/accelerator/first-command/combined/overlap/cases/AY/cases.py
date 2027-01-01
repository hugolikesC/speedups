"""Exact repeat checks for fixed-width dispatch tickets and their attachments."""


def cases():
    # Two late queries reach the oldest entries in the 255-byte chain.
    header = b"Park workshop / replacement benches / ticket ".ljust(126)
    footer = b" / load at the east gate before the lunch shift".ljust(126)
    tickets = tuple(header + b"%03d" % i + footer for i in range(126))
    short = tickets + (tickets[1], bytes(bytearray(tickets[0])))

    # A single long entry leaves the second pass idle.
    boundary = (None, b"", b"\x00", b"A"*255, b"A"*256, b"A"*255,
                b"\x00", b"\xff", b"", None)

    # First split on the final byte. Shorter attachments must avoid
    # reading that byte. Later edits bracket the first bisection at 255.
    base = (b"parts and labour by district / "*20)[:511] + b"\x00"
    edits = [b"id", b"", base, base[:511] + b"\xff", base[:256], base[:257]]
    for pos in (255, 254, 256, 0, 15, 16, 17, 127, 128, 382, 383, 384, 509, 510):
        edits.append(base[:pos] + b"\xfe" + base[pos+1:])
        edits.append(base[:pos] + b"\xff" + base[pos+1:])
    edits.extend((base[:256], edits[7], b"id", base, edits[3], None))

    # Consecutive lengths force a deep sequence of zero-cut forks.
    # A separate copy of the last line must resolve to index 126.
    attachments = tuple(b"R" * size for size in range(256, 383))
    growing = attachments + (bytes(bytearray(attachments[-1])),)
    return (
        ("Late repeats in a stack of fixed-width tickets", short),
        ("Blank lines and one full attachment", boundary),
        ("Edits around the midpoint of a long ticket", tuple(edits)),
        ("Successively longer attachments", growing),
    )
