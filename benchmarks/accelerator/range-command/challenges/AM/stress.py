"""Exact controls for range totals whose first few inner spans are empty."""

from math import comb


def _window_total(days, price):
    # Pick the cutoff before either review date. Once these are fixed,
    # sum all invoice positions by the formula for consecutive integers.
    total = 0
    for cutoff in range(1, days - 1):
        for earlier in range(cutoff):
            count = cutoff + earlier
            for review in range(cutoff + 1, days):
                invoice = count * price * (review + 1) - count * (count - 1) // 2
                for end in range(review, days):
                    total += (end - cutoff) * invoice
    return total


def _wear_total(runs, allowance):
    # Each trial repeats the same two-size order grid with a different weight.
    one = 0
    for large in range(4):
        for small in range(5):
            for stroke in range(7 * large + 8 * small):
                one += stroke * stroke - allowance
    return runs * (runs + 1) // 2 * one


def cases():
    horizon = 10**15
    credit, debit = 317, 9
    days, price = 7, 3
    columns, rows = 1000003, 999983
    runs, allowance = 1122334455667, 120
    size, adjust = horizon - 3, -11
    return (
        (
            "rollout-gaps",
            "sum((i-j)*(j-k)*(k-l)*(l-m)*(m+1) for i in range(1000000000000000) "
            "for j in range(i) for k in range(j) for l in range(k) for m in range(l))",
            {},
            comb(horizon + 5, 10),
        ),
        (
            "credit-aging",
            "sum(credit-debit*k for i in range(1000000000000000) "
            "for j in range(i) for k in range(8*j))",
            {"credit": credit, "debit": debit},
            (8 * credit - 28 * debit) * comb(horizon, 3) - 64 * debit * comb(horizon, 4),
        ),
        (
            "invoice-window",
            "sum((i-k)*(price*(j+1)-m) for i in range(days) for j in range(i+1) "
            "for k in range(j) for l in range(k) for m in range(k+l))",
            {"days": days, "price": price},
            _window_total(days, price),
        ),
        (
            "idle-station",
            "sum((i+k+1)*fee for i in range(shifts) for j in range(0) "
            "for k in range(i+2*j+1))",
            {"shifts": 10300001, "fee": 29},
            0,
        ),
        (
            "tile-area",
            "sum((a-b)*(c-d) for a in range(columns) for b in range(a) "
            "for c in range(rows) for d in range(c))",
            {"columns": columns, "rows": rows},
            comb(columns + 1, 3) * comb(rows + 1, 3),
        ),
        (
            "tool-wear",
            "sum((i+1)*(l*l-allowance) for i in range(runs) for j in range(5) "
            "for k in range(4) for l in range(8*j+7*k))",
            {"runs": runs, "allowance": allowance},
            _wear_total(runs, allowance),
        ),
        (
            "balanced-slots",
            "sum((2*l-j-k+1)*i*i*i*i*i+adjust for i in range(size) "
            "for j in range(i+1) for k in range(j+1) for l in range(j+k))",
            {"size": size, "adjust": adjust},
            3 * adjust * comb(size + 2, 4),
        ),
        (
            "panel-count",
            "sum((2*j+1)*(i+1) for i in range(2) for j in range(8*i+base))",
            {"base": horizon},
            horizon * horizon + 2 * (horizon + 8) * (horizon + 8),
        ),
    )
