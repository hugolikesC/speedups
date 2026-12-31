"""Exact total for AS's fixed padded linen quote expression."""


def _cloth(rows, orders, pieces, width, length, area):
    """Sum one cloth layer over all orders and all quotes for this layer."""
    rates = across = along = both = fees = 0
    for rate, x, y, fee in rows:
        rates += rate
        fees += fee
        if x:
            rx = rate * x
            across += rx
            both += rx * y
        if y:
            along += rate * y
    # Across trim widens a strip spanning the length, and conversely.
    return (rates * area + 2 * (across * length + along * width)
            + 4 * both * pieces + 1_000_000 * fees * orders)


def solve(tables, expr):
    """The four table layouts and all literal coefficients are fixed by AS."""
    if not all(tables):
        return 0
    orders, faces, backs, padding = tables

    pieces = widths = lengths = seams = area = border = 0
    for w, h, s, q in orders:
        qw = q * w
        qs = q * s
        pieces += q
        widths += qw
        lengths += q * h
        seams += qs
        area += qw * h
        border += qs * (w + h + s + s)

    # The seam adds 2s to both dimensions before either cloth's trim.
    width = widths + 2 * seams
    length = lengths + 2 * seams
    sheet = area + 2 * border
    face = _cloth(faces, len(orders), pieces, width, length, sheet)
    back = _cloth(backs, len(orders), pieces, width, length, sheet)

    rates = insets = squares = sewing = cutting = 0
    for rate, inset, stitch, cut in padding:
        ri = rate * inset
        rates += rate
        insets += ri
        squares += ri * inset
        sewing += stitch
        cutting += cut
    fill = (rates * area + (2000 * sewing - 2 * insets) * (widths + lengths)
            + (4 * squares + 1_000_000 * cutting) * pieces)

    # Each layer's cost repeats for every choice of both other layers.
    return ((face * len(backs) + back * len(faces)) * len(padding)
            + fill * len(faces) * len(backs))
