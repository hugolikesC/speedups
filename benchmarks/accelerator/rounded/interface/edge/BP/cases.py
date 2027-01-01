"""Banquet budgets with different tie rules and chair movement costs."""


def cases():
    down = ("sum(fee*((start + x*step + half - 1)//seats) + cost*"
            "(start + step*x - seats*((step*x + start + half - 1)//seats))**2 "
            "for x in range(n))")
    dinner = dict(n=5, fee=40, start=26, step=1, half=4, seats=8, cost=4)
    # Exactly 28 guests get three tables. The last two dinners need four.
    budget = 40 * (3 + 3 + 3 + 4 + 4) + 4 * (4 + 9 + 16 + 9 + 4)

    rush = ("sum(fee*((start + half + step*x)//seats) + (base + x)*"
            "(seats*((x*step + start + half)//seats) - start - x*step)**2 "
            "for x in range(n))")
    events = dict(n=6, fee=50, start=35, step=2, half=5, seats=10, base=1)
    # Totals of 35 and 45 round upward. Later chair changes cost more.
    priority = 50 * (5 * 4 + 5) + sum(i * q for i, q in enumerate((25, 9, 1, 1, 9, 25), 1))

    refund = ("sum(fee*((half - x*loss)//seats) + cost*"
              "(loss*x + seats*((-loss*x + half)//seats))**2 for x in range(n))")
    changes = dict(n=7, fee=60, half=4, seats=8, loss=2, cost=2)
    # Relative to a full booking, losing six through twelve guests saves one table.
    change = -4 * 60 + 2 * (0 + 4 + 16 + 4 + 0 + 4 + 16)

    return (
        ("Half table down", down, dinner, budget),
        ("Rising chair cost", rush, events, priority),
        ("Cancellation credit", refund, changes, change),
        ("Inconsistent tie", down.replace("half - 1", "half", 1), dinner.copy(), None),
        ("Fourth degree", rush.replace("base + x", "base + x*x"), events.copy(), None),
        ("Nested rounding", refund.replace("//seats)", "//seats)//1", 1), changes.copy(), None),
    )
