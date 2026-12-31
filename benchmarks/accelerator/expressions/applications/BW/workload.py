"""Compare solar installation options by workweek and contribution margin."""

from random import Random


def _job(draw, days):
    # Earliest working day, panels, contract cents and delay credit per day.
    ready = draw(-4, days)
    panels = 2 * draw(4, 13)
    price = 100 * (draw(350, 651) + panels * draw(213, 270))
    credit = 500 * draw(0, 9)
    return ready, panels, price, credit


def _crew(draw, number):
    # Faster teams tend to charge more per minute.
    experience = draw(5)
    rate = 180 + 22 * experience + draw(21)
    setup = 75 - 5 * experience + draw(16)
    per_panel = 15 - experience - draw(2)
    return number, rate, setup, per_panel


def _lot(draw):
    # Available panels, list price, per-panel credit and flat dispatch fee.
    available = 2 * draw(3, 19)
    price = 100 * draw(150, 216)
    rebate = 100 * (available // 8 + draw(4))
    dispatch = 100 * (draw(40, 101) + available // 2)
    return available, price, rebate, dispatch


def _margin():
    day, rental = ("col", 0, 0), ("col", 0, 3)
    ready, panels, price, credit = (("col", 1, k) for k in range(4))
    rate, setup, per_panel = (("col", 2, k) for k in (1, 2, 3))
    listed, rebate, dispatch = (("col", 3, k) for k in (1, 2, 3))

    receipts = ("-", price, ("*", credit, ("-", day, ready)))
    labour = ("*", rate, ("+", setup, ("*", panels, per_panel)))
    materials = ("+", dispatch, ("*", panels, ("-", listed, rebate)))
    return ("-", receipts, ("+", rental, ("+", labour, materials)))


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 through 8192 crew slots")
    draw = Random(seed).randrange
    team_count = (n + 19) // 20
    days = (n + team_count - 1) // team_count

    # One slot per available crew and working day, at most four workweeks.
    slots = []
    for i in range(n):
        day, crew = divmod(i, team_count)
        rental = 100 * draw(75, 181)
        slots.append((day, day // 5, crew, rental))
    jobs = tuple(_job(draw, days) for _ in range((3 * n + 3) // 4))
    crews = tuple(_crew(draw, i) for i in range(team_count))
    lots = tuple(_lot(draw) for _ in range((n + 7) // 8))

    edges = ((0, 0, ">=", 0), (0, 2, "==", 0), (1, 1, "<=", 0))
    return (tuple(slots), jobs, crews, lots), edges, 1, _margin()
