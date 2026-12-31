"""Close the postcard paper ledger after any number of shifts."""


def advance(state, ticks):
    if ticks == 0:
        return tuple(state)

    stock, due_today, due_next, lots, growth, cards, waste = state
    final_lots = lots + ticks * growth
    last = final_lots - growth
    made = ticks * (lots + last) // 2

    # After one shift the original second delivery is still outstanding.
    newest = 128 * last + 6
    older = due_next if ticks == 1 else newest - 128 * growth
    balance = stock + due_today + due_next - older - newest

    return (
        balance, older, newest, final_lots, growth,
        cards + 500 * made, waste + 3 * made + 6 * ticks,
    )
