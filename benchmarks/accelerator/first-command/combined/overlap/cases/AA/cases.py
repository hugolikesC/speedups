def cases():
    # Each distinct request extends the previous route through the forks.
    base = (b"studio run 24 / confirmed / " * 20)[:513]
    changed = bytearray(base)
    deep = [base]
    for i in range(125):
        changed[192 + i] ^= 1 << (i % 8)
        deep.append(bytes(changed))
    # Repeat a deep leaf and the root's original value before splitting at 127.
    deep[124:124] = [bytes(bytearray(deep[123])), bytes(bytearray(base))]

    lengths = tuple(b"L" * size for size in range(256, 384))

    # Distinct 255-byte reports crowd one short chain. The oldest match
    # comes after a separate long report, with one more short insertion.
    chain = [None, b"", b"b" * 256]
    chain.extend(b"b" * 254 + bytes([i]) for i in range(120))
    chain.extend([None, b"", b"b" * 256, b"b" * 254 + b"\x00", b"b" * 254 + b"\xff"])

    # Interleave length groups. The last-byte shortcut and both halves
    # of the unequal span see changes, including at the 16-byte cutoff.
    edges = []
    for at in (-1, 0, 15, 16, 127, 128, 254, -2):
        for size in (256, 257, 513):
            line = bytearray(b" " * size)
            line[at] ^= 128
            edges.append(bytes(line))
    edges.extend(bytes(bytearray(line)) for line in reversed(edges[:]))

    return (
        ("Successive changes in the middle", tuple(deep)),
        ("Every long request has a different length", lengths),
        ("Empty requests and crowded short reports", tuple(chain)),
        ("Copies around split boundaries", tuple(edges)),
    )
