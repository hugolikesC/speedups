"""Two station boards cycle through timetable pages from page zero.

Matching seconds show duplicated information. In the other seconds riders
can see two different pages. Each board holds a page for a fixed number
of whole seconds before advancing.
"""


def matching(n, left, right, pages):
    return sum((i // left) % pages == (i // right) % pages for i in range(n))


def distinct(n, left, right, pages):
    return sum((i // left) % pages != (i // right) % pages for i in range(n))


def eight_pages(n, left=20, right=12):
    return sum((i // left) % 8 != (i // right) % 8 for i in range(n))


def early_start(n, left, right, pages):
    return sum(((i + 1) // left) % pages == (i // right) % pages for i in range(n))


def shorter_playlist(n, left, right, pages):
    return sum((i // left) % pages == (i // right) % (pages - 1) for i in range(n))


def one_based(n, left, right, pages):
    return sum((i // left) % pages == (i // right) % pages for i in range(1, n + 1))


def cases():
    # At 480 s the left board completes three cycles and the right completes two.
    before = (479, 16, 24, 10)
    full = (480, 16, 24, 10)
    after = (481, 16, 24, 10)
    shifted = (493, 12, 20, 8)
    return (
        (matching, before, {}),
        (distinct, before, {}),
        (matching, full, {}),
        (distinct, full, {}),
        (matching, after, {}),
        (distinct, after, {}),
        # Both reach page four at 720. They agree over [708, 732).
        (matching, (707, 12, 20), {"pages": 8}),
        (matching, (709, 12, 20), {"pages": 8}),
        (eight_pages, (731,), {}),
        (eight_pages, (733,), {}),
        (matching, (601, 200, 200, 48), {}),
        (distinct, (769, 1, 1, 2), {}),
        # The faster board can show the same page twice in one slow visit.
        (matching, (449, 1, 9, 8), {}),
        (distinct, (451, 9, 1, 8), {}),
        (matching, (387, 12, 20, 1), {}),
        # An empty range never evaluates the divisions.
        (distinct, (0, 0, 0, 0), {}),
        (matching, (397, 0, 0, 8), {}),
        (distinct, (397, 12, 20, 0), {}),
        (matching, (397.5, 12, 20, 8), {}),
        (early_start, shifted, {}),
        (shorter_playlist, shifted, {}),
        (one_based, shifted, {}),
    )
