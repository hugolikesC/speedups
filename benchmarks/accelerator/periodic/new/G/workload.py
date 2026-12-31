"""Stage pallets for recurring store orders and post completed invoices."""

from random import Random


def _move(incoming, price, fee):
    # A positive dispatch fee marks the last pallet of an order.
    post = int(fee > 0)
    keep = 1 - post
    return (
        (0, 0, 0, 0, 0, 0, incoming),
        (1, 0, 0, 0, 0, 0, 0),
        (0, keep, keep, 0, 0, 0, 0),
        (0, price * keep, 0, keep, 0, 0, 0),
        (0, post, post, 0, 1, 0, 0),
        (0, price * post, 0, post, 0, 1, fee),
    )


def generate(seed, ticks):
    """Start at a reproducible point in a repeating pallet manifest."""
    rng = Random(seed)
    manifest = []
    for _ in range(rng.randint(2, 3)):
        pallets = rng.randint(2, 3)
        dispatch = rng.randint(400, 2000)
        for j in range(pallets):
            fee = dispatch if j == pallets - 1 else 0
            manifest.append((rng.randint(12, 48), rng.randint(900, 2500), fee))

    # Reconstruct the ledger at the chosen starting point, which may
    # be in the middle of an order. The incoming pallet exits two ticks later.
    start = rng.randrange(len(manifest))
    staged = subtotal = shipped = invoiced = 0
    for cases, price, fee in manifest[:start]:
        staged += cases
        subtotal += cases * price
        if fee:
            shipped += staged
            invoiced += subtotal + fee
            staged = subtotal = 0

    plan = manifest[start:] + manifest[:start]
    state = (plan[1][0], plan[0][0], staged, subtotal, shipped, invoiced)
    feeds = plan[2:] + plan[:2]
    schedule = tuple(_move(feed[0], price, fee)
                     for feed, (_, price, fee) in zip(feeds, plan))
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Move one pallet per tick, reading the old label station before shifting."""
    if not ticks:
        return state
    wrap, label, staged, subtotal, shipped, invoiced = state
    period = len(schedule)
    moves = tuple((s[0][-1], s[3][1] + s[5][1], s[5][-1])
                  for s in schedule[:min(period, ticks)])
    for t in range(ticks):
        incoming, price, fee = moves[t % period]
        staged += label
        subtotal += price * label
        if fee:
            shipped += staged
            invoiced += subtotal + fee
            staged = subtotal = 0
        wrap, label = incoming, wrap
    return wrap, label, staged, subtotal, shipped, invoiced
