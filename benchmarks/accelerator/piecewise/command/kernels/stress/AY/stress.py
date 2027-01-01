"""Balanced totals with 48 leaves and 47 internal nodes apiece."""


def _join(op, parts):
    if len(parts) == 1:
        return parts[0]
    mid = len(parts) // 2
    return op, _join(op, parts[:mid]), _join(op, parts[mid:])


def cases():
    # Twenty-four surcharges and credits share roots at 5 and 12.
    # Each comparison sees the same pair with both signs.
    tests = ("<", "<=", "==", "!=", ">=", ">")
    fees = []
    for i in range(24):
        scale = i + 1 if i < 12 else -i
        fees.append(("if", tests[i % 6], scale, -17*scale, 60*scale, i+1, -2*i))

    # All eight dimensions scale with the index at exactly two adjacent slots.
    m = 100000
    factors = []
    for i in range(8):
        size = ("if", "==", 1, -2*m-1, m*(m+1), "x", i+3)
        early = ("if", "<", 0, 1, -m, 7+i, -2)
        late = ("if", ">", 0, 1, -m-1, 20+i, -5)
        factors.append(("+", size, ("+", early, late)))

    # Twelve settlement lines reverse on the last tick, a double root.
    end = 10**15 - 1
    ledger = [("if", ">=", -1, 2*end, -end*end,
               ("*", -1000000+i, "x"), ("+", "x", 31+i))
              for i in range(12)]

    # Move both roots just inward. The original endpoints now earn separate
    # credits while the two halves of the open interval have different rates.
    h = 10**12
    tiers = []
    for i in range(12):
        inside = ("if", "<", 0, 1, -2*h, "x", 20+i)
        outside = ("if", "==", 1, -4*h, 3*h*h, -31-i, 7+i)
        tiers.append(("if", "<", 1, -4*h, 3*h*h+1, inside, outside))

    return (("fees", 19, _join("+", fees)),
            ("adjacent", 200000, _join("*", factors)),
            ("settlement", end+1, _join("+", ledger)),
            ("tiers", 4*h, _join("+", tiers)))
