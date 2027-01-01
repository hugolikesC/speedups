"""Probe signed coefficient limits at each addition and subtraction."""

from random import Random


def cases(seed):
    rng = Random(seed)
    limit = 10**15
    near = limit - 1
    outside = limit + 1

    # Distinguish oversized literals from oversized partial sums. Moving
    # parentheses can make the same mathematical result legal.
    for source in (
        f"{near}+1",
        f"-{near} - 1",
        f"0 - {limit}",
        f"1 - (1 - {limit})",
        f"{limit} - -1",
        f"-{limit} + -1",
        f"{outside} - 1",
        f"1 - {outside}",
        f"({limit} + 1) - 1",
        f"{limit} + (1 - 1)",
        f"(-{limit} - 1) + 1",
        f"-{limit} - (1 - 1)",
        f"1 - ({limit} + 1)",
        f"(1 - {limit}) - 1",
    ):
        yield source, {}, False

    # Split a boundary coefficient across two terms of the same degree.
    # Both pieces fit even after adding one to either piece in isolation.
    for term in ("x", "x**2", "x**3", "y", "y**2", "x*y",
                 "x**2*y", "x*y**2", "y**3"):
        grid = "y" in term
        a = rng.randrange(1, limit)
        b = limit - a
        for source in (
            f"part*{term} + rest*{term}",
            f"-part*{term} - rest*{term}",
            f"part*{term} - (-rest*{term} - {term})",
            f"-(part*{term}) - (rest*{term} + {term})",
            f"part*{term} + rest*{term} + {term} - {term}",
            f"part*{term} + (rest*{term} + {term} - {term})",
        ):
            yield source, {"part": a, "rest": b}, grid

    # Equal degrees need separate coefficient slots for distinct monomials.
    # A negative parameter can contribute positively after subtraction.
    for source in (
        "Hi*x + low*y",
        "Hi*(x+y) - low*x",
        "low*(x-y) - x",
        "Hi*x*y + low*y**2 + x**2",
        "Hi*x*y + low*y**2 + y*x",
        "low*x*y - (y*x - x*y)",
        "low*x*y - y*x + x*y",
        "Hi*x**2*y - low*x*y**2",
        "Hi*x**2*y - low*x*y**2 + y*x*x",
        "low*x*y**2 + Hi*y*y*x - x*y**2",
        "0 - (low*x**3 + y**3)",
        "0 - (low*x**3 + y**3) + x**3",
    ):
        params = {"low": -limit}
        if "Hi" in source:
            params["Hi"] = limit
        yield source, params, True

    # The floor's numerator and the coefficient on the rounded result
    # have separate limits. Identical triples can have different spellings.
    d = rng.randrange(2, limit + 1)
    first = "((cap*x - cap)//step)"
    same = f"((({near}*x + x) - cap)//{d})"
    for source in (
        "((cap*x+x)-x)//step",
        "(cap*x+(x-x))//step",
        "(-cap*x-x+x)//step",
        "(-cap*x-(x-x))//step",
        "(x-cap-1+1)//step",
        "(x-(cap-1)-1)//step",
        "(x+cap+1-1)//step",
        "(x+cap+(1-1))//step",
        f"cap*{first} - {same}",
        f"cap*{first} + {same}",
        f"-cap*{first} + {same}",
        f"-cap*{first} - {same}",
        f"cap*{first} + x - cap*x",
        f"cap*{first} + {same} - {first}",
        f"cap*{first} + ({same} - {first})",
        f"{first} - ((cap*x - cap + 1)//step)",
    ):
        yield source, {"cap": limit, "step": d}, False
