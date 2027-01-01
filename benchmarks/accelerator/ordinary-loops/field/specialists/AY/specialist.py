"""Count page digits by decimal place, including every contents listing.

The place worth p appears on pages p through n. For a final page with
w digits, summing n + 1 - p over those places subtracts a geometric
series of w powers of ten. Each section entry contributes one digit
plus one more for every power of ten from 10 up to its page number.
Sorting a copy lets binary search count all such entries at once per
threshold, preserving repeated page numbers and the caller's order.
"""

from bisect import bisect_left


def total(n, section_starts, languages):
    count = len(section_starts)
    if n < 10:
        return n + languages * count

    width = len(str(n))
    pages = width * (n + 1) - (10**width - 1) // 9
    if not count or not languages:
        return pages
    if count == 1:
        return pages + languages * len(str(section_starts[0]))

    starts = sorted(section_starts)
    contents = count
    threshold = 10
    index = 0
    while threshold <= starts[-1]:
        index = bisect_left(starts, threshold, index)
        contents += count - index
        threshold *= 10
    return pages + languages * contents
