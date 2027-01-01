def cases():
    # Adjacent high bytes force successive splits on the high branch.
    # Both extremes recur before index 127 creates one last branch.
    start = b"Exhibit plan | ".ljust(294, b".")
    end = b" | Level two".ljust(306, b" ")
    chain = tuple(start + bytes([i]) + end for i in range(128, 253))
    chain += (chain[0], chain[-1], start + b"\xff" + end)

    # One length bucket must serve several separate trees and short rows.
    panel = b"panel   " * 32
    block = panel * 2
    other = block[:-1] + b"!"
    mixed = (None, panel, block, panel * 3, b"", other, panel * 4,
             panel[:-1] + b"!", panel, panel * 3, other + panel,
             other, panel * 4, other * 2, None, block, other + panel)

    # Distinguish the last prefix byte from the first and last tail bytes.
    cuts = []
    for size in (511, 512, 513):
        row = b"M" * size
        cuts.append(row)
        for index in (0, size - 17, size - 16, size - 1):
            cuts.append(row[:index] + b"\x00" + row[index+1:])
        cuts.append(b"N" + row[1:-1] + b"L")
    cuts = tuple(cuts + cuts[::-1])

    # All 8128 short comparisons must distinguish a different last byte.
    short = tuple(b"R" * 510 + bytes([i]) for i in range(128))
    return (
        ("Successive middle splits with delayed copies", chain),
        ("Empty rows and lengths separated by 256", mixed),
        ("Changes across the final sixteen bytes", cuts),
        ("Distinct reports just below the tree cutoff", short),
    )
