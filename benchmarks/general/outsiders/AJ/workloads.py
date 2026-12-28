"""Allocate parcel runs between two packing lines with fractional carry."""

from math import gcd
from random import Random


def label():
    return (
        'Route carton batches across two lines with a fixed capacity ratio',
        'Route short custom orders with changing line capacities',
    )


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def share():
        a, b = 1 + pick(9), 1 + pick(9)
        return (255 * b + (a + b) // 2) // (a + b)

    def shift(lots, low, high, fixed):
        carry = pick(255)
        schedule = bytearray()
        for _ in range(lots):
            # Two stock classes need a particular line. Three can use either.
            stock = pick(5)
            if stock == 0:
                quota = 0
            elif stock == 1:
                quota = 255
            else:
                quota = share() if fixed is None else fixed
            size = low + pick(high - low + 1)
            schedule.extend(bytes([quota]) * size)
        return 'screen', carry, bytes(schedule)

    return {
        'ordinary': shift(180, 4, 80, share()),
        'adverse': shift(1500, 1, 9, None),
    }


def _assign(carry, quotas):
    assignments = bytearray()
    put = assignments.append
    for weight in quotas:
        carry += weight
        if carry < 255:
            put(0)
        else:
            put(255)
            carry -= 255
    return carry, assignments.count(255), bytes(assignments)


def special(payload):
    operation, carry, quotas = payload
    if operation != 'screen':
        raise ValueError('expected a packing line schedule')

    # Mandatory assignments leave the carry unchanged, wherever they occur.
    flexible = quotas.translate(None, b'\x00\xff')
    n = len(flexible)
    if not n:
        return carry, quotas.count(255), quotas
    rate = flexible[0]
    if flexible.count(rate) != n:
        return _assign(carry, quotas)

    # Solve the flexible subsequence as one stream across all carton batches.
    period = 255 // gcd(255, rate)
    _, _, cycle = _assign(carry, bytes([rate]) * min(period, n))
    copies, tail = divmod(n, period)
    choices = cycle * copies + cycle[:tail]
    count, end = divmod(carry + rate * n, 255)
    if n == len(quotas):
        return end, count, choices

    # Merge both kinds of mandatory position into one delimiter for scanning.
    runs = quotas.replace(b'\xff', b'\x00') + b'\x00'
    out = bytearray(quotas)
    offset = 0
    start = runs.find(rate)
    while start >= 0:
        stop = runs.index(0, start)
        following = offset + stop - start
        out[start:stop] = choices[offset:following]
        offset = following
        start = runs.find(rate, stop)
    return end, count + quotas.count(255), bytes(out)
