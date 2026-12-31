"""Alternating increasing and decreasing factors in bounded sums."""

from math import comb


def cases():
    n = 10**15
    triangular = n * (n + 1) // 2
    squares = n * (n + 1) * (2 * n + 1) // 6
    delay = 1000001 * squares - triangular * triangular

    # For s = i + 1 the inner sum including s is
    # s * (5*s - 1) * C(s + 2, 7) / 8. Sum via Pascal's identity.
    cuts = 45 * comb(n + 3, 10) + 54 * comb(n + 3, 9) + 15 * comb(n + 3, 8)

    shelves = 0
    for a in range(4):
        for b in range(a + 2):
            for c in range(2 * b + 1):
                for d in range(a + c):
                    for e in range(b + d):
                        up = (a + 1) * (c + 1) * (e + 1)
                        down = (a + 2 - b) * (a + c - d)
                        shelves += up * down

    channel = 65536 * 65537 // 2

    freight = 0
    for i in range(6):
        for j in range(2 * i + 1):
            slots = 8 * i + 3 * j + 2
            for k in range(slots):
                freight += (i + 1) * (slots - k) - (j + 1) * (k + 9)

    tile_loss = sum((width * height) ** 4
                    for width in range(1, 49) for height in range(1, width + 1))

    return (
        (
            "deadline-credit",
            "sum((i + 1) * (deadline - i) * (i + 1) for i in range(1000000000000000))",
            {"deadline": 1000000},
            delay,
        ),
        (
            "edit-cuts",
            "sum((i + 1) * (i - j) * (k + 1) * (k - l) * (m + 1) "
            "for i in range(1000000000000000) for j in range(i) for k in range(j) "
            "for l in range(k) for m in range(l))",
            {},
            cuts,
        ),
        (
            "shelf-layouts",
            "sum((a + 1) * (a + 2 - b) * (c + 1) * (a + c - d) * (e + 1) "
            "for a in range(4) for b in range(a + 2) for c in range(2 * b + 1) "
            "for d in range(a + c) for e in range(b + d))",
            {},
            shelves,
        ),
        (
            "shift-balance",
            "sum((i + 1) * (ceiling - j) * (2 * k - i - j) "
            "for i in range(17) for j in range(17) for k in range(i + j + 1))",
            {"ceiling": 17},
            0,  # Opposite slots k and i + j - k cancel.
        ),
        (
            "empty-packs",
            "sum((i + 1) * (last - j) * (k + 1) "
            "for i in range(1) for j in range(8 * i + 1) for k in range(i + j))",
            {"last": 7},
            0,  # The only prefix is i = j = 0.
        ),
        (
            "colour-mix",
            "sum((a + 1) * (peak - b) * (c + 1) * (peak - d) "
            "for a in range(65536) for b in range(65536) "
            "for c in range(65536) for d in range(65536))",
            {"peak": 65536},
            channel**4,
        ),
        (
            "freight-slots",
            "sum((i + 1) * (8 * i + 3 * j + 2 - k) + (j + 1) * (credit - k) "
            "for i in range(6) for j in range(2 * i + 1) for k in range(8 * i + 3 * j + 2))",
            {"credit": -9},
            freight,
        ),
        (
            "tile-loss",
            "sum((i + 1) * (i + 1 - j) * (i + 1) * (i + 1 - j) * "
            "(i + 1) * (i + 1 - j) * (i + 1) * (i + 1 - j) "
            "for i in range(48) for j in range(i + 1))",
            {},
            tile_loss,
        ),
    )
