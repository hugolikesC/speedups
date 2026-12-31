"""Empty-carton inventory, dispatch and nightly reconciliation."""


def generate(seed, ticks):
    """Build a three-shift day independently of the requested horizon."""
    def draw(bits):
        # Fixed bit selection keeps the synthetic inputs reproducible.
        nonlocal seed
        seed = 1664525 * seed + 1013904223
        return (seed >> 16) & ((1 << bits) - 1)

    rack = 400 + draw(9)
    staged = 1440 + draw(9)
    ledger = rack + staged + draw(2)
    dock = 1800 + draw(10)
    shipped = 12000 + draw(15)
    losses = 20 + draw(6)
    state = (rack, staged, ledger, dock, shipped, losses)

    # Each crew stages empty cartons for the following shift.
    afternoon_issue = 1600 + draw(9)
    night_issue = 1100 + draw(9)
    morning_issue = 1440 + draw(9)
    delivery = afternoon_issue + night_issue + morning_issue
    early_damage = 1 + draw(3)
    late_damage = 1 + draw(3)
    night_damage = 1 + draw(3)

    # Morning delivery covers all three issues. Only good packs hit the ledger.
    morning = (
        (1, 0, 0, 0, 0, 0, delivery - afternoon_issue),
        (0, 0, 0, 0, 0, 0, afternoon_issue),
        (0, -1, 1, 0, 0, 0, delivery + early_damage),
        (0, 1, 0, 1, 0, 0, -early_damage),
        (0, 0, 0, 0, 1, 0, 0),
        (0, 0, 0, 0, 0, 1, 0),
    )
    # The truck picks up the opening dock balance before this crew packs.
    afternoon = (
        (1, 0, 0, 0, 0, 0, -night_issue),
        (0, 0, 0, 0, 0, 0, night_issue),
        (0, -1, 1, 0, 0, 0, late_damage),
        (0, 1, 0, 0, 0, 0, -late_damage),
        (0, 0, 0, 1, 1, 0, 0),
        (0, 0, 0, 0, 0, 1, 0),
    )
    # After staging, the remaining rack plus the new stack equals the
    # opening rack. Replace the ledger with this count and post the gap.
    night = (
        (1, 0, 0, 0, 0, 0, -morning_issue),
        (0, 0, 0, 0, 0, 0, morning_issue),
        (1, 0, 0, 0, 0, 0, 0),
        (0, 1, 0, 1, 0, 0, -night_damage),
        (0, 0, 0, 0, 1, 0, 0),
        (-1, -1, 1, 0, 0, 1, night_damage),
    )
    return state, (morning, afternoon, night), ticks


def direct(state, schedule, ticks):
    """Process each shift using the fixed carton line layout."""
    if not ticks:
        return state
    rack, staged, ledger, dock, shipped, losses = state
    morning, afternoon, night = schedule
    replenishment = morning[0][-1]
    first_issue, second_issue, last_issue = morning[1][-1], afternoon[1][-1], night[1][-1]
    ledger_credit = morning[2][-1]
    first_loss, second_loss, last_loss = -morning[3][-1], -afternoon[3][-1], -night[3][-1]

    while ticks:
        rack += replenishment
        ledger += ledger_credit - staged
        dock += staged - first_loss
        staged = first_issue
        ticks -= 1
        if not ticks:
            break

        shipped += dock
        dock = staged - second_loss
        ledger -= dock
        rack -= second_issue
        staged = second_issue
        ticks -= 1
        if not ticks:
            break

        dock += staged - last_loss
        losses += ledger - staged + last_loss - rack
        ledger = rack
        rack -= last_issue
        staged = last_issue
        ticks -= 1

    return rack, staged, ledger, dock, shipped, losses
