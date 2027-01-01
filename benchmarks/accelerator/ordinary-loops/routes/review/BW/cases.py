"""Branch assignments must use the value visible at the comparison.

An overwritten calculation can still raise. Different branch targets can
leave a stale price or raise UnboundLocalError on the first read. A chained
write must also update the caller's receipt, even before a later failure.
"""


def tariff(n, center, width):
    bill = 12
    for i in range(n):
        offset = i - center
        if offset * offset <= width:
            price = 7 + offset
        else:
            price = 13 - offset
        bill += price * (i + 1)
    return bill


def reused_margin(n, cut):
    bill = 0
    for i in range(n):
        margin = i - cut
        if margin < 0:
            price = 5
        else:
            price = 9
        margin = price * (i + 1)
        bill += margin
    return bill


def replaced_quote(n, divisor, cut):
    bill = 3
    for i in range(n):
        quote = i // divisor
        quote = i - cut
        if quote <= 0:
            bill += quote * quote
        else:
            bill -= 2 * quote
    return bill


def mismatched_targets(n, special):
    bill = 0
    for i in range(n):
        if i == special:
            rebate = 4
        else:
            price = 10 + i
        bill += price
    return bill


def carried_rate(n, rate, reset):
    bill = 0
    for i in range(n):
        if i == reset:
            rate = 8
        else:
            rate = rate + 2
        bill += rate
    return bill


def receipt_price(n, cut, receipt):
    bill = 0
    for i in range(n):
        if i < cut:
            price = 10
        else:
            price = receipt[i - cut] = i + 3
        bill += price
    return bill


def branch_reset(n, cut):
    bill = 11
    for i in range(n):
        if i <= cut:
            bill = 4
        else:
            bill = 2 * i
        bill += 1
    return bill


def cases():
    return [
        (tariff, (751, 370, 25), {}),
        (tariff, (8, 4, 0), {}),
        (reused_margin, (601, 297), {}),
        (reused_margin, (14, 1), {}),
        (replaced_quote, (533, 7, 29), {}),
        (replaced_quote, (533, 0, 29), {}),
        (replaced_quote, (0, 0, 29), {}),
        (mismatched_targets, (601, 600), {}),
        (mismatched_targets, (530, 0), {}),
        (carried_rate, (720, -3), {"reset": 412}),
        (carried_rate, (15, 3.5, 6), {}),
        (receipt_price, (530, 525, [0, 0, 0, 0, 0]), {}),
        (receipt_price, (507, 504, [0, 0]), {}),
        (receipt_price, (4, 5, []), {}),
        (branch_reset, (872, 500), {}),
        (branch_reset, (1, 0), {}),
    ]
