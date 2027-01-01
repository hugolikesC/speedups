"""Invalid integer division of an already rounded or nonlinear quantity."""

from random import Random


def cases(seed):
    rng = Random(seed)
    params = dict(n=rng.randint(30, 80), a=rng.randint(2, 5),
                  b=rng.randint(1, 6), d=rng.choice((11, 13, 17)))
    linear = "((2*x + 1)//5)"
    for numerator in (
        "(a*x + b)//7",
        "x - ((b - a*x)//7)",
        "a*((x + b)//3) + x",
        "b + ((a - x)//4)",
        "a*x*x + b",
        "(x + a)*(x - b)",
        "a*(x - b)**2",
        "x**3 - a*x + b",
    ):
        # Put the same invalid floor in each position that accepts a linear one.
        bad = f"(({numerator})//d)"
        yield f"sum({bad} for x in range(n))", params.copy()
        yield f"sum(x if {bad} < {linear} else 1 for x in range(n))", params.copy()
        yield f"sum(x for x in range(n) if {linear} >= {bad})", params.copy()
