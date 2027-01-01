"""Promotion expense for a catalogue of modular storage cubes.

A cube of side s has s trays with s by s compartments on each tray.
The shop models one order of each size from 1 to n. Customers can take
free assembly at the list price or pay assembly per tray and get a
whole-cent discount per compartment. They take the lower tray quote,
preferring the compartment deal in a tie.

The shop budgets the concessions in cents. Waiving assembly costs the
tray fee for every tray. The alternative costs the full discount plus
one claim handling fee per order. That fee is internal, so it does not
appear in the quotes. Even a tie affects the budget.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    price = rng.randint(1200, 4800)
    cut = rng.randint(1, 4)
    claim = rng.randint(25, 125)

    # Set the tray fee at or a cent below the rebate on a target size.
    # Cap that size so the tariff stays bounded on very long catalogues.
    # The two quadratic quote coefficients differ by just one to four cents.
    # Even the lowest target share reaches 450 by 900 sizes, so clip
    # before multiplying by the percentage.
    target = 1 + rng.randint(62, 78)*min(n, 900)//100
    side = min(450, max(2, target))
    assembly = cut*side*side - rng.choice((0, 0, 1))
    params = dict(n=n, price=price, cut=cut, claim=claim, assembly=assembly)
    source = (
        "sum((((x+1)*(cut*(x+1)**2))+claim) "
        "if (assembly+((price-cut)*(x+1)**2)) <= (price*(x+1)**2) "
        "else ((x+1)*assembly) for x in range(n))"
    )
    return source, params


def direct(params):
    n = params["n"]
    price = params["price"]
    cut = params["cut"]
    assembly = params["assembly"]
    claim = params["claim"]
    discounted = price - cut
    total = 0
    for x in range(n):
        side = x + 1
        cells = side * side
        if assembly + discounted * cells <= price * cells:
            total += side * (cut * cells) + claim
        else:
            total += side * assembly
    return total
