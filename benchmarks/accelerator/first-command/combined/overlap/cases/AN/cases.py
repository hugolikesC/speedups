"""Packets exercising length collisions and byte decisions in a request tree."""


def cases():
    # Increasing last bytes force a new rightmost split on every arrival.
    ascending = tuple(b"run " + bytes([i]) for i in range(128, 256))

    # Only a central dimension changes. The first plan returns at index 127.
    head = b"cut lengths " + b"120,150,180," * 20
    tail = b",190,210,230" * 20 + b" mm"
    plans = tuple(head + b"%04d" % (1000 + 37*i % 85) + tail for i in range(85))
    delayed = plans + tuple(plans[1 + 17*i % 84] for i in range(42)) + plans[:1]

    # At an absent position a present zero must still go to the other child.
    page = bytes(256)
    sizes = (page*2, page, None, b"", page*4, page*3, page, page*2,
             page*3, b"", bytes(1024), None, page + bytes(255) + b"\xff")

    # Probe the cutoff for a backwards scan and both sides of each midpoint.
    edges = []
    for n in (31, 32, 33, 34, 64, 65, 66):
        base = b"\xff" * n
        edges.append(base)
        for i in (1, n//2, n//2 - 1, n//2 + 1, n - 2, 0):
            edges.append(base[:i] + b"\xfe" + base[i+1:])
        edges.extend((bytes(n), base, edges[-2]))

    return (
        ("Increasing final bytes through the last fork", ascending),
        ("Cut plans with a distant repeat", delayed),
        ("Empty and zero filled pages in one bucket", sizes),
        ("Single byte changes near the search cutoff", tuple(edges)),
    )
