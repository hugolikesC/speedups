"""Check which reading a loop uses on either side of a signed change."""


def opening_total(n, first, step):
    total = 0
    level = first
    for _ in range(n):
        total += level
        level += step
    return total


def lag_product(n, first, step):
    total = 0
    reading = first
    for _ in range(n):
        previous = reading
        reading += step
        total += previous * reading
    return total


def area_change(n, width, trim):
    total = 0
    side = width
    for _ in range(n):
        total -= side ** 2
        side -= trim
        total += side ** 2
    return total


def stock_fee(n, opening, change, minimum=10):
    # Charge opening stock at a rate set by closing stock.
    total = 0
    stock = opening
    for _ in range(n):
        before = stock
        stock += change
        if stock < minimum:
            total += 2 * before
        else:
            total += before
    return total


def squared_travel(n, start, speed, acceleration):
    # The amount added to position changes after each movement.
    total = 0
    position = start
    velocity = speed
    for _ in range(n):
        previous = position
        position += velocity
        velocity += acceleration
        total += (position - previous) ** 2
    return total


def ratio_log(n, first, step, history):
    # Preserve the pair even if the new denominator is zero.
    total = 0
    value = first
    for _ in range(n):
        previous = value
        value += step
        history.append((previous, value))
        total += (100 * previous) // value
    return total


def cases():
    for step in (3, -3):
        yield opening_total, (217, 8, step), {}
        yield lag_product, (1, 7, step), {}
        yield lag_product, (19, -8), {"step": step}
        yield area_change, (5, 20, step), {}
        yield stock_fee, (5, 10 - 2 * step, step), {}
        yield stock_fee, (1, 7 - step, step), {"minimum": 7}
        yield squared_travel, (8, 5, step, -step), {}
        yield ratio_log, (4, 0, step, []), {}
        yield ratio_log, (4, -2 * step, step), {"history": []}

    yield opening_total, (0, 7, -2), {}
    yield opening_total, (4, 5, -0.5), {}
    yield lag_product, (5, -4, 0), {}
    yield lag_product, (2, 1, None), {}
    yield ratio_log, (0, 0, 0, []), {}
