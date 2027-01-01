"""Exercise range lengths around 384 before a generator's filter runs.

A large ticket offset need not mean many visits. Small explicit arguments
can select a long default range or a wide interval crossing zero. Filtering
can also prevent an invalid price from ever being multiplied.
"""


def ticket_fees(stop=1_000_000_000_769, step=2, offset=1_000_000_000_000, skip=4):
    return sum(
        serial - offset + 1
        for serial in range(offset, stop, step)
        if serial - offset >= skip
    )


def reverse_audit(stop, /, offset=1_000_000_000_000, *, step=-1, residue=0):
    return sum(
        offset - serial + 1
        for serial in range(offset, stop, step)
        if serial % 5 == residue
    )


def adjustments(start, stop, price=5, *, offset=1_000_000_000_000):
    return sum(offset + day * price for day in range(start, stop) if day < 0)


def open_orders(days, batches, offset=1_000_000_000_000):
    return sum(
        offset + day - batch
        for day in range(days)
        for batch in range(batches)
        if day >= batch
    )


def cases():
    origin = 1_000_000_000_000
    return [
        (ticket_fees, (), {}),
        (ticket_fees, (origin + 766,), {}),
        (ticket_fees, (), {"stop": origin + 768}),
        (ticket_fees, (), {"step": 1, "skip": 768}),
        (ticket_fees, (origin + 1,), {"skip": 0}),
        (ticket_fees, (origin + 3_840_000, 10_000), {}),
        (ticket_fees, (), {"step": 10_000, "stop": origin + 3_840_001}),
        (reverse_audit, (origin - 384,), {}),
        (reverse_audit, (origin - 385, origin), {"residue": 2}),
        (reverse_audit, (-1,), {"step": -origin}),
        (reverse_audit, (origin + 1,), {"step": 0}),
        (reverse_audit, (), {"stop": origin - 1}),
        (adjustments, (-191, 192), {}),
        (adjustments, (-192,), {"stop": 192}),
        (adjustments, (), {"start": -192, "stop": 193}),
        (adjustments, (0, 700, None), {}),
        (adjustments, (-1, 700, None), {}),
        (open_orders, (16, 24), {}),
        (open_orders, (), {"batches": 35, "days": 11}),
        (open_orders, (405, 0), {}),
    ]
