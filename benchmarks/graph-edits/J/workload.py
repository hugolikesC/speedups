"""Two editable spreadsheets of fictional operating costs in integer cents."""
from operator import add, mul, sub
from random import Random


def _draw(seed):
    # Scale the seeded random() sequence in integers. Use a fixed draw count
    # instead of depending on how any particular release samples a range.
    unit = Random(seed).random

    def between(low, high):
        bits = int(unit() * (1 << 53))
        return low + (bits * (high - low + 1) >> 53)

    return between


def _builder(initial):
    nodes = []

    def cell(fn, *parents):
        index = len(initial) + len(nodes)
        nodes.append((fn, parents))
        return index

    return nodes, cell


def _total(*values):
    return sum(values)


def _first_gap(*amounts):
    for month, amount in enumerate(amounts, 1):
        if amount:
            return month
    return None


def _budget_inputs(draw):
    # Each department has a carry limit and twelve triples of cents.
    inputs, renewals = [], {}
    for _ in range(12):
        dept = len(inputs)
        normal = 10_000 * draw(50, 180)
        inputs.append(normal * draw(10, 35) // 100)
        share = draw(55, 85)
        due = dept + 2 + 3 * draw(0, 11)
        renewal = normal * draw(30, 65) // 100
        renewals[dept] = due, renewal
        for _ in range(12):
            allowance = normal * draw(90, 110) // 100
            bills = allowance * draw(share - 10, share + 10) // 100
            if len(inputs) + 1 == due:
                bills += renewal
            orders = allowance * draw(5, 25) // 100
            inputs.extend((allowance, bills, orders))
    initial = tuple(inputs)
    frames = [{}]
    for step in range(1, 72):
        dept = 37 * draw(0, 11)
        due, renewal = renewals[dept]
        month = draw(0, 11)
        line = dept + 1 + 3 * month
        if step % 24 == 0:
            edits = {}  # Refresh without changing the workbook.
        elif step % 12 == 0:
            edits = {dept: inputs[dept] + (5000 if draw(0, 1) else -5000)}
        elif step % 10 == 0:
            # The annual service invoice moves to an adjacent month.
            new = due + 3 if due < dept + 35 else due - 3
            edits = {due: inputs[due] - renewal, new: inputs[new] + renewal}
            renewals[dept] = new, renewal
        elif step % 6 == 0:
            # Move part of a monthly allowance into another month.
            other = line + 3 if month < 11 else line - 3
            amount = min(inputs[line], draw(5000, 50000))
            edits = {line: inputs[line] - amount, other: inputs[other] + amount}
        elif step % 4 == 1:
            # An open order becomes a bill. The combined commitment is unchanged.
            amount = min(inputs[line + 2], draw(1000, 25000))
            edits = {line + 1: inputs[line + 1] + amount, line + 2: inputs[line + 2] - amount}
        else:
            key = line + draw(1, 2)
            floor = renewal if key == due else 0
            edits = {key: max(floor, inputs[key] + draw(-35000, 35000))}
        for key, amount in edits.items():
            inputs[key] = amount
        frames.append(edits)
    return initial, frames


def _budget(draw):
    initial, frames = _budget_inputs(draw)
    nodes, cell = _builder(initial)
    zero = cell(_total)
    targets = []
    monthly = [([], [], []) for _ in range(12)]
    for limit in range(0, len(initial), 37):
        carry = zero
        funded, gaps = [], []
        for month, (requests, shortages, lapses) in enumerate(monthly):
            line = limit + 1 + 3 * month
            request = cell(add, line + 1, line + 2)
            available = cell(add, line, carry)
            paid = cell(min, request, available)
            gap = cell(sub, request, paid)
            unused = cell(sub, available, paid)
            carry = cell(min, limit, unused)
            lapse = cell(sub, unused, carry)
            funded.append(paid)
            gaps.append(gap)
            requests.append(request)
            shortages.append(gap)
            lapses.append(lapse)
        targets.extend((cell(_total, *funded), cell(_total, *gaps), cell(_first_gap, *gaps), carry))
    for month in monthly:
        targets.extend(cell(_total, *column) for column in month)
    return initial, tuple(nodes), tuple(targets), frames


def _forecast(base, basis_points):
    return (base * basis_points + 9999) // 10000


def _shortage(demand, stock):
    return max(0, demand - stock)


def _cartons(shortage, pack):
    return (shortage + pack - 1) // pack


def _rebate(gross, threshold, basis_points):
    return (gross * basis_points + 5000) // 10000 if gross >= threshold else 0


def _freight(net, threshold, charge):
    return charge if 0 < net < threshold else 0


def _convert(invoice, millionths):
    return (invoice * millionths + 500_000) // 1_000_000


def _status(headroom):
    return "over" if headroom < 0 else "within" if headroom > 0 else "at"


def _purchase_inputs(draw):
    # Nominal demand, units per carton and quoted foreign cents per carton.
    catalogue = [(draw(80, 280), 6 * draw(1, 4), draw(1500, 5500)) for _ in range(60)]
    # Exchange rate, rebate threshold and rate, free freight threshold,
    # delivery charge, and budget in domestic cents.
    contracts = ((950000, 300000, 250, 375000, 9000, 360000),
                 (1100000, 360000, 300, 400000, 11000, 480000),
                 (1250000, 420000, 350, 460000, 12000, 530000))
    frames = []
    for _ in range(24):
        lines = []
        for normal, pack, quote in catalogue:
            demand = normal * draw(80, 120) // 100
            on_hand = draw(0, normal)
            inbound = pack * draw(0, 4)
            lines.extend((demand, on_hand, inbound, pack, quote))
        # All three scenarios use this month's observed stock.
        for level, fx_shift in ((10000, 0), (8200, -20000), (12100, 30000)):
            row = lines + [level + draw(-300, 300) for _ in range(6)]
            for rate, *terms in contracts:
                row.extend((rate + fx_shift + draw(-5000, 5000), *terms))
            if not frames:
                initial = tuple(row)
                frames.append({})
            else:
                frames.append({i: x for i, x in enumerate(row) if previous[i] != x})
            previous = row
    return initial, frames


def _purchase(draw):
    initial, frames = _purchase_inputs(draw)
    nodes, cell = _builder(initial)
    counts, excess = [], []
    costs = [[], [], []]
    for item in range(60):
        line = 5 * item
        demand = cell(_forecast, line, 300 + item // 10)
        stock = cell(add, line + 1, line + 2)
        shortage = cell(_shortage, demand, stock)
        cartons = cell(_cartons, shortage, line + 3)
        ordered = cell(mul, cartons, line + 3)
        counts.append(cartons)
        excess.append(cell(sub, ordered, shortage))
        costs[item % 3].append(cell(mul, cartons, line + 4))

    targets = counts.copy()
    spending, remaining = [], []
    for supplier, prices in enumerate(costs):
        rate = 306 + 6 * supplier
        gross = cell(_total, *prices)
        rebate = cell(_rebate, gross, rate + 1, rate + 2)
        net = cell(sub, gross, rebate)
        freight = cell(_freight, net, rate + 3, rate + 4)
        invoice = cell(add, net, freight)
        domestic = cell(_convert, invoice, rate)
        headroom = cell(sub, rate + 5, domestic)
        targets.extend((gross, rebate, freight, invoice, domestic, headroom, cell(_status, headroom)))
        spending.append(domestic)
        remaining.append(headroom)
    targets.extend(cell(_total, *values) for values in (counts, excess, spending, remaining))
    return initial, tuple(nodes), tuple(targets), frames


def cases(seed: int) -> dict[str, tuple]:
    return {
        "j-budget-rollover": _budget(_draw(2 * seed)),
        "j-purchase-plan": _purchase(_draw(2 * seed + 1)),
    }
