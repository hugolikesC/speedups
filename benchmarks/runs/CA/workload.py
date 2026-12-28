"""Daily credit allowances on three plans, billed in three-hour slots."""

from random import Random


def _spec(plans):
    # Each plan has a block of eight slots for each possible credit balance.
    bases = [0]
    for allowance, _, _ in plans[:-1]:
        bases.append(bases[-1] + 8 * (allowance + 1))

    nexts, costs = [], []
    for base, (allowance, fee, rate) in zip(bases, plans):
        for balance in range(allowance + 1):
            for slot in range(8):
                targets, charges = [], []
                for demand in range(3):
                    left = balance - demand
                    charge = max(0, -left) * rate
                    if slot == 7:
                        left = allowance
                        charge += fee
                    targets.append(base + 8 * max(0, left) + (slot + 1) % 8)
                    charges.append(charge)
                for dest, (cap, new_fee, _) in zip(bases, plans):
                    targets.append(dest + 8 * min(balance, cap) + slot)
                    charges.append(new_fee - fee)
                nexts.append(tuple(targets))
                costs.append(tuple(charges))
    return tuple(nexts), tuple(costs)


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    plans = ((1, 20 + draw(5), 15 + draw(3)),
             (2 + draw(2), 32 + draw(5), 12 + draw(3)),
             (4 + draw(2), 48 + draw(5), 9 + draw(3)))
    spec = _spec(plans)
    requests = []
    for i in range(80 + draw(13)):
        start = i if i < 2 else draw(len(spec[0]))
        runs = [(0, 0)] if i == 0 else []
        plan = draw(3)
        for _ in range(10 + draw(6)):
            # A new plan, sometimes confirmed more than once, then a
            # sustained load bracketed by shorter changes in demand.
            plan = (plan + 1 + draw(2)) % 3
            runs.append((3 + plan, (1, 1, 1, 2, 3)[draw(5)]))
            load = draw(3)
            if draw(2):
                runs.append(((load + 2) % 3, 1 + draw(7)))
            runs.append((load, 128 + draw(320)))
            runs.append(((load + 1) % 3, draw(18)))
        requests.append((start, tuple(runs)))
    return {"billing-credits": (spec, requests)}


class _Billing:
    def __init__(self, spec):
        self.nexts, self.costs = spec
        self.rows = ([], [], [])
        base = 0
        while base < len(self.nexts):
            # An idle last slot reveals the full balance and renewal fee.
            full = self.nexts[base + 7][0]
            fee = self.costs[base + 7][0]
            rate = self.costs[base][1]
            for demand, rows in enumerate(self.rows):
                # All runs crossing a reset share the same daily prefixes.
                state, daily = full, 0
                tails = []
                for _ in range(8):
                    tails.append((state, daily))
                    daily += self.costs[state][demand]
                    state = self.nexts[state][demand]
                for state in range(base, full + 8):
                    slots = 8 - state % 8
                    balance = (state - base) // 8
                    due = fee + max(0, demand * slots - balance) * rate
                    rows.append((slots, due, daily, tails, balance, rate))
            base = full + 8

    def apply(self, request):
        state, runs = request
        nexts, costs, rows = self.nexts, self.costs, self.rows
        total = 0
        for event, count in runs:
            if not count:
                continue
            if count == 1 or event >= 3:
                # Re-selecting the same plan is free and idempotent.
                total += costs[state][event]
                state = nexts[state][event]
                continue
            slots, due, daily, tails, balance, rate = rows[event][state]
            if count >= slots:
                days, tail = divmod(count - slots, 8)
                state, extra = tails[tail]
                total += due + days * daily + extra
            else:
                units = event * count
                if units > balance:
                    total += (units - balance) * rate
                    units = balance
                state += count - 8 * units
        return state, total


def special(spec):
    return _Billing(spec)
