"""Total cost in cents of washing recycling bins over n weeks.

In week x, starting at zero, the fleet has start + add*x bins. Rack size
is measured in bins. The washer charges by the bin and deducts a fixed
credit for each full rack. Leftovers cannot carry over to the next week.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    size = rng.choice((8, 10, 12, 16, 20))
    params = {
        "n": n,
        "start": rng.randint(5, 95),
        "add": rng.randint(1, 5),
        "size": size,
        "unit": rng.randint(250, 600),
        "credit": size * rng.randint(20, 60),
    }
    source = "sum(unit*(start+add*x) - credit*((add*x+start)//size) for x in range(n))"
    return source, params


def direct(params):
    bins = params["start"]
    size = params["size"]
    unit = params["unit"]
    full_price = size * unit - params["credit"]
    total = 0
    for _ in range(params["n"]):
        racks, spare = divmod(bins, size)
        total += racks * full_price + spare * unit
        bins += params["add"]
    return total
