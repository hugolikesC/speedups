"""Check each proposed warehouse transfer against a stock and capacity snapshot."""

from random import Random


def compute(row):
    tier = row[0]
    wanted = row[1]
    free = row[2] - row[3]
    if tier < 2 or not row[5]:
        free -= row[4]
    if free <= 0:
        return 0, wanted, 0

    units = min(wanted, free)
    case = row[7]
    if tier == 0:
        pallet = case * row[8]
        loads = min(units // pallet, row[9])
        shipped = loads * pallet
    elif tier == 1:
        loads = min(units // case, row[10])
        shipped = loads * case
    else:
        if tier == 2:
            shipped = min(units, row[10] * case)
        else:
            shipped = min(units, row[12] // row[11])
        if row[6]:
            shipped -= shipped % case
        loads = (shipped + case - 1) // case
    return shipped, wanted - shipped, loads


def special(rows, requests):
    """Evaluate the stream in one loop, with local fields and no saved state."""
    answers = []
    for (tier, wanted, stock, committed, reserve, approved, sealed,
         case, per_pallet, bays, spaces, grams, allowance, _, _, _) in rows:
        available = stock - committed
        if tier < 2 or not approved:
            available -= reserve
        if available <= 0:
            answers.append((0, wanted, 0))
            continue

        qty = available if available < wanted else wanted
        if tier == 0:
            case *= per_pallet
            spaces = bays
        if tier == 3:
            limit = allowance // grams
        else:
            limit = spaces * case
        if qty > limit:
            qty = limit
        if tier < 2 or sealed:
            pieces = qty // case
            qty = pieces * case
        else:
            pieces = (qty + case - 1) // case
        answers.append((qty, wanted - qty, pieces))
    return tuple(answers)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    sizes = (4, 6, 8, 10, 12, 16, 24)
    products = tuple((sizes[pick(len(sizes))], 8 + pick(21),
                      100 + pick(800), int(pick(3) == 0)) for _ in range(12))
    approvals = tuple(pick(2) for _ in range(8))

    def inventory(item):
        case, per_pallet, _, _ = products[item]
        stock = pick(4 * per_pallet * case + 1)
        committed = pick(per_pallet * case + 1)
        reserve = pick(9) * case
        return stock, committed, reserve

    def capacity():
        return pick(5), pick(25), 1000 + pick(24001)

    def proposal(hub, depot, item, tier, balance, space):
        case, per_pallet, grams, sealed = products[item]
        bays, cartons, allowance = space
        max_cases = (3 * per_pallet, 24, 12, 4)[tier]
        wanted = 1 + pick(max_cases * case)
        return (tier, wanted, *balance, approvals[depot], sealed, case,
                per_pallet, bays, cartons, grams, allowance, hub, depot, item)

    # A replenishment wave uses one stock snapshot per hub and one
    # departure schedule per lane. Proposals do not consume capacity.
    ordinary = []
    for hub in range(3):
        balances = tuple(inventory(i) for i in range(12))
        for depot in range(8):
            schedule = capacity()
            for item in range(12):
                tier = (0, 0, 1, 1, 1, 1, 1, 2, 2, 3)[pick(10)]
                ordinary.append(proposal(hub, depot, item, tier,
                                         balances[item], schedule))

    # After a disruption, interleaved replans bring current stock and
    # vehicle capacity with each request. Short-notice service dominates.
    adverse = []
    for _ in range(len(ordinary)):
        hub, depot, item = pick(3), pick(8), pick(12)
        tier = (0, 1, 2, 2, 3, 3, 3, 3)[pick(8)]
        adverse.append(proposal(hub, depot, item, tier,
                                inventory(item), capacity()))
    return {'ordinary': (tuple(ordinary), ()), 'adverse': (tuple(adverse), ())}
