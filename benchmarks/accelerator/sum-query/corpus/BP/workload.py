"""Extra review seconds for candidate pages longer than their references."""

from bisect import bisect_left
from itertools import accumulate
from operator import itemgetter, mul, neg


SOURCE = "sum(3 * (candidate[3] - reference[3]) for candidate in pages for reference in pages2 if candidate[3] > reference[3])"


def direct(data):
    pages = data["pages"]
    pages2 = data["pages2"]
    return sum(3 * (candidate[3] - reference[3]) for candidate in pages for reference in pages2 if candidate[3] > reference[3])


def specialist(data):
    pages = data["pages"]
    pages2 = data["pages2"]
    if not pages or not pages2:
        return 0

    lines = itemgetter(3)
    if pages is pages2 or pages == pages2:
        # At sorted rank i, add a length i times and subtract it n-1-i
        # times. Pairs of equal lengths contribute zero in any tie order.
        n = len(pages)
        return 3 * sum(map(mul, range(1 - n, n, 2), sorted(map(lines, pages))))

    high = map(lines, pages)
    low = map(lines, pages2)
    if len(pages) < len(pages2):
        # Reversing both signs and roles preserves every positive difference.
        high, low = map(neg, low), map(neg, high)
    ordered = sorted(low)
    prefix = list(accumulate(ordered, initial=0))
    extra = 0
    for length in high:
        k = bisect_left(ordered, length)
        extra += k * length - prefix[k]
    return 3 * extra
