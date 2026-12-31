"""Fixed affine blocks that distinguish zero factors from omitted factors."""


def cases():
    return (
        (
            "rightwipe",
            "width = 4 * gap + 17\n"
            "width *= 0\n"
            "gap -= width - 3",
            ("width", "gap"),
            (
                (0, 0, 0),
                (0, 1, 3),
            ),
        ),
        (
            "leftzero",
            "tax = 0 * (cost - 3 * tax + 11) + fee\n"
            "cost += tax * (7 - 7) - 5",
            ("cost", "tax", "fee"),
            (
                (1, 0, 0, -5),
                (0, 0, 1, 0),
                (0, 0, 1, 0),
            ),
        ),
        (
            "parallelreset",
            "front, middle, back = front * 0, front + 9, 0 * back + middle\n"
            "back -= front\n"
            "front += middle - back",
            ("front", "middle", "back"),
            (
                (1, -1, 0, 9),
                (1, 0, 0, 9),
                (0, 1, 0, 0),
            ),
        ),
        (
            "wideproduct",
            "delta += (1000000 * 1000000 * 1000000 * 1000000) * (span + 5) * (3 * 7 - 21)\n"
            "span *= (12 - 4 * 3)\n"
            "span -= delta",
            ("span", "delta"),
            (
                (0, -1, 0),
                (0, 1, 0),
            ),
        ),
        (
            "signedzero",
            "offset, unit = 1000000 * count - 1000000, -1000000 * count + 1000000\n"
            "count += offset + unit\n"
            "carry = count\n"
            "count *= -0\n"
            "unit -= count",
            ("offset", "unit", "count", "carry"),
            (
                (0, 0, 1000000, 0, -1000000),
                (0, 0, -1000000, 0, 1000000),
                (0, 0, 0, 0, 0),
                (0, 0, 1, 0, 0),
            ),
        ),
        (
            "rebuild",
            "subtotal -= credit\n"
            "fee += 2 * subtotal\n"
            "shipping *= 0\n"
            "total = subtotal + fee + shipping\n"
            "credit = 0 * (fee + total)\n"
            "shipping += 7\n"
            "fee, subtotal = subtotal - fee, 0\n"
            "credit += 3 * fee\n"
            "total -= credit - shipping\n"
            "fee *= -2\n"
            "subtotal = total + 2 * fee\n"
            "shipping, credit = credit + 4, shipping - 1",
            ("subtotal", "credit", "fee", "shipping", "total"),
            (
                (10, -10, 8, 0, 0, 7),
                (0, 0, 0, 0, 0, 6),
                (2, -2, 2, 0, 0, 0),
                (-3, 3, -3, 0, 0, 4),
                (6, -6, 4, 0, 0, 7),
            ),
        ),
        (
            "widerotation",
            "a10, a9, a8, a7, a6, a5, a4, a3, a2, a1 = a1, a10, a9, a8, a7, a6, a5, a4, a3, 0 * a2\n"
            "a3, a1 = a1 + a3, a10 - a9\n"
            "a8 *= 0\n"
            "a2 += a8 - 5",
            ("a1", "a2", "a3", "a4", "a5", "a6", "a7", "a8", "a9", "a10"),
            (
                (1, 0, 0, 0, 0, 0, 0, 0, 0, -1, 0),
                (0, 0, 1, 0, 0, 0, 0, 0, 0, 0, -5),
                (0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0),
                (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            ),
        ),
        (
            "nestedconstant",
            "unit2 *= (8 - 2 * (3 + 1))\n"
            "span_2 -= -3 * (unit2 - base) - -4\n"
            "unit2 += (-2 - 3) * (span_2 - 2)\n"
            "base = 11 - (unit2 - span_2) * -1",
            ("span_2", "unit2", "base"),
            (
                (1, 0, -3, -4),
                (-5, 0, 15, 30),
                (-6, 0, 18, 45),
            ),
        ),
    )
