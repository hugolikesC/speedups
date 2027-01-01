"""Price loops with fixed rates, balance feedback and changing bounds.

The visit counter makes writes visible even when a later charge fails.
Rebinding a range argument leaves the original iteration count intact.
"""

def tier(n, cut, early, late):
    total = 0
    for i in range(n):
        price = early if i < cut else late
        total += (i + 1) * price
    return total

def rebate(n, peak, radius):
    total = 20
    for i in range(n):
        if (i - peak)**2 <= radius**2:
            price = 3
        else:
            price = -2
        total -= price * (i + 1)**2
    return total

def feedback(n, cap, charge, refund):
    total = 0
    for i in range(n):
        price = charge if total < cap else -refund
        total += price
    return total

def carry(n, cut, fee):
    total = 1
    for i in range(n):
        prior = total
        price = fee if i < cut else prior
        total += price + i
    return total

def audited(n, cut, late, visits):
    total = 0
    for i in range(n):
        price = 4 if i < cut else late
        visits[0] += 1
        total += price * (i + 1)
    return total

def moving_cut(n, cut):
    total = 0
    for i in range(n):
        price = 5 if i < cut else -2
        cut -= 1
        total += price * i
    return total

def shrinking(n, step):
    total = 0
    for i in range(n):
        n = n - step
        price = 4 if i < n else 1
        total += price * (n + 1)
    return total

def bound_as_index(n, cut):
    total = 0
    for n in range(n):
        price = 3 if n < cut else 7
        total += n * price
    return total

def shadow_range(n, range):
    total = 0
    for i in range(n):
        price = 5 if i < 12 else 2
        total += price
    return total

def cases():
    return (
        (tier, (513, 256, 7, -3), {}),
        (tier, (400, 0), {"early": None, "late": 5}),
        (tier, (-2, None, None, None), {}),
        (tier, (9, True, 1.25, 2), {}),
        (tier, (400.0, 8, 5, 1), {}),
        (rebate, (521, 260, 11), {}),
        (rebate, (401,), {"peak": 400, "radius": 0}),
        (feedback, (542, 25, 5, 3), {}),
        (feedback, (416, -2, 4, 9), {}),
        (feedback, (10, 5, 1, None), {}),
        (carry, (460, 432, -7), {}),
        (carry, (16, 0, None), {}),
        (audited, (450, 390, 0, [12]), {}),
        (audited, (425, 411, None), {"visits": [0]}),
        (audited, (0, 2, 1, []), {}),
        (audited, (2, 2, 1, []), {}),
        (audited, (512, 2, 1, (0,)), {}),
        (moving_cut, (501, 404), {}),
        (moving_cut, (400, 1), {}),
        (shrinking, (511, 1), {}),
        (shrinking, (514, 2), {}),
        (shrinking, (387, -3), {}),
        (bound_as_index, (481, 19), {}),
        (bound_as_index, (), {"n": 0, "cut": None}),
        (shadow_range, (402, 1), {}),
        (shadow_range, (0,), {"range": None}),
    )
