"""Replay every formula and reconcile both workbooks with direct calculations."""
from fractions import Fraction
from math import ceil

from workload import cases


def budget_reference(inputs):
    totals = [[0, 0, 0] for _ in range(12)]
    result = []
    for dept in range(12):
        row = inputs[37 * dept:37 * (dept + 1)]
        limit = row[0]
        assert limit >= 0
        balance = used = need = lost = 0
        first = None
        for month, (grant, bills, orders) in enumerate(zip(row[1::3], row[2::3], row[3::3])):
            assert min(grant, bills, orders) >= 0
            balance += grant - bills - orders
            extra = lapse = 0
            if balance < 0:
                if first is None:
                    first = month + 1
                extra, balance = -balance, 0
            elif balance > limit:
                lapse, balance = balance - limit, limit
            used += bills + orders - extra
            need += extra
            lost += lapse
            totals[month][0] += bills + orders
            totals[month][1] += extra
            totals[month][2] += lapse
        assert used + lost + balance == sum(row[1::3])
        result.extend((used, need, first, balance))
    return tuple(result + [amount for month in totals for amount in month])


def purchase_reference(inputs):
    counts, costs = [], []
    surplus = 0
    for item in range(60):
        pos = 5 * item
        base, held, due, size, quote = inputs[pos:pos + 5]
        demand = ceil(Fraction(base * inputs[300 + item // 10], 10000))
        cartons = max(0, ceil(Fraction(demand - held - due, size)))
        assert held + due + size * cartons >= demand
        assert not cartons or held + due + size * (cartons - 1) < demand
        counts.append(cartons)
        costs.append(cartons * quote)
        if cartons:
            surplus += size * cartons + held + due - demand

    result = counts.copy()
    expenses = slack = budgets = 0
    for i in range(3):
        rate, minimum, bp, free, charge, budget = inputs[306 + 6*i:312 + 6*i]
        gross = sum(costs[i::3])
        rebate = int(Fraction(gross * bp, 10000) + Fraction(1, 2)) if gross >= minimum else 0
        invoice = gross - rebate
        delivery = 0 if invoice == 0 or invoice >= free else charge
        invoice += delivery
        spent = int(Fraction(rate * invoice, 1_000_000) + Fraction(1, 2))
        status = "within" if spent < budget else "at" if spent == budget else "over"
        result.extend((gross, rebate, delivery, invoice, spent, budget - spent, status))
        expenses += spent
        slack += budget - spent
        budgets += budget
    assert expenses + slack == budgets
    return tuple(result + [sum(counts), surplus, expenses, slack])


def valid(value):
    if type(value) is int:
        return -(1 << 63) <= value < 1 << 63
    if type(value) is str:
        return len(value.encode("utf-8")) < 4096
    return value is None or (type(value) is bytes and len(value) < 4096)


def verify_graph(case):
    assert type(case) is tuple and len(case) == 4
    initial, nodes, targets, frames = case
    assert all(type(xs) is tuple for xs in (initial, nodes, targets))
    assert type(frames) is list and 36 <= len(frames) <= 160 and frames[0] == {}
    m, n = len(initial), len(nodes)
    assert 10 <= m <= 600 and 200 <= n <= 3000 and 1 <= len(targets) <= 160
    assert 20000 <= n * len(frames) <= 120000
    assert all(type(x) is int and valid(x) for x in initial)
    for frame in frames:
        assert type(frame) is dict
        for key, value in frame.items():
            assert type(key) is int and 0 <= key < m and type(value) is int and valid(value)
    assert all(type(key) is int and 0 <= key < m + n for key in targets)
    reachable = set(targets)
    for j in reversed(range(n)):
        assert type(nodes[j]) is tuple and len(nodes[j]) == 2
        fn, parents = nodes[j]
        assert callable(fn) and type(parents) is tuple
        assert all(type(p) is int and 0 <= p < m + j for p in parents)
        if m + j in reachable:
            reachable.update(parents)
    assert len(reachable) == m + n


def compare(a, b):
    assert len(a) == len(b)
    assert all(type(x) is type(y) and x == y for x, y in zip(a, b))


def evaluate(case, inputs, reference):
    _, nodes, targets, _ = case
    values = list(inputs)
    for fn, parents in nodes:
        x = fn(*(values[p] for p in parents))
        assert valid(x)
        values.append(x)
    answer = tuple(values[i] for i in targets)
    compare(answer, reference(inputs))
    return answer, values


def replay(case, other, reference):
    verify_graph(case)
    verify_graph(other)
    initial, nodes, targets, frames = case
    assert (initial, targets, frames) == (other[0], other[2], other[3])
    assert [p for _, p in nodes] == [p for _, p in other[1]]
    current = list(initial)
    answers = []
    for edits in frames:
        for index, value in edits.items():
            current[index] = value
        answer, first = evaluate(case, current, reference)
        _, second = evaluate(other, current, reference)
        compare(first, second)
        answers.append(answer)
    return answers


def check_edits(budget, purchase, reports, orders):
    # Verify the intended edit patterns and that real thresholds are crossed.
    assert max(map(len, budget[3])) <= 2
    for step in range(1, len(reports), 4):
        assert len(budget[3][step]) == 2 and reports[step] == reports[step - 1]
    assert len({report[2:48:4] for report in reports}) > 1  # first gap months

    for step, edits in enumerate(purchase[3][1:], 1):
        if step % 3:
            assert set(edits) == {300, 301, 302, 303, 304, 305, 306, 312, 318}
        else:
            assert len(edits) >= 120
    for supplier in (60, 67, 74):
        for index in (supplier + 1, supplier + 2):  # rebate and freight
            assert {row[index] > 0 for row in orders} == {True, False}


def edges(budget, purchase):
    # Month one carries 25 cents. Spending the full 125 in month two is legal.
    b = list(budget[0])
    b[:37] = [25] + [100, 0, 0] * 12
    b[5:7] = [100, 25]
    first, _ = evaluate(budget, b, budget_reference)
    compare(first[:4], (125, 0, None, 25))
    b[5:7] = [125, 0]
    compare(first, evaluate(budget, b, budget_reference)[0])
    b[5] += 1
    compare(evaluate(budget, b, budget_reference)[0][:4], (125, 1, 2, 25))

    # Isolate supplier zero and exercise both half-cent ties and exact thresholds.
    p = list(purchase[0])
    p[:300] = [0, 0, 0, 10, 1050] * 60
    p[300:306] = [10000] * 6
    p[306:312] = [1500000, 1050, 500, 997, 100, 1496]

    def invoice():
        return evaluate(purchase, p, purchase_reference)[0][60:67]

    compare(invoice(), (0, 0, 0, 0, 0, 1496, "within"))
    p[0] = 10
    compare(invoice(), (1050, 53, 0, 997, 1496, 0, "at"))
    p[309] = 998
    compare(invoice(), (1050, 53, 100, 1097, 1646, -150, "over"))
    p[307] = 1051
    compare(invoice(), (1050, 0, 0, 1050, 1575, -79, "over"))
    p[300] = 10001
    order, _ = evaluate(purchase, p, purchase_reference)
    assert order[0] == 2 and order[-3] == 9


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    original = {seed: cases(seed) for seed in (1, 2)}
    for seed, streams in original.items():
        assert type(streams) is dict and list(streams) == ["j-budget-rollover", "j-purchase-plan"]
        duplicate = cases(seed)
        for name, case in streams.items():
            assert case[0] != original[3 - seed][name][0]
        budget, purchase = streams.values()
        reports = replay(budget, duplicate["j-budget-rollover"], budget_reference)
        orders = replay(purchase, duplicate["j-purchase-plan"], purchase_reference)
        check_edits(budget, purchase, reports, orders)
        edges(budget, purchase)
        for name, case in streams.items():
            print(seed, name, len(case[1]) * len(case[3]), "formula calls per full replay")
    print("All graph, replay and boundary checks passed.")


if __name__ == "__main__":
    main()
