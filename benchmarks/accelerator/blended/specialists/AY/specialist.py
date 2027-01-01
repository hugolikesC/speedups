"""Price the shop rails by the bay where each additional span first appears.

The first rail always needs two spans. For each later span, the bays
without it form a prefix. Summing the lengths and index totals of those
prefixes gives both the cable count and the extra cost for ceiling rise.
"""

from math import isqrt


def _prefixes(count, first, step):
    # Lengths L run from first to first + (count-1)*step. Their average
    # is ends/2 and their variance is step²*(count²-1)/12. The second
    # result sums L*(L-1)/2, the bay indices missing from each span.
    ends = 2*first + (count-1)*step
    lengths = count*ends // 2
    indices = count*(3*ends*(ends-2) + step*step*(count*count-1)) // 24
    return lengths, indices


def solve(n, a, b, d, expr, total):
    """Use the generated growth of one to three centimetres per bay."""
    if not n:
        return 0
    start = b - d + 1
    price = expr[1][1][1]
    cable = expr[1][2][2]
    fitting = cable[1]
    plain = fitting[7]
    if n == 1:
        return price*start + 3*plain

    tri = n*(n-1) // 2
    last = (a*(n-1) + b) // d
    spans = last*n
    weighted = last*tri
    extras = 0
    if last > 2:
        # Span j first appears when length strictly exceeds (j-1)*d.
        third = (2*d-start) // a + 1
        if last == 3:
            spans -= third
            weighted -= third*(third-1) // 2
        else:
            fourth = (3*d-start) // a + 1
            count = last - 2
            if d % a == 0 or count == 2:
                missing, indices = _prefixes(count, third, fourth-third)
                spans -= missing
                weighted -= indices
            else:
                # L(j+a) = L(j) + d splits the cuts into two or three
                # progressions. The first 'tail' have one extra cut.
                runs, tail = divmod(count, a)
                m1, i1 = _prefixes(runs + (tail > 0), third, d)
                m2, i2 = _prefixes(runs + (tail > 1), fourth, d)
                spans -= m1 + m2
                weighted -= i1 + i2
                if a == 3:
                    missing, indices = _prefixes(runs, (4*d-start)//a + 1, d)
                    spans -= missing
                    weighted -= indices

        joints = expr[2]
        if joints[0] == "+":
            helper = joints[2]
            joints = joints[1]
            solo = -helper[5]
            if last > solo:
                # Remove all spans in the initial bays needing no helper.
                # The solo limit is five or six spans.
                fifth = (4*d-start) // a + 1
                sixth = (5*d-start) // a + 1
                paid = spans + third + fourth + fifth - 5*sixth
                if solo == 6:
                    paid -= 6*((6*d-start) // a + 1 - sixth)
                extras = paid * helper[6][1]

        threshold = -joints[5]
        if last >= threshold:
            # Each two-span bay has one unbraced joint. Three-span
            # bays have two more to exclude when bracing begins at four.
            braces = spans - n - third
            if threshold == 4:
                braces -= 2*(fourth-third)
            extras += braces * joints[6][1]

    # The last possible window bay is 17+4. Even its longest rail
    # measures only 80+3*21 = 143 cm, so at most four spans are visible.
    if n > 2:  # The earliest possible window starts at bay index 2.
        centre = -fitting[4] // 2
        radius = isqrt(centre*centre - fitting[5])
        left = centre - radius
        if n > left:
            stop = centre + radius + 1
            if stop > n:
                stop = n
            visible = 3*(stop-left)
            if last >= 3 and third < stop:
                visible += stop - (third if third > left else left)
                if last >= 4 and fourth < stop:
                    visible += stop - (fourth if fourth > left else left)
            extras += (fitting[6]-plain)*visible

    return (price*(n*start + a*tri) + plain*(spans+n)
            + cable[2][1]*(weighted+tri) + extras)
