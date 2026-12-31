"""Estimate cumulative formatted text width in an order-book preview."""

from itertools import cycle


def generate(seed, ticks):
    """Choose a fixed-width template and three recurring order feeds."""
    ticket = 2 * abs(seed) + int(seed < 0)

    def pick(size):
        nonlocal ticket
        ticket, value = divmod(1009 * ticket + 61, size)
        return value

    heading = 28 + pick(13)
    detail = 52 + pick(17)
    orders = 1 + pick(12)
    items = orders + pick(3 * orders + 1)
    state = (orders, items, orders * heading + items * detail)

    # Counter, online and wholesale orders have different basket sizes.
    feeds = (
        (5 + pick(6), 1 + pick(2)),
        (3 + pick(4), 3 + pick(3)),
        (1 + pick(2), 8 + pick(8)),
    )
    schedule = tuple(
        (
            (1, 0, 0, count),
            (0, 1, 0, count * basket),
            (heading, detail, 1, count * (heading + basket * detail)),
        )
        for count, basket in feeds
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Refresh the entire preview after appending each batch."""
    orders, items, cells = state
    heading, detail = schedule[0][2][:2]
    batches = cycle(schedule)
    for _ in range(ticks):
        batch = next(batches)
        orders += batch[0][3]
        items += batch[1][3]
        cells += orders * heading + items * detail
    return orders, items, cells
