"""Closed-form carton balances for the three-shift line."""


def advance(state, schedule, ticks):
    if ticks == 0:
        return state

    rack, staged, ledger, dock, shipped, losses = state
    morning, afternoon, night = schedule
    first_issue = morning[1][-1]
    first_loss = -morning[3][-1]
    opening_load = dock + staged - first_loss
    if ticks == 1:
        return (rack + morning[0][-1], first_issue, ledger + morning[2][-1] - staged,
                opening_load, shipped, losses)

    shipped += opening_load
    second_issue = afternoon[1][-1]
    second_loss = -afternoon[3][-1]
    afternoon_packs = first_issue - second_loss
    if ticks == 2:
        return (rack + morning[0][-1] - second_issue, second_issue,
                ledger + morning[2][-1] - staged - afternoon_packs,
                afternoon_packs, shipped, losses)

    # The first inventory count absorbs any opening discrepancy. Further
    # counts only post damage. Delivery exactly replaces the daily issues.
    days, tail = divmod(ticks, 3)
    last_issue = night[1][-1]
    last_loss = -night[3][-1]
    losses += ledger - rack - staged + days * (first_loss + second_loss + last_loss)
    closing_dock = afternoon_packs + second_issue - last_loss
    regular_load = closing_dock + last_issue - first_loss

    # The opening truck was already credited. A two-shift tail includes
    # one more pickup than a midnight or morning endpoint.
    if tail == 2:
        shipped += days * regular_load
        return (rack + last_issue, second_issue, rack + morning[2][-1] - afternoon_packs,
                afternoon_packs, shipped, losses)

    shipped += (days - 1) * regular_load
    if tail:
        return (rack + morning[0][-1], first_issue, rack + morning[2][-1],
                regular_load, shipped, losses)
    return rack, last_issue, rack + last_issue, closing_dock, shipped, losses
