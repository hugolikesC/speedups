"""Daily equipment rental prices in cents, starting with credits and ending
with charges. A contract can switch once, or use a different price inside
a promotion window. The longest contracts deliberately stress integer limits.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    limit = 10**6
    for op in ("<", "<=", "==", "!=", ">=", ">"):
        # Put the first paid day near halfway. Equality can single out just
        # the final charge, and inequality can exclude just the opening day.
        for n, shift in ((2, 0), (18, -1), (250, 1), (10**12, 0), (10**15, 1)):
            amount = rng.randint(25, 950)
            credit = (-amount, 0, 0, 0)
            fee = (amount, 0, 0, 0)
            first_paid = n // 2 + shift
            if op == "==":
                boundary = n - 1
            elif op == "!=":
                boundary = 0
            elif op in ("<=", ">"):
                boundary = first_paid - 1
            else:
                boundary = first_paid
            yes, no = (credit, fee) if op in ("<", "<=") else (fee, credit)
            yield n, (-boundary, 1, 0), op, yes, no

        # Two ties around the midpoint. Both rates change from a rebate to
        # a fee. A one-cent change can disturb otherwise symmetric prices.
        for mid in (5, 17, 41, 75):
            radius = rng.randint(1, mid - 1)
            guard = (mid * mid - radius * radius, -2 * mid, 1)
            rate = rng.randint(20, 200)
            bend = rng.randint(1, 2)
            cents = rng.choice((-1, 0, 1))
            # Expand rate*(x-mid) + bend*(x-mid)**3 + cents.
            curved = (cents - rate * mid - bend * mid**3,
                      rate + 3 * bend * mid**2, -3 * bend * mid, bend)
            linear = (-rate * mid, rate, 0, 0)
            yield 2 * mid + 1, guard, op, curved, linear

        # The second threshold moves from inside the term to just outside.
        # Both price schedules reach the coefficient limit.
        for n, gap in ((10**12 + 1, 3), (10**14, 2), (10**15 - 1, 1), (10**15, 0)):
            end = n - gap
            sign = 1 if gap % 2 else -1
            guard = (2 * end * sign, -(end + 2) * sign, sign)
            cubic = (-limit, limit, -limit, limit)
            quadratic = (1 - limit, limit - 1, limit, 0)
            yield n, guard, op, cubic, quadratic
