"""Count billable page-number digits in a book with section headings.

Pages 1 through n each carry a decimal number with no leading zeros.
The printer also sets each section's opening page number beside its
heading in each language's table of contents. These lists are on
unnumbered sheets. The printer charges one unit per digit printed,
so a section opener in a bilingual book incurs three copies of its number.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    languages = rng.choice((1, 2, 3))
    section_starts = []
    page = 1
    while page <= n:
        section_starts.append(page)
        page += rng.randint(4, 24)
    return n, section_starts, languages


def total(n, section_starts, languages):
    page_digits = sum(len(str(page)) for page in range(1, n + 1))
    contents_digits = sum(len(str(page)) for page in section_starts)
    return page_digits + languages * contents_digits


def check(n, section_starts, languages):
    # Count all units digits, then all tens digits, and so on.
    digits = 0
    place = 1
    while place <= n:
        digits += n - place + 1
        digits += languages * sum(page >= place for page in section_starts)
        place *= 10
    return digits
