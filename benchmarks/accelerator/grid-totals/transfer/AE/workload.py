"""Top and outer margins for a book cover with a solid corner accent.

The outer margin spans x+1 cells and the top margin y+1 cells, each cell
0.1 mm square. Their overlap is printed in a contrasting colour. Six
pairs of diagonal guides bound how far its inner corner may stray from a
designer's target. The guides form a polygon around a circular tolerance.

For each proof, measure the first moment of the accent about both trim
edges. In 0.05 mm units the centre of cell (i,j) is 2i+1 from one edge
and 2j+1 from the other. Summing both distances over the coloured cells
gives (x+1)*(y+1)*(x+y+2). Total this over all acceptable proofs.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    dx = max(0, width - 1)
    dy = max(0, height - 1)
    cx = dx * rng.randint(44, 56) // 100
    cy = dy * rng.randint(44, 56) // 100
    # A square of side 128 or more retains the entire disc. The steepest guides
    # restrict both coordinate offsets to at most 37/35 of its radius.
    radius = max(1, min(dx, dy) * rng.randint(33, 40) // 100)

    # Pythagorean triples give integer guide normals and exact lengths.
    # The near-diagonal pair uses coprime parameters of opposite parity,
    # so the denominator 2000*k survives reduction.
    m = rng.randint(6, 8)
    a, b, length = m*m - 1, 2*m, m*m + 1
    k = rng.choice((2371, 2413, 2459, 2477))
    p, q, diagonal = k*k - 1000**2, 2000*k, k*k + 1000**2

    rules = []
    for u, v, norm in ((a, b, length), (b, a, length), (p, q, diagonal)):
        reach = radius * norm
        for signed in (u, -u):
            centre = signed*cx + v*cy
            rules.append((signed, v, reach + centre))
            rules.append((-signed, -v, reach - centre))
    return width, height, tuple(rules), (2, 3, 3, 1, 4, 1, 0, 1, 1, 0)


def direct(width, height, rules, c):
    """Intersect the six guide bands at each margin, then price each proof."""
    if not width or not height:
        return 0
    ((a, b, h1), (_, _, l1), (_, _, h2), (_, _, l2),
     (_, _, h3), (_, _, l3), (_, _, h4), (_, _, l4),
     (p, q, h5), (_, _, l5), (_, _, h6), (_, _, l6)) = rules
    # Add opposite inclinations to cancel y. Range slices also clip to
    # the maximum margin, even on a very narrow or very tall cover.
    first = max(0, -((l1 + h2) // (2*a)))
    last = (h1 + l2) // (2*a)
    rows = range(height)
    base = c[0]  # Both unit pitches are fixed by the square cells.
    total = 0
    for x in range(width)[first:last + 1]:
        ax, bx, px = a*x, b*x, p*x
        high = min(min(h1-ax, h2+ax) // b, min(h3-bx, h4+bx) // a,
                   min(h5-px, h6+px) // q)
        low = -min(0, min(l1+ax, l2-ax) // b, min(l3+bx, l4-bx) // a,
                   min(l5+px, l6-px) // q)
        if high < low:
            continue
        offset = base + x
        subtotal = 0
        for y in rows[low:high + 1]:
            subtotal += (y+1) * (offset+y)
        total += (x+1) * subtotal
    return total
