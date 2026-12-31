"""Total heading gaps across ordered pairs of document records."""

from collections import Counter
from operator import itemgetter


SOURCE = "sum(page[2] - peer[2] for page in sections for peer in sections2 if page[2] > peer[2])"


def direct(data):
    sections = data["sections"]
    sections2 = data["sections2"]
    return sum(page[2] - peer[2] for page in sections for peer in sections2 if page[2] > peer[2])


def specialist(data):
    pages = data["sections"]
    peers = data["sections2"]
    if not pages or not peers:
        return 0

    headings = itemgetter(2)
    upper = Counter(map(headings, pages))
    if pages is peers:
        lower = upper
        levels = sorted(upper)
    else:
        lower = Counter(map(headings, peers))
        levels = sorted(upper.keys() | lower.keys())

    remaining = len(pages)
    seen = previous = total = 0
    for level in levels:
        # Each pair spanning the gap from previous to level pays its width.
        total += (level - previous) * remaining * seen
        remaining -= upper.get(level, 0)
        if not remaining:
            break
        seen += lower.get(level, 0)
        previous = level
    return total
