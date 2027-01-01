"""Deep arithmetic groups, misplaced delimiters and nearby valid expressions."""

from random import Random


def _wrap(body, depth):
    return "(" * depth + body + ")" * depth


def cases(seed):
    """Yield arithmetic fragments without evaluating the generated text."""
    rng = Random(seed)

    # A single signed variable can fill all 320 tokens. Also exhaust the
    # input while many groups are still open, or close too many at the end.
    yield _wrap("x", 159), {}, False
    yield "-" + _wrap("y", 159), {}, True
    edge = _wrap("x+1", 158)
    yield "(" + edge, {}, False
    yield edge + ")", {}, False
    yield "(" * 180 + "x" + ")" * 139, {}, False
    yield "(" * 139 + "y" + ")" * 180, {}, True
    yield _wrap("x", 157) + " + (1)", {}, True
    yield _wrap("x", 158) + " 1", {}, True

    # The outer subtraction occurs late in a left tree and early in a right one.
    # Equal delimiter counts can hide an early or a late stray close.
    for i, depth in enumerate((7, 15, 16, 31, 32, 47, 63, 79)):
        grid = i % 2 == 1
        var = "y" if grid else "x"
        digit = str(rng.randrange(1, 10))
        left = "(" * depth + digit + ("-" + var + ")") * depth
        inner = (var + "-(") * (depth - 1) + digit + ")" * (depth - 1)
        right = var + "-(" + inner + ")"
        yield left, {}, grid
        yield right, {}, grid
        yield left.replace(")", "", 1), {}, grid
        before, after = (var, inner) if i % 4 < 2 else (inner, var)
        yield before + ")-(" + after, {}, grid

    # Move the deep nesting across each operator, then drop one delimiter
    # next to that operator. Use fresh dictionaries for independent cases.
    a = -rng.randint(1, 13)
    b = rng.randint(-19, 19)
    d = rng.randint(2, 17)
    line = {"a": a, "b": b, "step_2": d}
    pairs = (
        ("x+1", "**", "3", {}, False),
        ("-x", "**", "2", {}, False),
        ("x-y", "**", "3", {}, True),
        ("a*x+b", "//", "step_2", line, False),
        ("b+x*a", "//", "7", {"a": a, "b": b}, False),
        ("x*y", "*", "x-y", {}, True),
        ("1-x", "-", "y-2", {}, True),
        ("x**2", "*", "x+b", {"b": b}, False),
        ("a*x+b", "*", "x**2-y", {"a": a, "b": b}, True),
        ("(a*x+b)//step_2", "+", "(b+x*a)//step_2", line, False),
        ("(x-1)//3", "**", "2", {}, False),
        ("((x-1)//3)-x", "*", "(x-1)//3", {}, False),
    )
    for i, (lhs, op, rhs, params, grid) in enumerate(pairs):
        deep = rng.randint(65, 110)
        short = rng.randint(1, 14)
        gap = " " if i % 2 else ""
        middle = gap + op + gap
        left = _wrap(lhs, deep)
        right = _wrap(rhs, short)
        yield left + middle + right, params.copy(), grid
        yield _wrap(lhs, short) + middle + _wrap(rhs, deep), params.copy(), grid
        if i % 2:
            yield left[:-1] + middle + right, params.copy(), grid
        else:
            yield left + middle + right[1:], params.copy(), grid

    # Matching delimiters alone do not settle precedence, admissible
    # degree, floor identity, coefficient limits or full consumption.
    for first, second, grid in (
        ("-x**2", "(-x)**2", False),
        ("y**(2)", "y**(02)", True),
        ("x**3", "(x**2)**2", False),
        ("(x+y)**2", "(x+y)**2*(x-y)**2", True),
        ("(100000*x)**3", "(100001*x)**3", False),
        ("x-(y-y)", "x-()", True),
        ("(x+1)//(3)", "(x+1)//(3+0)", False),
        ("(x//3)+((x+0)//3)", "(x//3)+((x+1)//3)", False),
        ("(x-x+y)**3", "(x-x+y)**3 1", True),
        ("(x//3)-(x//3)+x", "((x//3)-(x//3)+x)//2", False),
    ):
        depth = rng.randint(49, 139)
        yield _wrap(first, depth), {}, grid
        yield _wrap(second, depth), {}, grid
