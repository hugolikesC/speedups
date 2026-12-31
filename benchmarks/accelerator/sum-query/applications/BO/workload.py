"""Compare drawer hardware and fitting quotes for kitchen cabinet orders."""

from random import Random


SOURCE = "sum(job[0] * (job[3] - job[2] * (rail[2] + box[1]) - (job[2] * (rail[3] + box[2]) + team[2]) * team[1]) - team[3] for job in orders for rail in slides if rail[0] < job[1] for box in drawers if box[0] == rail[1] for team in fitters if team[0] >= box[3])"


def direct(data):
    orders = data["orders"]
    slides = data["slides"]
    drawers = data["drawers"]
    fitters = data["fitters"]
    return sum(
        job[0] * (job[3] - job[2] * (rail[2] + box[1])
                  - (job[2] * (rail[3] + box[2]) + team[2]) * team[1]) - team[3]
        for job in orders
        for rail in slides if rail[0] < job[1]
        for box in drawers if box[0] == rail[1]
        for team in fitters if team[0] >= box[3]
    )


_DEPTHS = (560, 350, 500, 450, 400, 515, 540, 550)
# Each fitting system combines a slide length and a mounting pattern.
_SYSTEMS = ((350, 0), (400, 1), (450, 0), (500, 1), (550, 0),
            (350, 1), (400, 0), (450, 1), (500, 0), (550, 1))


def generate(seed, n):
    """Produce a batch of orders with supplier and contractor quotes."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected between 1 and 8192 orders")
    bits = Random(seed).getrandbits
    offset = bits(3)
    orders = []
    for i in range(n):
        # Cabinet count, clear depth, drawers per unit, allowance per unit.
        depth = _DEPTHS[(i + offset) % len(_DEPTHS)]
        quantity = 1 + bits(2)
        levels = (2, 3, 3, 4)[bits(2)]
        allowance = 500 + levels * (4100 + 4 * (depth - 350) + 100 * bits(4))
        orders.append((quantity, depth, levels, allowance))

    # Two competing offers per system in each pass through the catalogue.
    slides = []
    for i in range((n + 1) // 2):
        length, pattern = _SYSTEMS[(i // 2) % len(_SYSTEMS)]
        system = 2 * length + pattern
        pair_price = 900 + 3 * (length - 350) + 500 * pattern + bits(9)
        slide_minutes = 4 + 2 * pattern + bits(2)
        slides.append((length, system, pair_price, slide_minutes))

    drawers = []
    for i in range((n + 2) // 3):
        length, pattern = _SYSTEMS[(i // 2) % len(_SYSTEMS)]
        system = 2 * length + pattern
        grade = 1 + pattern + i % 2
        box_price = 1650 + 4 * (length - 350) + 425 * (grade - 1) + bits(9)
        box_minutes = 6 + 2 * grade + bits(2)
        drawers.append((system, box_price, box_minutes, grade))

    fitters = []
    for i in range((n + 3) // 4):
        # Qualification, cents per minute, alignment minutes per unit, trip fee.
        grade = 3 - i % 3
        rate = 42 + 16 * grade + bits(4)
        alignment = 5 - grade + bits(2)
        trip = 1500 + 50 * bits(6)
        fitters.append((grade, rate, alignment, trip))

    return {"orders": tuple(orders), "slides": tuple(slides),
            "drawers": tuple(drawers), "fitters": tuple(fitters)}
