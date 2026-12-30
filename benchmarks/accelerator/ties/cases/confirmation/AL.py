import random


TITLE = "Textbook chapter entries by code and print length"
DESCRIPTION = "A print catalog orders textbook chapters by book and chapter code, then by the inclusive page count of each available printing."


def make(n, seed):
    rng = random.Random(seed)
    book = rng.randrange(1000, 9000)
    rows = []
    for start in range(0, n, 16):
        # A complete textbook has fifteen chapters and one revised chapter.
        count = min(n - start, 16)
        revised = rng.randint(1, 15) if count == 16 else 0
        page = 1
        for chapter in range(1, min(count, 15) + 1):
            code = f"T{book:04d}-C{chapter:02d}"
            last = page + rng.randint(11, 31)
            rows.append((code, "original", f"{page}-{last}"))
            if chapter == revised:
                other = page + rng.randint(11, 31)
                rows.append((code, "revised", f"{page}-{other}"))
            page = last + 1
        book += 1

    # A few neighboring records arrived out of order.
    for start in range(0, n - 15, 64):
        j = rng.randrange(start + 1, min(start + 64, n))
        rows[j - 1], rows[j] = rows[j], rows[j - 1]
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    first, last = row[2].split("-")
    return int(last) - int(first) + 1


def limit(n):
    return None
