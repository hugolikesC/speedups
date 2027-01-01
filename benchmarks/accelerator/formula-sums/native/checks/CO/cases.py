"""Arithmetic fragments that exercise token boundaries and complete consumption."""

from random import Random


def cases(seed):
    rng = Random(seed)
    digit = str(rng.randrange(2, 10))
    small = str(rng.randrange(11, 98))
    scale = rng.choice((-7, -3, 2, 5))
    offset = rng.randrange(-40, 41)
    divisor = rng.randrange(2, 17)

    def gap():
        return " " * rng.randrange(2, 8)

    # Removing spaces between separate signs is harmless. Splitting a
    # two-character operator below changes the token sequence.
    for grid in (False, True):
        v = "y" if grid else "x"
        for tokens in (
            ("x", "-", "-", v, "*", digit),
            ("+", "(", v, "+", small, ")", "**", "2"),
            ("-", "x", "**", "(", "3", ")", "+", v),
            ("(", "x", "-", v, ")", "*", "(", v, "+", "+", digit, ")"),
            ("x", "*", "-", "(", v, "-", small, ")", "**", "2"),
            ("(", "-", v, ")", "**", "3", "-", "-", "+", "x"),
        ):
            yield "".join(tokens), {}, grid
            yield " ".join(tokens), {}, grid
            uneven = "".join(t + (gap() if i % 2 else "") for i, t in enumerate(tokens))
            yield uneven, {}, grid

        # A numeric suffix can belong to a name, never to a separate operand.
        key = v + digit
        yield key + " * x", {key: scale}, grid
        yield v + gap() + digit + " * x", {key: scale}, grid
        yield "x + part_2", {"part_2": offset}, grid
        yield "x + part_" + gap() + "2", {"part_2": offset}, grid
        yield small + gap() + digit + " + x", {}, grid
        yield small + digit + " + x", {}, grid
        yield "0" + small + " + x", {}, grid
        yield "x *" + gap() + "* 2", {}, grid
        yield "x **" + gap() + "+2", {}, grid
        yield v + " ** ( 1 + 2 )", {}, grid
        yield v + " ** 2 ** 3", {}, grid
        yield "x * * * " + digit, {}, grid

    # Keep the numerator grouped. Test equivalent floors under different
    # spacing, a changed denominator, and a nested floor that cancels.
    line = "(A*x+b)"
    floor = "(" + line + "//d)"
    other = "( ( b + x * A ) // ( den_2 ) )"
    for fragment in (
        floor,
        " ( A * x + b )  //  d ",
        line + "//" + gap() + "( d )",
        line + "/" + gap() + "/d",
        line + "//d" + gap() + "2",
        line + "// (d + 0)",
        line + "// -d",
        floor + " ** 2 + x",
        "x * " + floor + " - " + floor,
        "(" + floor + "-" + floor + " + x) // d",
    ):
        yield fragment, {"A": scale, "b": offset, "d": divisor}, False
    for d2 in (divisor, divisor + 1):
        yield floor + gap() + "+" + other, {
            "A": scale, "b": offset, "d": divisor, "den_2": d2
        }, False
    yield "x // " + digit, {}, True
    yield "x // " + digit, {}, False
    yield "x // 0", {}, False
    yield "x // ( " + small + " )", {}, False

    # Each stem is valid by itself. A reader must check what remains,
    # including after a closing parenthesis and a long gap.
    for grid, stem in ((False, "(x ** 2 - " + small + ")"),
                       (True, "(x + y * " + digit + ")")):
        for tail in (
            "", "+ 0", "** 1", "x", small, ")", "+ -", "*", "**", "//",
            "+ ( )", "- (x + )", "== 0", "!= 1", "<= " + digit,
        ):
            yield stem + gap() + tail, {}, grid

    # Pad inside the expression to exercise the last allowable byte.
    for tail in ("x", "x )", "-x", "x +"):
        left, right = "(" * 159, ")" * 159
        padding = " " * (1024 - len(left) - len(right) - len(tail))
        yield left + padding + tail + right, {}, False
    for literal in ("1000000000000000", "1000000000000001", digit * 35):
        yield "x -" + gap() + literal, {}, False
