"""Check every callback and compare every target with direct invoice calculations."""

from workload import cases


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def rounded(amount, rate):
    whole, fraction = divmod(amount * rate, 10000)
    return whole + (1 if fraction >= 5000 else 0)


def order_totals(data):
    qty, prices = data[:64], data[64:128]
    packs, coupons = data[128:192], data[192:256]
    tax_rates, budget = data[256:264], data[264]
    gross = 0
    lines = []
    for count, price, pack, coupon in zip(qty, prices, packs, coupons):
        gross += count * price
        paid_units = count - count // pack if pack else count
        discounted = count * price - rounded(count * price, coupon)
        lines.append(min(discounted, paid_units * price))
    sections = []
    for group, tax in enumerate(tax_rates):
        net = sum(lines[group * 8:group * 8 + 8])
        sections.append(rounded(net, 10000 + tax))
    due = sum(sections)
    summary = [sum(qty), gross - sum(lines), due - sum(lines), due, budget - due,
               "within" if due <= budget else "over"]
    return tuple(lines + sections + summary)


def campaign_totals(data):
    prices, costs, margins = data[:96], data[96:192], data[192:198]
    stock, baseline = data[198:294], data[294:390]
    bonuses, budget, offer = data[390:396], data[396], data[397]
    departments = []
    for group, margin in enumerate(margins):
        units = retail = expense = cuts = 0
        for i in range(16 * group, 16 * group + 16):
            price = prices[i]
            # Solve the margin inequality for the largest allowed cut in cents.
            room = (price - costs[i]) * 10000 - price * margin
            cap = max(0, room // (10000 - margin))
            discount = min(cap, rounded(price, offer + bonuses[group]))
            sold = min(stock[i], baseline[i] * (price + discount) // price)
            units += sold
            retail += sold * price
            expense += sold * costs[i]
            cuts += sold * discount
        departments.extend((units, retail - cuts, retail - cuts - expense, cuts))
    totals = [sum(departments[c::4]) for c in range(4)]
    spend = totals[-1]
    return tuple(departments + totals + [budget - spend, "within" if spend <= budget else "over"])


def integer(value):
    return type(value) is int and -(2**63) <= value < 2**63


def validate(case):
    require(type(case) is tuple and len(case) == 4, "case shape")
    initial, nodes, targets, frames = case
    require(type(initial) is tuple and 10 <= len(initial) <= 600, "inputs")
    require(all(integer(v) for v in initial), "integer inputs")
    require(type(nodes) is tuple and 200 <= len(nodes) <= 3000, "nodes")
    require(type(targets) is tuple and 1 <= len(targets) <= 160, "targets")
    require(type(frames) is list and 36 <= len(frames) <= 160 and frames[0] == {}, "frames")
    require(20000 <= len(nodes) * len(frames) <= 120000, "full evaluation count")
    for edits in frames:
        require(type(edits) is dict, "edit dictionary")
        for i, value in edits.items():
            require(type(i) is int and 0 <= i < len(initial) and integer(value), "replacement")
    stop = len(initial) + len(nodes)
    require(all(type(i) is int and 0 <= i < stop for i in targets), "target index")
    reachable = set(targets)
    for i in range(stop - 1, len(initial) - 1, -1):
        pair = nodes[i - len(initial)]
        require(type(pair) is tuple and len(pair) == 2, "node pair")
        fn, parents = pair
        require(callable(fn) and type(parents) is tuple, "callable and parents")
        require(all(type(p) is int and 0 <= p < i for p in parents), "topological order")
        if i in reachable:
            reachable.update(parents)
    require(len(reachable) == stop, "unreachable input or computation")


def compute(data, nodes, targets):
    values = list(data)
    for fn, parents in nodes:
        result = fn(*(values[p] for p in parents))
        require(integer(result) or (type(result) is str and result in ("over", "within")),
                "unexpected value or size")
        values.append(result)
    return tuple(values[i] for i in targets)


def replay(case, oracle):
    validate(case)
    initial, nodes, targets, frames = case
    data = list(initial)
    outputs, changed = [], []
    for edits in frames:
        changed.append(sum(data[i] != v for i, v in edits.items()))
        for i, v in edits.items():
            data[i] = v
        answer = compute(data, nodes, targets)
        require(answer == oracle(data), "direct total disagreement")
        outputs.append(answer)
    require(compute(initial, nodes, targets) == outputs[0], "callbacks changed during replay")
    return outputs, changed


def boundary_checks(streams):
    initial, nodes, targets, _ = streams["order-entry"]
    data = list(initial)
    data[:64] = [0] * 64
    data[64], data[128], data[192], data[256], data[264] = 105, 3, 1000, 1000, 347
    for count, expected in enumerate((0, 94, 189, 210, 315)):
        data[0] = count
        answer = compute(data, nodes, targets)
        require(answer[0] == expected, "half cent or free item")
    require(answer[-6:] == (4, 105, 32, 347, 0, "within"), "budget equality")
    data[264] -= 1
    require(compute(data, nodes, targets)[-2:] == (-1, "over"), "one cent over")
    data[:2], data[64:66], data[192:194] = [1, 1], [5, 5], [0, 0]
    require(compute(data, nodes, targets)[-4:-2] == (1, 11), "tax once per section")

    initial, nodes, targets, _ = streams["promotion-planner"]
    data = list(initial)
    data[198:294] = [0] * 96
    data[0], data[96], data[192], data[198], data[294] = 100, 61, 2000, 11, 10
    data[390], data[396], data[397] = 500, 253, 2000
    answer = compute(data, nodes, targets)
    require(answer[-6:] == (11, 847, 176, 253, 0, "within"), "margin ceiling and stock")
    data[96] = 90
    require(compute(data, nodes, targets)[-6:] == (10, 1000, 100, 0, 253, "within"),
            "floor above list price")


def main():
    oracles = {"order-entry": order_totals, "promotion-planner": campaign_totals}
    draws = {seed: cases(seed) for seed in (1, 2)}
    for seed, streams in draws.items():
        require(type(streams) is dict and streams.keys() == oracles.keys(), "application names")
        boundary_checks(streams)
        again = cases(seed)
        for name, oracle in oracles.items():
            case = streams[name]
            initial, nodes, targets, frames = case
            other = again[name]
            outputs, changed = replay(case, oracle)
            require(initial == other[0] and case[2:] == other[2:], "repeated draw")
            require([p for _, p in nodes] == [p for _, p in other[1]], "repeated graph")
            require((outputs, changed) == replay(other, oracle), "repeated answers")
            if name == "order-entry":
                require(max(changed) == 1 and changed.count(0) > 1, "sparse order edits")
            else:
                require(sum(n > 100 for n in changed) == 15, "branch changes")
            print(seed, name, len(initial), "inputs,", len(nodes), "nodes,",
                  len(targets), "targets,", len(frames), "frames")


if __name__ == "__main__":
    main()
