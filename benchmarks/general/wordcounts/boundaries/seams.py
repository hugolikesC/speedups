"""Adapter for the current word-counting code. The input module supplies token rules."""


def word_gaps(old, new, locate, words):
    """Use a supplied cut primitive while preserving all subsequent seam logic."""
    gaps = []
    _walk(old, memoryview(old), new, gaps, locate, words, 0, len(old), 0, len(new), 0)
    return gaps


def _walk(old, view, new, gaps, locate, words, a, b, p, q, depth):
    first, last = a, b
    a, b, p, q = locate(old, new, a, b, p, q)
    if a == b and p == q:
        return
    # Same seam and optional inner-anchor rules as speedups.words._visit.
    left = words._start(old, first, a)
    p -= a - left
    a = left
    if b < last:
        match = words._BREAK.search(old, b, last)
        right = match.end() if match else last
        q += right - b
        b = right

    if depth < 2 and min(b - a, q - p) >= 1536:
        for center in ((a + b) // 2, (3 * a + b) // 4):
            cut = words._BREAK.search(old, center - 48, center + 48)
            if cut:
                at = new.find(view[center-96:center+96], p, q)
                if at >= 0:
                    i = cut.end()
                    j = at + 96 + i - center
                    _walk(old, view, new, gaps, locate, words, a, i, p, j, depth + 1)
                    _walk(old, view, new, gaps, locate, words, i, b, j, q, depth + 1)
                    return
    gaps.append((a, b, p, q))
