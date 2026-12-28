"""Live pack-price previews for a print shop's flyer configurator."""

from random import Random


_RUNS = (25, 50, 100, 250, 500, 1000)
_MENU_SIZE = 5 * 4 * 3 * 2 * 6


def project(row):
    """Menu position of one offer, independent of its price and lead time."""
    size, paper, finish, back, run, _, _ = row
    return 144 * size + 36 * paper + 12 * finish + 6 * back + run


def special(rows, requests):
    """Index the current price book, giving earlier offers precedence."""
    first = [-1] * _MENU_SIZE
    for i in range(len(rows) - 1, -1, -1):
        size, paper, finish, back, run, _, _ = rows[i]
        first[144 * size + 36 * paper + 12 * finish + 6 * back + run] = i
    return tuple(first[k] if 0 <= k < _MENU_SIZE else -1 for k in requests)


def _offers(featured_size, featured_paper, setup):
    promo, regular = [], []
    for size, base in enumerate((3, 4, 6, 9, 13)):
        for paper, extra in enumerate((0, 2, 4, 6)):
            for finish, coating in enumerate((0, 3, 7)):
                for back in (0, 1):
                    unit = base + extra + coating + 2 * back
                    fixed = setup + (0, 350, 2000)[finish] + 250 * back
                    for run, copies in enumerate(_RUNS):
                        if finish == 2 and copies < 250:
                            continue
                        cents = fixed + copies * unit
                        days = 2 + finish + (copies >= 500)
                        options = (size, paper, finish, back, run)
                        regular.append(options + (cents, days))
                        if size == featured_size and paper == featured_paper:
                            promo.append(options + (9 * cents // 10, days))
    return tuple(promo + regular)


def _previews(edits):
    # The UI requests a full strip of six quantity cards on every revision.
    result = []
    for size, paper, finish, back in edits:
        panel = ((size * 4 + paper) * 3 + finish) * 2 + back
        result.extend(range(6 * panel, 6 * panel + 6))
    return tuple(result)


def cases(seed):
    draw = Random(seed).random

    def pick(choices):
        return choices.pop(int(draw() * len(choices)))

    sizes, papers = list(range(5)), list(range(4))
    a, b, c = pick(sizes), pick(sizes), pick(sizes)
    p, q = pick(papers), pick(papers)
    rows = _offers(a, p, 600 + int(401 * draw()))

    # Start from a featured offer, compare upgrades, then undo the last finish.
    ordinary = (
        (a, p, 0, 0), (a, p, 0, 1), (b, p, 0, 1), (b, q, 0, 1),
        (b, q, 1, 1), (b, q, 2, 1), (b, q, 1, 1), (b, q, 1, 0),
    )

    # Keep raised gloss selected while comparing formats and paper stocks.
    adverse = []
    for size in (a, b, c):
        adverse.extend(((size, p, 2, 0), (size, p, 2, 1),
                        (size, q, 2, 1), (size, q, 2, 0)))
        p, q = q, p
    return {"ordinary": (rows, _previews(ordinary)),
            "adverse": (rows, _previews(adverse))}
