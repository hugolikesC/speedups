"""Batch answers for the independent press planning reports."""


def _accounts(state, schedule, ticks):
    if ticks == 0:
        return state
    stock, demand, due, cash = state
    # Leave a nonempty final prefix, even at a whole-period boundary.
    cycles, last = divmod(ticks - 1, len(schedule))
    stock_delta = balance_delta = 0
    for phase, (delivery, forecast, invoice, payment) in enumerate(schedule):
        stock_delta += delivery[4] - demand
        # In cash plus receivables, settlement of last week's bill cancels.
        balance_delta += (invoice[1] + payment[1]) * demand + payment[4]
        if phase == last:
            stock += stock_delta
            final_demand = demand + forecast[4]
            final_due = invoice[1] * demand
            cash += due + balance_delta - final_due
            if not cycles:
                return stock, final_demand, final_due, cash
        demand += forecast[4]
    # Demand repeats, so every complete period contributes the same changes.
    return (stock + cycles * stock_delta, final_demand, final_due,
            cash + cycles * balance_delta)


def solve(jobs):
    answers = []
    for kind, _, data in jobs:
        if kind == "sum":
            books = data["books"]
            first = books[0][0]
            margin = 0
            for code, copies, price, postage in data["orders"]:
                _, printing, royalty, packing = books[code - first]
                margin += copies * (price - printing - royalty) - postage - packing
            answers.append(margin)
        elif kind == "ranges":
            n = data["n"]
            # Title index and age run through the same values each month.
            slope = data["growth"] - data["sales"]
            units = n * (n + 1) * (3 * data["initial"] + (n - 1) * slope) // 6
            answers.append(units * data["storage"])
        elif kind == "step":
            answers.append(_accounts(*data))
        elif kind == "walk":
            nxt, cost, queries = data
            # At most 39 tasks. Build the departure totals in one short pass.
            prefix = [0]
            elapsed = 0
            for minutes in cost:
                elapsed += minutes
                prefix.append(elapsed)
            end = len(cost)
            restart = nxt[-1]
            period = end - restart
            lap = elapsed - prefix[restart]
            results = []
            for start, steps in queries:
                pos = start + steps
                if pos >= end:
                    turns, offset = divmod(pos - restart, period)
                    pos = restart + offset
                    delay = turns * lap + prefix[pos] - prefix[start]
                else:
                    delay = prefix[pos] - prefix[start]
                results.append((pos, delay))
            answers.append(tuple(results))
        else:
            raise ValueError(kind)
    return tuple(answers)
