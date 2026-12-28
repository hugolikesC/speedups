"""Find the first active price row for a store's department-qualified item code."""

from random import Random


_RADIX = 10_000


def project(row):
    """Rows hold department, local item number, unit cents and price source."""
    return row[0] * _RADIX + row[1]


def special(rows, requests):
    """Build first-occurrence indexes for the departments in this batch."""
    if not requests:
        return ()
    parts = [divmod(code, _RADIX) for code in requests]
    books = {dept: {} for dept, _ in parts}
    previous = book = None
    for i, row in enumerate(rows):
        dept = row[0]
        if dept != previous:
            book = books.get(dept)
            previous = dept
        if book is not None:
            book.setdefault(row[1], i)
    return tuple(books[dept].get(item, -1) for dept, item in parts)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def take(pool):
        return pool.pop(pick(len(pool)))

    rows, sheets = [], []
    for dept in range(10, 58):
        # The same local numbers are available to every department.
        numbers = list(range(1000, 1048))
        regular = []
        for _ in range(14 + pick(9)):
            item = take(numbers)
            cents = 199 + 25 * pick(300)
            regular.append((dept, item, cents, 0))
        retired = take(numbers)
        offers = []
        eligible = regular.copy()
        for _ in range(2 + pick(4)):
            _, item, cents, _ = take(eligible)
            offers.append((dept, item, cents - cents // 10, 1))
        rows.extend(offers)
        rows.extend(regular)
        sheets.append((dept, regular, offers, retired))

    # Eight current department pages with rotating recommendations and two
    # stale product cards. Form site codes only for the requested items.
    available = sheets.copy()
    featured = []
    for _ in range(3):
        dept, _, offers, _ = take(available)
        featured.append((dept, offers[pick(len(offers))][1]))
    current = []
    for page in range(8):
        dept, regular, _, retired = take(available)
        cards = regular.copy()
        for slot in range(5):
            item = retired if page in (2, 6) and slot == 4 else take(cards)[1]
            current.append(dept * _RADIX + item)
        dept, item = featured[page % len(featured)]
        current.append(dept * _RADIX + item)

    # An older gift guide carried a single product from every department.
    guide = []
    status = ["retired"] * 24 + ["regular"] * 18 + ["offer"] * 6
    while sheets:
        dept, regular, offers, retired = take(sheets)
        state = take(status)
        if state == "retired":
            item = retired
        else:
            choices = offers if state == "offer" else regular
            item = choices[pick(len(choices))][1]
        guide.append(dept * _RADIX + item)

    snapshot = tuple(rows)
    return {"ordinary": (snapshot, tuple(current)), "adverse": (snapshot, tuple(guide))}
