"""Sum print quotes in thousandths of a dollar over possible manuscript lengths.

A printer budgets for a fixed number of copies before the final word count
is known. Dividing the sum by the number of equally likely lengths gives
the mean quote. Each folded group of pages, called a signature, is billed
in full. Every extra signature raises the binding rate on all signatures.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    page_words = rng.randrange(200, 361, 10)
    signature_pages = rng.choice((8, 16, 32))
    capacity = signature_pages * page_words
    front_pages = rng.choice((2, 4, 6, 8))

    # The shortest draft is within 90 words of filling a signature.
    planned = rng.randint(6, 24)
    first = planned * capacity - front_pages * page_words - rng.randint(0, 90)
    copies = rng.randrange(250, 5001, 250)
    base = signature_pages * rng.randint(2, 4)
    rise = rng.randint(1, 3)
    return first, first + n, page_words, front_pages, capacity, copies, base, rise


def total(first, stop, page_words, front_pages, capacity, copies, base, rise):
    budget = 0
    for words in range(first, stop):
        signatures = (words + front_pages * page_words + capacity - 1) // capacity
        rate = base + (signatures - 1) * rise
        budget += copies * signatures * rate
    return budget


def check(first, stop, page_words, front_pages, capacity, copies, base, rise):
    # Lay out the text in pages, then group all lengths with the same quote.
    signature_pages = capacity // page_words
    per_copy = 0
    words = first
    while words < stop:
        pages, extra_words = divmod(words, page_words)
        pages += front_pages + (extra_words != 0)
        full, extra_pages = divmod(pages, signature_pages)
        count = full + (extra_pages != 0)
        last_fit = (count * signature_pages - front_pages) * page_words
        following = min(stop, last_fit + 1)
        per_copy += (following - words) * (base * count + rise * count * (count - 1))
        words = following
    return copies * per_copy
