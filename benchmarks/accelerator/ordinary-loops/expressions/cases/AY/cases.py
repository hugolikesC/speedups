"""Test when a recurring charge becomes a credit, including fractional prices."""


def stored_crates(days, opening, arrivals):
    # Control with a fixed number of additional crates each morning.
    total = 0
    crates = opening
    for _ in range(days):
        crates += arrivals
        total += crates
    return total


def rental_balance(days, price, refund_from):
    # The daily price stays fixed. Only the direction of payment changes.
    return sum(price if day < refund_from else -price for day in range(days))


def adjusted_price(days, opening, increment, switch_day):
    # Reverse the current price once. Later adjustments still add to it.
    total = 0
    price = opening
    for day in range(days):
        if day == switch_day:
            price = -price
        total += price
        price += increment
    return total


def alternating_batches(count, price, batch_size, changes):
    # Record each change between charging for a batch and buying it back.
    total = 0
    for item in range(count):
        if item and item % batch_size == 0:
            price = -price
            changes.append((item, price))
        total += price
    return total


def cases():
    yield stored_crates, (0, 8, 2), {}
    yield stored_crates, (1, 8, 2), {}
    yield stored_crates, (193, 12), {"arrivals": 5}

    # A full refund run, no refunds, and equal numbers of credits and debits.
    yield rental_balance, (9, 15, 0), {}
    yield rental_balance, (9, 15, 9), {}
    yield rental_balance, (8, 15, 4), {}
    yield rental_balance, (8, 15.0, 4), {}
    yield rental_balance, (9, -2.75), {"refund_from": 3.5}
    yield rental_balance, (0, None, None), {}
    yield rental_balance, (5, 12, None), {}
    yield rental_balance, (5.0, 12, 3), {}

    # Compare the first and last possible reversal with a missed switch.
    yield adjusted_price, (1, 19, 2, 0), {}
    yield adjusted_price, (11, 19, 2, 10), {}
    yield adjusted_price, (11, 19, 2, 11), {}
    yield adjusted_price, (11, -6, 3, 2), {}
    yield adjusted_price, (11, 12.5, -0.25, 4), {}
    yield adjusted_price, (11, 12, 1), {"switch_day": 4.5}
    yield adjusted_price, (0, None, None, 0), {}
    yield adjusted_price, (2, 12, None, 1), {}

    # A fresh log makes the updates observable even when the net cost is zero.
    yield alternating_batches, (16, 9, 4, []), {}
    yield alternating_batches, (17, 1.25, 4), {"changes": []}
    yield alternating_batches, (7, -4, 1, []), {}
    yield alternating_batches, (1, 3, 0, []), {}
    yield alternating_batches, (2, 3, 0, []), {}
