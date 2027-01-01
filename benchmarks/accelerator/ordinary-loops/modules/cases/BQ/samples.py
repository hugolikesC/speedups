"""Explicit line joins can put a header or a charge at the left margin.
Only the physical line starting a top-level definition identifies its body.
"""


def cases():
    charge = br"""def charge(n):
    total = 0
    for i in range(n):
        total += 3 * i \
+ 2
    return total

def charge_cap(n):
    return 4 * n
"""
    header = br"""BASE = 4

def invoice(n, \
            unit=BASE) \
-> int:
    due = 0
    for i in range(n):
        due += unit * \
               (i + 1)
    return due
MINIMUM = 0
"""
    between = br"""def increment(n):
    return n + \
1

def balance \
(n, credit=1):
    value = 10
    for j in range(n):
        value -= \
            j + credit
    return value"""
    split = br"""def \
daily(n):
    amount = 0
    for day in range(n):
        amount += day \
+ 5 \
- 1
    return amount
LABEL = "daily"
""".replace(b"\n", b"\r\n")
    notes = br'''example = r"""A two-line expression
def points(n):
    return n \
+ 1
"""

def points(n):
    score = 0
    for k in range(n):
        score += k * \
k
    return score
'''
    comment = br"""# The continuation marker is \
def subtotal(n):
    total = 0
    for i in range(n):
        total += i \
            + 2
        # A comment can also end with \
        total -= 1
    return total

BASE = 2
"""
    nested = br"""def ticket(n):
    def fee(count, \
            rate=2):
        total = 0
        for i in range(count):
            total += rate * \
                     i
        return total
    return fee(n)
"""
    schedule = br"""# Morning and evening units
def units(n) \
:
    total = 0
    for slot in \
range(n):
        total += (slot + 1) \
* 2
    return total
"""
    return (
        (charge, 1, "charge"),
        (charge, 8, "charge"),
        (header, 3, "invoice"),
        (header, 4, "invoice"),
        (between, 5, "balance"),
        (split, 1, "daily"),
        (split, 2, "daily"),
        (notes, 2, "points"),
        (notes, 7, "points"),
        (comment, 2, "subtotal"),
        (nested, 2, "fee"),
        (schedule, 2, "units"),
    )
