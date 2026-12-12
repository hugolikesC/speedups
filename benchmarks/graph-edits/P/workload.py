"""Two fixed production plans with revised inputs. All quantities are integers."""
from operator import add


# Minutes per operation for one order, in station order.
_TIMES = ((8, 14), (9, 15), (9, 14), (5, 11), (10, 16), (10, 17), (4, 9))


def _draw(seed):
    """Local 64-bit linear congruential generator with integer range mapping."""
    state = seed % (1 << 64)

    def pick(low, high):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) % (1 << 64)
        return low + ((state * (high - low + 1)) >> 64)

    return pick


class _Plan:
    def __init__(self, inputs):
        self.initial = tuple(inputs)
        self.nodes = []

    def node(self, fn, *parents):
        index = len(self.initial) + len(self.nodes)
        self.nodes.append((fn, parents))
        return index

    def case(self, targets, frames):
        return self.initial, tuple(self.nodes), tuple(targets), frames


def _total(*amounts):
    return sum(amounts)


def _late(finish, due):
    return max(0, finish - due)


def _count_late(*delays):
    return sum(delay > 0 for delay in delays)


def _revisions(initial, pick):
    frames = [{}]
    for _ in range(95):
        event = pick(1, 10)
        if event == 1:  # Revised station opening.
            edit = {pick(0, 6): pick(0, 45)}
        elif event <= 4:  # One pallet supplies four orders.
            pallet = pick(7, 26)
            edit = {pallet: max(0, initial[pallet] + pick(-15, 36))}
        else:
            first = 27 + 8 * pick(0, 39)
            if event == 10:  # A board variant changes flash and test times together.
                extra = pick(1, 5)
                edit = {first + s: initial[first + s] + extra for s in (3, 5)}
            else:
                station = pick(0, 6)
                low, high = _TIMES[station]
                edit = {first + station: pick(low, high + 3)}
        frames.append(edit)
    return frames


def _assembly(pick):
    # Seven station openings, ten pairs of pallets, then duration and due records.
    inputs = [pick(0, 18) for _ in _TIMES]
    for shipment in range(10):
        inputs.extend(max(0, 56 * shipment + pick(-15, 15)) for _ in range(2))
    for order in range(40):
        inputs.extend(pick(low, high) for low, high in _TIMES)
        inputs.append(30 * ((70 + 14 * order + 29) // 30))  # Dispatch slot.

    plan = _Plan(inputs)
    free = list(range(7))
    finishes, delays = [], []
    for order in range(40):
        first = 27 + 8 * order
        pallet = 7 + 2 * (order // 4)

        # Only max and add are stored as callbacks for each station.
        def run(station, *ready):
            start = plan.node(max, free[station], *ready)
            free[station] = plan.node(add, start, first + station)
            return free[station]

        housing = run(1, run(0, pallet))
        board = run(3, run(2, pallet + 1))
        assembled = run(4, housing, board)
        packed = run(6, run(5, assembled))
        finishes.append(packed)
        delays.append(plan.node(_late, packed, first + 7))

    summary = [plan.node(_total, *delays), plan.node(_count_late, *delays)]
    return plan.case(finishes + delays + summary, _revisions(inputs, pick))


def _replenish(available, demand, reserve, batch):
    shortfall = max(0, demand + reserve - available)
    return ((shortfall + batch - 1) // batch) * batch


def _closing(available, receipt, demand):
    return available + receipt - demand


def _portions(singles, pairs, fours):
    return singles + 2 * pairs + 4 * fours


def _forecasts(initial, pick):
    """Alternative demand scenarios for the same six weeks and firm receipts."""
    frames = [{}]
    current = initial.copy()
    for _ in range(79):
        region_shift = [pick(-12, 12) for _ in range(3)]
        blend = [pick(-10, 14) for _ in range(4)]
        edit = {}
        for week in range(6):
            market = pick(-6, 8)
            for item in range(12):
                for region in range(3):
                    index = 60 + 44 * week + 8 + 3 * item + region
                    percent = 100 + market + region_shift[region] + blend[item // 3] + pick(-4, 4)
                    demand = (initial[index] * percent + 50) // 100
                    if demand != current[index]:
                        edit[index] = current[index] = demand
        frames.append(edit)
    return frames


def _tea(pick):
    # Four blends in cartons of 1, 2 or 4 tins. The last eight items are
    # four blend portions, three sizes of carton and a common empty tin.
    reserve = [72, 48, 24] * 4 + [450] * 4 + [600, 360, 180, 1800]
    batch = [48, 24, 12] * 4 + [250] * 4 + [300, 200, 100, 1000]
    inputs = [pick(n, 3 * n) for n in reserve] + reserve + batch
    for week in range(6):
        # Firm supplier receipts run out after week three.
        inputs.extend(pick(0, max(0, 3 - week)) * n for n in batch[12:])
        for item in range(12):
            pack = (1, 2, 4)[item % 3]
            inputs.extend(pick(180, 380) // pack for _ in range(3))

    plan = _Plan(inputs)
    stock = list(range(20))
    receipts = []
    for week in range(6):
        first = 60 + 44 * week

        # Each receipt is the smallest nonnegative batch multiple covering
        # this week's withdrawals and the minimum closing balance.
        def supply(item, demand):
            available = stock[item]
            if item >= 12:
                available = plan.node(add, available, first + item - 12)
            quantity = plan.node(_replenish, available, demand, 20 + item, 40 + item)
            stock[item] = plan.node(_closing, available, quantity, demand)
            receipts.append(quantity)
            return quantity

        packs = []
        for item in range(12):
            sales = first + 8 + 3 * item
            demand = plan.node(_total, sales, sales + 1, sales + 2)
            packs.append(supply(item, demand))

        portions = [plan.node(_portions, *packs[i:i + 3]) for i in range(0, 12, 3)]
        cartons = [plan.node(_total, *packs[i::3]) for i in range(3)]
        tins = plan.node(_total, *portions)
        for item, demand in enumerate(portions + cartons + [tins], 12):
            supply(item, demand)

    return plan.case(receipts + stock, _forecasts(inputs, pick))


def cases(seed: int) -> dict[str, tuple]:
    return {
        "assembly-dispatch": _assembly(_draw(2 * seed)),
        "tea-replenishment": _tea(_draw(2 * seed + 1)),
    }
