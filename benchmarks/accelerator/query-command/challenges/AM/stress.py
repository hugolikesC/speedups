"""Signed component movements through six levels of warehouse packaging."""

SOURCE = "sum(order[2] * (pallet[2] - pallet[3]) * (crate[2] - crate[3]) * (carton[2] - carton[3]) * (kit[2] - kit[3]) * (bag[2] - bag[3]) * (part[2] - part[3]) * posting[2] for order in orders for pallet in pallets if pallet[0] == order[1] for crate in crates if crate[0] == pallet[1] for carton in cartons if carton[0] == crate[1] for kit in kits if kit[0] == carton[1] for bag in bags if bag[0] == kit[1] for part in parts if part[0] == bag[1] for posting in postings if posting[0] < part[1])"

LINKS = ('pallets', 'crates', 'cartons', 'kits', 'bags', 'parts')
M = 1000000


def _transfer(source, target, delta):
    # Issued and reversed counts can be close even for a tiny net transfer.
    return source, target, M + min(delta, 0), M - max(delta, 0)


def _data(routes, postings):
    tables = {'orders': []}
    for name in LINKS:
        tables[name] = []
    for route, (quantities, changes, cutoff) in enumerate(routes, 1):
        key = -10 * route
        for quantity in quantities:
            tables['orders'].append((route, key, quantity, 0))
        for i, name in enumerate(LINKS):
            target = cutoff if name == 'parts' else key + 1
            tables[name].append(_transfer(key, target, changes[i]))
            key = target
    tables['postings'] = [(day, i, grams, 0) for i, (day, grams) in enumerate(postings)]
    return {name: tuple(rows) for name, rows in tables.items()}


def cases():
    # Four negative factors leave a positive packaging multiplier of 2^48.
    steps = (-256, 256, -256, 256, -256, -256)
    minimum = _data([((-128,), steps, 4)], [(4, -M), (3, 256), (5, 1)])
    # Two identical orders double a 2^62 contribution.
    above = _data([((128, 128), steps, -1)], [(-2, 128), (-1, M)])

    # Independent routes add 8 * 1024^6 and -1.
    positive = (-1024, 1024, -1024, 1024, 1024, 1024)
    unit = (-1, 1, -1, 1, -1, 1)
    maximum = _data([((8,), positive, 1), ((1,), unit, 1)], [(0, 1)])

    # Duplicate physical records at two levels multiply a signed M^8.
    alternating = (-M, M, -M, M, -M, M)
    wide = _data([((M,), alternating, 10)], [(9, M)])
    wide['crates'] *= 256
    wide['bags'] *= 2

    # Two opposite order movements cancel on the same path. The other
    # path remains negative despite sharing the posting table.
    residual = _data([((M, -M), alternating, 0), ((17,), unit, 1)], [(-1, 1)])

    # Opposite terminal factors share a parent but have different cutoffs.
    # The eligible postings sum to 3 and 8, giving 3 - 8 = -5.
    fork = _data([((-M,), (-1000, 1000, -1000, 1000, 1000, 1), 0)],
                 [(0, 5), (-2, 750000), (1, -M), (-1, -749997)])
    incoming = fork['parts'][0][0]
    fork['parts'] += (_transfer(incoming, 1, -1),)

    # Every level has two nearly cancelling rows. Each local sum is
    # either 1 or -1. Exactly three middle levels have negative sums.
    near = _data([((M, 1-M), alternating, 2)], [(1, M), (1, 1-M)])
    for name, delta in zip(LINKS, unit):
        key, target, _, _ = near[name][0]
        near[name] += (_transfer(key, target, delta * (1-M)),)

    missing = _data([((M,), alternating, 1)], [(0, M)])
    missing['kits'] = ()

    return (
        ('signed minimum', SOURCE, minimum, -(2**63)),
        ('duplicate above maximum', SOURCE, above, 2**63),
        ('signed maximum', SOURCE, maximum, 2**63 - 1),
        ('wide negative', SOURCE, wide, -512 * M**8),
        ('surviving correction', SOURCE, residual, -17),
        ('different cutoffs', SOURCE, fork, 5 * M * 1000**5),
        ('cancellation at all levels', SOURCE, near, -1),
        ('missing packaging tier', SOURCE, missing, 0),
    )
