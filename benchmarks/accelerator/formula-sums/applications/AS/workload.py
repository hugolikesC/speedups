"""Count page impressions for a series of printed fabric catalogues.

Each edition adds designs and reaches more shops. Every shop receives
one copy. Each copy has fixed introductory pages followed by template
pages with one design per slot. A partially filled page still prints.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    # A template has two to four columns and three to eight rows.
    slots = rng.randint(2, 4) * rng.randint(3, 8)
    params = {
        "n": n,
        "shops": rng.randint(40, 1500),
        "newshops": rng.randint(1, 12),
        "intro": rng.randint(1, 4),
        "designs": rng.randint(30, 240),
        "added": rng.randint(1, slots - 1),
        "slots": slots,
    }
    # Edition x starts at zero. Adding slots-1 before floor division
    # rounds up the template page count without charging for an empty page.
    source = (
        "sum((shops + newshops*x) * (intro + "
        "((designs + added*x + slots - 1)//slots)) for x in range(n))"
    )
    return source, params


def direct(params):
    n = params["n"]
    shops = params["shops"]
    newshops = params["newshops"]
    intro = params["intro"]
    slots = params["slots"]
    padded = params["designs"] + slots - 1
    added = params["added"]
    total = 0
    for x in range(n):
        copies = shops + newshops*x
        pages = intro + (padded + added*x)//slots
        total += copies * pages
    return total
