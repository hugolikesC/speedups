"""Estimate yarn for a tapered hanging with rows of folded tassels.

Number the rows from the top. The bottom row has tip tassels. Counting
up from there, each complete group of spacing rows adds one tassel on
each side. Thus row x has two extra tassels for every whole group below it.

The narrower rows carry fuller, longer tassels. Each row down adds one
strand per tassel and increases the free drop by step millimeters. A
strand folds over a support, so its cut length includes two drops and
one allowance for the wrap. The result is the total yarn in millimeters.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    params = {"n": n,
              "tip": rng.randint(2, 7),
              "spacing": rng.randint(2, 8),
              "bundle": rng.randint(3, 10),
              "drop": rng.randint(35, 120),
              "step": rng.randint(2, 6),
              "wrap": rng.randint(8, 24)}
    source = (
        "sum((tip + 2 * ((n - 1 - x)//spacing)) * (bundle + x) * "
        "(wrap + 2 * (drop + step*x)) for x in range(n))"
    )
    return source, params


def direct(params):
    n, tip, spacing = params["n"], params["tip"], params["spacing"]
    bundle, drop = params["bundle"], params["drop"]
    step, wrap = params["step"], params["wrap"]
    last = n-1
    yarn = 0
    for x in range(n):
        tassels = tip + 2*((last-x)//spacing)
        strands = bundle+x
        cut = wrap + 2*(drop + step*x)
        yarn += tassels*strands*cut
    return yarn
