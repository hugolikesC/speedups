"""Two fixed price calculation graphs. All currency amounts are integer cents."""

from operator import add, mul, sub
from random import Random


def _draws(seed):
    # Use only the seeded random() sequence. No floats enter the graphs.
    random = Random(seed).random

    def below(limit):
        return int(random() * limit)

    return below


def _builder(initial):
    nodes = []

    def node(fn, *parents):
        index = len(initial) + len(nodes)
        nodes.append((fn, parents))
        return index

    return nodes, node


def _total(*amounts):
    return sum(amounts)


def _portion(amount, basis_points):
    return (amount * basis_points + 5000) // 10000


def _free_goods(quantity, price, every):
    return (quantity // every) * price if every else 0


def _status(balance):
    return "over" if balance < 0 else "within"


def _order(seed):
    draw = _draws(seed)
    n = 64
    quantities = (0, 0, 0, 0, 1, 2, 3, 4)
    offers = (0, 0, 0, 3, 4, 6)
    coupons = (0, 0, 500, 1000, 1500, 2000)
    tax_rates = (0, 500, 1000, 825, 0, 500, 1000, 825)
    taxable = [i for i, rate in enumerate(tax_rates) if rate]
    initial = (
        tuple(quantities[draw(len(quantities))] for _ in range(n))
        + tuple(50 + draw(2451) for _ in range(n))
        + tuple(offers[draw(len(offers))] for _ in range(n))
        + tuple(coupons[draw(len(coupons))] for _ in range(n))
        + tax_rates + (120000,)
    )

    nodes, node = _builder(initial)
    lines, discounts, taxes, sections = [], [], [], []
    for group in range(8):
        for i in range(8 * group, 8 * group + 8):
            gross = node(mul, i, n + i)
            free = node(_free_goods, i, n + i, 2 * n + i)
            coupon = node(_portion, gross, 3 * n + i)
            saving = node(max, free, coupon)
            discounts.append(saving)
            lines.append(node(sub, gross, saving))
        net = node(_total, *lines[-8:])
        tax = node(_portion, net, 4 * n + group)
        taxes.append(tax)
        sections.append(node(add, net, tax))

    count = node(_total, *range(n))
    savings = node(_total, *discounts)
    tax_total = node(_total, *taxes)
    due = node(_total, *sections)
    balance = node(sub, len(initial) - 1, due)
    summary = [count, savings, tax_total, due, balance, node(_status, balance)]

    # An order clerk edits one field at a time. Accepting a field can resubmit it.
    current = list(initial)
    frames = [{}]
    for _ in range(95):
        i, action = draw(n), draw(20)
        if action < 10:
            current[i] += 1
        elif action < 12:
            current[i] = max(0, current[i] - 1)
        elif action < 14:
            current[i] = 0
        elif action == 14:
            current[i] = 1 + draw(8)
        elif action == 15:
            # Review the exemption for one section of the order.
            group = taxable[draw(len(taxable))]
            i = 4 * n + group
            current[i] = 0 if current[i] else tax_rates[group]
        elif action == 16:
            i += n
            current[i] = 50 + draw(2451)
        elif action == 17:
            i += 3 * n
            current[i] = coupons[draw(len(coupons))]
        elif action == 18:
            i = len(initial) - 1
            current[i] += 5000
        frames.append({i: current[i]})

    return initial, tuple(nodes), tuple(lines + sections + summary), frames


def _minimum_price(cost, margin):
    kept = 10000 - margin
    return (10000 * cost + kept - 1) // kept


def _sale_price(price, rate, minimum):
    # A margin constraint can block a markdown, but cannot raise the list price.
    return min(price, max(minimum, price - _portion(price, rate)))


def _forecast(stock, baseline, reduction, price):
    return min(stock, baseline + baseline * reduction // price)


def _profit(price, cost, units):
    return (price - cost) * units


def _planner(seed):
    draw = _draws(seed)
    n = 96
    prices = [100 + draw(4901) for _ in range(n)]
    costs = [p * (50 + draw(41)) // 100 for p in prices]
    typical = [4 + draw(45) for _ in range(n)]
    margins = [1200, 1500, 1800, 2000, 2200, 2500]
    common = prices + costs + margins
    stock_at = len(common)
    base_at = stock_at + n
    bonus_at = base_at + n
    budget_at = bonus_at + len(margins)
    offer_at = budget_at + 1

    # Four proposals for the same week in each branch. Replace the local sheet
    # on changing branch, but keep list prices, costs and margin rules fixed.
    frames = []
    for branch in range(16):
        scale = 65 + draw(76)
        baseline = [max(1, u * (scale + draw(31) - 15) // 100) for u in typical]
        stock = [u * (30 + draw(161)) // 100 for u in baseline]
        bonuses = [250 * draw(4) for _ in margins]
        budget = sum(p * u for p, u in zip(prices, baseline)) * (6 + draw(9)) // 100
        sheet = stock + baseline + bonuses + [budget, 500]
        if branch == 0:
            initial = tuple(common + sheet)
            frames.append({})
        else:
            frames.append(dict(enumerate(sheet, start=stock_at)))
        frames.extend({offer_at: rate} for rate in (1000, 1500, 2000))

    nodes, node = _builder(initial)
    departments = []
    for group in range(6):
        rate = node(add, offer_at, bonus_at + group)
        rows = []
        for i in range(16 * group, 16 * group + 16):
            minimum = node(_minimum_price, n + i, 2 * n + group)
            sale = node(_sale_price, i, rate, minimum)
            cut = node(sub, i, sale)
            units = node(_forecast, stock_at + i, base_at + i, cut, i)
            revenue = node(mul, sale, units)
            profit = node(_profit, sale, n + i, units)
            spend = node(mul, cut, units)
            rows.append((units, revenue, profit, spend))
        departments.append(tuple(node(_total, *column) for column in zip(*rows)))
    totals = [node(_total, *column) for column in zip(*departments)]
    balance = node(sub, budget_at, totals[-1])
    targets = [index for group in departments for index in group]
    targets.extend(totals + [balance, node(_status, balance)])
    return initial, tuple(nodes), tuple(targets), frames


def cases(seed: int) -> dict[str, tuple]:
    return {"order-entry": _order(seed), "promotion-planner": _planner(seed)}
