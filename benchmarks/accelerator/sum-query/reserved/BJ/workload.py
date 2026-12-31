"""Contiguous seating choices before a theatre confirms its ticket numbers."""

SOURCE = "sum(block[3] - order[1] + 1 for block in chart for order in tickets if order[1] <= block[3])"


def direct(data):
    chart = data["chart"]
    tickets = data["tickets"]
    return sum(
        block[3] - order[1] + 1
        for block in chart
        for order in tickets if order[1] <= block[3]
    )


def generate(seed, n):
    """Pool provisional seat blocks in a single price zone."""
    state = (seed + 3917) & 0xFFFFFFFF

    def draw(bound):
        nonlocal state
        state = (22695477 * state + 1) & 0xFFFFFFFF
        return (state * bound) >> 32

    # Singles and pairs are common. Larger parties sometimes include children.
    sizes = (1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 3, 3, 3, 4, 4, 5, 6)
    spare = (0, 0, 0, 0, 1, 1, 2)
    chart = []
    tickets = []
    section, row, seat = 1, 1, 1 + draw(4)
    for number in range(1, n + 1):
        party = sizes[draw(len(sizes))]
        children = draw(3) if party >= 3 else 0
        tickets.append((number, party, party - children, children))
        width = party + spare[draw(len(spare))]
        if seat + width - 1 > 28:
            row += 1
            if row > 24:
                section += 1
                row = 1
            seat = 1 + draw(4)
        chart.append((section, row, seat, width))
        # At least one fixed seat separates adjacent provisional blocks.
        seat += width + 1 + draw(3)

    # The ticket queue is independent of the physical seating order.
    for j in range(n - 1, 0, -1):
        k = draw(j + 1)
        tickets[j], tickets[k] = tickets[k], tickets[j]
    return {"chart": tuple(chart), "tickets": tuple(tickets)}
