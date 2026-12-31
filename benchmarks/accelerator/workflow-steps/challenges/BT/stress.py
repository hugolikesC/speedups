"""Eight signed walk examples stressing large positive totals."""


def cases():
    h = 10**15
    unit = 10**6
    suite = []

    # A direct scan needs only twelve individual steps for this batch.
    nxt = (2, 2, 3, 1, 4, 0)
    cost = (unit, -3, 999999, 5, 7, -4)
    queries = ((0, 0), (0, 1), (0, 2), (1, 2), (4, 2), (5, 1), (3, 2), (0, 2))
    answers = ((0, 0), (2, unit), (3, 1999999), (3, 999996),
               (4, 14), (0, -4), (2, 2), (3, 1999999))
    suite.append(("short-ledger", nxt, cost, queries, answers))

    # The largest permitted cost repeated for the largest permitted walk.
    queries = ((0, h), (0, 1), (0, h - 1), (0, 0), (0, h))
    answers = tuple((0, unit * k) for _, k in queries)
    suite.append(("exact-ceiling", (0,), (unit,), queries, answers))

    # An initial adjustment changes the result by one without changing
    # the final state. Both powers use a legal number of 32768-unit steps.
    probes = []
    answers = []
    for bits in (63, 64):
        turns = 2**(bits - 15)
        probes.extend(((1, turns + 1), (0, turns), (2, turns + 1)))
        answers.extend(((0, 2**bits + 1), (0, 2**bits), (0, 2**bits - 1)))
    suite.append(("integer-neighbors", (0, 0, 0), (32768, 1, -1),
                  tuple(probes), tuple(answers)))

    # Odd walks charge their initial state one more time than the other.
    queries = ((1, h - 1), (0, h - 1), (0, h), (1, h), (1, 1), (1, h - 1))
    answers = []
    for start, steps in queries:
        turns, odd = divmod(steps, 2)
        answers.append(((start + odd) % 2, 1999999 * turns + odd * (unit - start)))
    suite.append(("alternating-credit", (1, 0), (unit, unit - 1), queries, tuple(answers)))

    # The single negative charge is incurred on leaving state 16.
    nxt = tuple(range(1, 17)) + (0,)
    cost = (unit,) * 16 + (-unit,)
    full = h - h % 17
    queries = ((0, 16), (0, 17), (16, 0), (16, 1), (0, full - 1),
               (0, full), (0, full + 1), (16, h), (5, h - 1))
    answers = []
    for start, steps in queries:
        refunds, end = divmod(start + steps, 17)
        answers.append((end, unit * (steps - 2 * refunds)))
    suite.append(("refund-edge", nxt, cost, queries, tuple(answers)))

    # Pay a decreasing debt before a three-state credit cycle.
    tail = 4097
    nxt = tuple(range(1, tail + 3)) + (tail,)
    cost = tuple(range(-tail, 0)) + (unit, -1, 1)
    queries = ((0, tail - 1), (0, tail), (0, tail + 1), (0, tail + 2),
               (0, tail + 3), (0, h), (tail, h), (tail - 1, h), (38, h - 1))
    answers = []
    for start, steps in queries:
        debt = tail - start
        paid = min(debt, steps)
        subtotal = -(paid * (2 * debt - paid + 1) // 2)
        turns, phase = divmod(steps - paid, 3)
        total = subtotal + turns * unit + (0, unit, unit - 1)[phase]
        answers.append((start + paid + phase, total))
    suite.append(("debt-to-credit", nxt, cost, queries, tuple(answers)))

    # Paths through 4..7 arrive at 8 after two steps with totals 2, 1,
    # 0 and -1. The shared cycle visits 8, 10, 9 in that order.
    nxt = (4, 5, 6, 7, 8, 8, 8, 8, 10, 8, 9)
    cost = (unit, 0, -999999, -unit, -999998, 1, 999999, 999999, 800000, 850000, 750000)
    queries = ((2, h), (0, h), (3, h), (1, h), (0, 2), (2, 3), (3, 4), (2, h))
    answers = []
    for start, steps in queries:
        turns, phase = divmod(steps - 2, 3)
        total = 2 - start + 2400000 * turns + (0, 800000, 1550000)[phase]
        answers.append(((8, 10, 9)[phase], total))
    suite.append(("merged-residues", nxt, cost, queries, tuple(answers)))

    # Within each independent ring, the changes in position telescope.
    rings = ((0, 23, 5, 999970), (23, 31, 11, -999950), (54, 37, 19, 999950))
    links = []
    weights = []
    for base, size, stride, rate in rings:
        for x in range(size):
            y = (x + stride) % size
            links.append(base + y)
            weights.append(rate + y - x)
    queries = ((90, h), (23, h), (0, h), (54, h - 2), (15, h),
               (53, 1), (1, 23), (55, 0), (90, h))
    answers = []
    for start, steps in queries:
        base, size, stride, rate = rings[0 if start < 23 else 1 if start < 54 else 2]
        end = base + (start - base + stride * steps) % size
        answers.append((end, rate * steps + end - start))
    suite.append(("separate-rings", tuple(links), tuple(weights), queries, tuple(answers)))
    return tuple(suite)
