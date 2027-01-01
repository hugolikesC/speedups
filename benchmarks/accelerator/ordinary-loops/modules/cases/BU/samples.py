"""Distinguish module-level definitions from functions in control-flow suites."""


def cases():
    after_if = b"""enabled = True
if enabled:
    def total(n):
        s = 0
        for i in range(n):
            s += i
        return s

# The final definition uses the same calculation.
def total(n):
    s = 0
    for i in range(n):
        s += i
    return s
"""
    before_if = b"""def points(n):
    score = 0
    for i in range(n):
        score += 3 * i
    return score

if False:
    def points(n):
        return 0
else:
    bonus = 2
"""
    in_loop = b"""for stage in range(2):
    if stage == 1:
        def charge(n):
            return 2 * n

def charges(n):
    s = 0
    for i in range(n):
        s += 2 * i
    return s

unit = 2
"""
    branches = b"""mode = 'pairs'
if mode == 'single':
    def items(n):
        return n
elif mode == 'pairs':
    def items(n):
        return 2 * n
else:
    def items(n):
        return 4 * n
"""
    choices = b"""band = 1
match band:
    case 1:
        def amount(n):
            return n + 1
    case _:
        extra = 0

# Default calculation
def amount(n):
    s = 0
    for i in range(n):
        if i > 0:
            s += i + 1
    return s
"""
    fallback = b"""slots = 4
try:
    rate = 24 // slots
except ZeroDivisionError:
    def cost(n):
        return 0
else:
    def cost(n):
        return rate * n

def subtotal(n):
    s = 0
    for i in range(n):
        s += 6 * i
    return s"""
    return (
        (after_if, 3, "total"),
        (after_if, 10, "total"),
        (before_if, 1, "points"),
        (before_if, 8, "points"),
        (in_loop, 3, "charge"),
        (in_loop, 6, "charge"),
        (in_loop, 6, "charges"),
        (branches, 6, "items"),
        (choices, 4, "amount"),
        (choices, 10, "amount"),
        (fallback, 8, "cost"),
        (fallback, 11, "subtotal"),
    )
