"""Check which side of floor division receives a minus sign."""


def examples():
    bodies = (
        "-x // 3",
        "-(x // 3)",
        "-(-x // 3)",
        "-x // 3 * 2",
        "-x * 2 // 3",
        "-(x // 3) ** 2",
        "(-(x // 3)) ** 2",
        "(-x // 3) ** 2",
        "-x ** 2 // 3",  # The numerator must be affine.
        "-x // --3",
        "-(x // -3)",
        "-x // (1 - 1)",
        "-(-x // 3) // 2",
        # Line identity matters even when a power hides a rounded term.
        "(-x // 3) + (x // 3)",
        "(-x // 3) - ((-2 * x) // 6)",
        "-((x // 3) ** 0) + (-x // 3)",
        "(-x // 3) ** 0 - (-x // 3)",
    )
    pairs = [(f"sum({body} for x in range(n))", {"n": 8}) for body in bodies]

    bound = 10**15
    for a, b, d in ((-5, 2, 4), (bound, -bound, bound - 1)):
        for body in ("-(a*x + b) // d", "-((a*x + b) // d)"):
            pairs.append((f"sum({body} for x in range(n))",
                          {"n": 8, "a": a, "b": b, "d": d}))

    pairs.extend((
        ("sum(-(x + 1) // -d for x in range(n))", {"n": 5, "d": -3}),
        ("sum(-(x + b - 1) // 3 for x in range(n))", {"n": 5, "b": -bound}),
        # The extra parentheses around the generator are valid in the general reader.
        ("sum((-(x // 3) for x in range(n)))", {"n": 8}),
    ))
    return tuple(pairs)
