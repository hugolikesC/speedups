"""A two-week cash position report for branches with five currency accounts."""
from json import JSONEncoder
from operator import itemgetter, sub
from random import Random


_CURRENCIES = ("USD", "EUR", "GBP", "CAD", "AUD")
_BRANCHES = 16
_LOT = 10_000  # Fund reserve gaps in 100 USD increments.


def _convert(cents, rate):
    """Round each signed account to the nearest US cent, ties to even."""
    whole, rest = divmod(cents * rate, 1_000_000)
    if rest > 500_000 or (rest == 500_000 and whole % 2):
        return whole + 1
    return whole


def _funding(margin):
    # Flooring the negative margin rounds the required lot count up.
    return 0 if margin >= 0 else -(margin // _LOT) * _LOT


def _alert(total, margin):
    if total < 0:
        return "overdrawn"
    return "below reserve" if margin < 0 else None


def _total(*items):
    return sum(items)


def _short_count(*amounts):
    return sum(1 for amount in amounts if amount)


def _trace(seed):
    draw = Random(seed).randint
    # Four foreign quotes, then five (posted, held) pairs and a USD reserve
    # for each branch. All amounts are cents in their respective currencies.
    current = [1_082_700, 1_261_900, 742_100, 654_600]
    rows = range(4, 4 + 11 * _BRANCHES, 11)
    for _ in rows:
        reserve = 10_000 * draw(200, 800)
        for currency in range(5):
            share = draw(45, 65) if currency == 0 else draw(1, 25)
            posted = reserve * share // 100 + draw(0, 9999)
            current.extend((posted, draw(0, reserve // 25)))
        current.append(reserve)
    initial = tuple(current)
    frames = [{}]

    def change(edits):
        for i, amount in edits.items():
            current[i] = amount
        frames.append(edits)

    def quote(i):
        return current[i] + draw(1, 2200) * (1 if draw(0, 1) else -1)

    def branch():
        return rows[draw(0, _BRANCHES - 1)]

    for day in range(1, 11):
        change({i: quote(i) for i in range(4)})  # Opening FX quotes.
        change({row: current[row] + draw(60_000, 190_000) for row in rows})

        # Reserve a payment. A single market quote arrives before it settles.
        posted = branch() + 2 * draw(0, 4)
        held = posted + 1
        payment = draw(5000, 250_000)
        change({held: current[held] + payment})
        currency = draw(0, 3)
        change({currency: quote(currency)})
        change({posted: current[posted] - payment, held: current[held] - payment})

        # Pay a supplier, then move foreign cash between two branches.
        supplier = branch() + 2 * draw(1, 4)
        change({supplier: current[supplier] - draw(200_000, 900_000)})
        source = draw(0, _BRANCHES - 1)
        dest = (source + draw(1, _BRANCHES - 1)) % _BRANCHES
        offset = 2 * draw(1, 4)
        debit, credit = rows[source] + offset, rows[dest] + offset
        amount = draw(5000, 200_000)
        change({debit: current[debit] - amount, credit: current[credit] + amount})

        if day % 2:
            floor = branch() + 10
            step = 10_000 * draw(1, 8)
            change({floor: current[floor] + (step if draw(0, 1) else -step)})
        else:
            change({})  # Scheduled refresh with no revised reserve.
        change({i: quote(i) for i in range(4)})  # Closing FX quotes.
        if day % 5 == 0:
            change({row: current[row] - draw(200_000, 950_000) for row in rows})
        else:
            row = branch()
            change({row: current[row] - draw(1000, 85_000)})
    return initial, frames


def case(seed: int):
    initial, frames = _trace(seed)
    nodes, targets, names = [], [], []

    def cell(fn, *parents):
        index = len(initial) + len(nodes)
        nodes.append((fn, parents))
        return index

    columns = [[] for _ in _CURRENCIES]
    branch_fields = (*_CURRENCIES, "available", "margin", "funding", "alert")
    requests = []
    for number, row in enumerate(range(4, len(initial), 11), 1):
        available = []
        for i, column in enumerate(columns):
            account = row + 2 * i
            net = cell(sub, account, account + 1)
            value = net if i == 0 else cell(_convert, net, i - 1)
            available.append(value)
            column.append(value)
        total = cell(_total, *available)
        margin = cell(sub, total, row + 10)
        request = cell(_funding, margin)
        requests.append(request)
        targets.extend((*available, total, margin, request, cell(_alert, total, margin)))
        names.extend(f"branch/{number:02d}/{field}" for field in branch_fields)

    sums = [cell(_total, *column) for column in columns]
    targets.extend(sums)
    targets.extend((cell(_total, *sums), cell(_total, *requests), cell(_short_count, *requests)))
    company_fields = (*_CURRENCIES, "available", "funding", "short_count")
    names.extend(f"company/{field}" for field in company_fields)
    return initial, tuple(nodes), tuple(targets), tuple(names), frames


class _Report:
    def __init__(self, initial, names):
        self.inputs = list(initial)
        self.keys, order = zip(*sorted((name, i) for i, name in enumerate(names)))
        self.reorder = itemgetter(*order)
        self.encode = JSONEncoder(ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode

    def apply(self, edits):
        data = self.inputs
        for index, value in edits.items():
            data[index] = value
        eur, gbp, cad, aud = data[:4]
        result = []
        requested = short = 0
        for i in range(4, len(data), 11):
            usd = data[i] - data[i + 1]
            euros = _convert(data[i + 2] - data[i + 3], eur)
            pounds = _convert(data[i + 4] - data[i + 5], gbp)
            canadian = _convert(data[i + 6] - data[i + 7], cad)
            australian = _convert(data[i + 8] - data[i + 9], aud)
            total = usd + euros + pounds + canadian + australian
            margin = total - data[i + 10]
            request = _funding(margin)
            if request:
                requested += request
                short += 1
            result.extend((usd, euros, pounds, canadian, australian, total, margin,
                           request, _alert(total, margin)))

        # The first five columns of each nine-field row are already in US cents.
        sums = [sum(result[i::9]) for i in range(5)]
        result.extend((*sums, sum(sums), requested, short))
        rows = list(zip(self.keys, self.reorder(result)))
        return (self.encode(rows) + "\n").encode("ascii")


def direct(initial, names):
    return _Report(initial, names)
