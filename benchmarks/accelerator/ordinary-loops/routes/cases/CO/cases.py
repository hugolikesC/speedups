"""Check which price calculations Python reaches before a bad divisor or rate."""


def promotion(n, limit, discount):
    total = 0
    for i in range(n):
        price = 900 - discount if i < limit else 900
        total += (i + 1) * price
    return total


def refund(n, threshold, rate):
    total = 75
    for i in range(n):
        if i**2 <= threshold:
            credit = 15
        else:
            credit = rate * (i + 1)
        total -= credit
    return total


def deferred(n, cut, pivot):
    total = 0
    for i in range(n):
        price = 200 if i < cut else 600 // (i - pivot)
        total += price * (i + 1)
    return total


def prepaid(n, cut, pivot):
    total = 0
    for i in range(n):
        share = 600 // (i - pivot)
        price = 200 if i < cut else share
        total += price * (i + 1)
    return total


def split_fee(n, cut, people):
    total = 0
    for i in range(n):
        total += 1500 / people if i < cut else 250
    return total


def flat_fee(n, block):
    total = 0
    for i in range(n):
        # Identical prices still require evaluating the comparison.
        price = 350 if i // block < 3 else 350
        total += price
    return total


def waived(n, cut, people):
    total = 0
    for i in range(n):
        units = 0 if i < cut else 1
        total += units * (1500 // people)
    return total


def cases():
    rows = [
        (promotion, (512, 137, 85), {}),
        (promotion, (400, -1), {"discount": None}),
        (promotion, (401, 1, None), {}),
        (promotion, (0, None, "free"), {}),
        (promotion, (9, 8, 12.5), {}),
        (refund, (513, 144, -2), {}),
        (refund, (401, 400**2, None), {}),
        (refund, (401, 400**2 - 1, None), {}),
        (refund, (1, -1, True), {}),
        (split_fee, (431, 0, 0), {}),
        (split_fee, (431, 1, 0), {}),
        (split_fee, (5, 2), {"people": 4}),
        (split_fee, (1, 1, -0.0), {}),
        (flat_fee, (0, 0), {}),
        (flat_fee, (432, 0), {}),
        (flat_fee, (432, 8), {}),
    ]
    # Move the zero divisor across the cut and the end of the loop.
    for args in (
        (0, 0, 0), (1, 1, 0), (1, 0, 0),
        (417, 401, 400), (417, 400, 400), (417, 399, 400),
        (417, 400, 416), (417, 400, 417),
        (417, 417, None), (417, 416, None),
    ):
        rows.append((deferred, args, {}))
        rows.append((prepaid, args, {}))
    # A zero multiplier does not suppress evaluation of the charge.
    rows.extend([
        (waived, (-1, 1, 0), {}),
        (waived, (432, 432, 0), {}),
        (waived, (432, 432, 4), {}),
        (waived, (432, 431, 4), {}),
    ])
    return rows
