"""Estimate total shipping mass across compatible bookshop gift baskets."""

SOURCE = "sum(book[1] * book[2] + 1000 * (book[3] + basket[2] + pack[1] * pack[2] + pack[3]) + (basket[0] - book[0]) * basket[3] for book in books for basket in baskets if basket[0] > book[0] for pack in packs if pack[0] <= basket[1])"


def direct(data):
    books = data["books"]
    baskets = data["baskets"]
    packs = data["packs"]
    return sum(
        book[1] * book[2]
        + 1000 * (book[3] + basket[2] + pack[1] * pack[2] + pack[3])
        + (basket[0] - book[0]) * basket[3]
        for book in books
        for basket in baskets if basket[0] > book[0]
        for pack in packs if pack[0] <= basket[1]
    )


def generate(seed, n):
    """Return three catalogues, with one row per physical choice."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    state = 1 + seed % 2147483646

    def draw(bound):
        # Integer-only Park-Miller sequence, local to this catalogue.
        nonlocal state
        state = (48271 * state) % 2147483647
        return state % bound

    books = []
    for _ in range(n):
        leaves = 48 + 8 * draw(31)
        grade = draw(4)
        hardback = draw(2)
        paper_mm = (leaves * (80 + 10 * grade) + 999) // 1000
        thickness = paper_mm + 2 + 4 * hardback
        binding = 30 + 65 * hardback + draw(20)
        books.append((thickness, leaves, 1550 + 200 * grade, binding))

    # The deep, wide style fits even the largest book and stationery pack.
    styles = ((40, 110), (20, 85), (28, 95), (34, 75))
    baskets = []
    for position in range((n + 2) // 3):
        depth, width = styles[position % len(styles)]
        empty = 100 + depth + width + draw(80)
        baskets.append((depth, width, empty, 500 + 125 * draw(7)))

    widths = (65, 75, 85, 95, 100, 110)
    packs = []
    for _ in range((n + 1) // 2):
        width = widths[draw(len(widths))]
        packs.append((width, 1 + draw(3), width // 3 + draw(16), 3 + draw(6)))

    return {"books": tuple(books), "baskets": tuple(baskets), "packs": tuple(packs)}
