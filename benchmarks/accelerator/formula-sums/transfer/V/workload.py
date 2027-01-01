"""Monthly change in whole credits across a club's group memberships.

Tier x adds x seats to the smallest plan. The club sets a signup target
for that plan and raises the target by a fixed number of groups per tier.
A revised benefit cuts the original allowance by a fixed number of points
per seat, then restores some points for each extra seat on the plan.

The old allowance was a whole number of credits. Rounding the new award
down and subtracting the old award is therefore equivalent to rounding
the signed change down. A loss of one point costs a full credit. Apply
this rounding per seat before multiplying by the number of seats issued.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    percredit = 10*rng.randint(4, 20)
    params = {
        "n": n,
        "smallest": rng.randint(2, 6),
        "groups": rng.randint(8, 60),
        "growth": rng.randint(1, 6),
        "percredit": percredit,
        "cut": rng.randint(percredit, 4*percredit),
        "restore": rng.randint(percredit//6, 4*percredit//5),
    }
    source = (
        "sum(((groups + growth * x) * (smallest + x)) * "
        "((restore * x - cut) // percredit) for x in range(n))"
    )
    return source, params


def direct(params):
    n = params["n"]
    smallest = params["smallest"]
    groups = params["groups"]
    growth = params["growth"]
    percredit = params["percredit"]
    cut = params["cut"]
    restore = params["restore"]
    total = 0
    for x in range(n):
        seats = (groups + growth*x) * (smallest + x)
        change = (restore*x - cut)//percredit
        total += seats*change
    return total
