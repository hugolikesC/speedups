"""Reconcile the fixed BT basket, payment, line and label joins."""


def solve(tables, edges, group):
    """Return counts and weighted totals by store for BT's fixed schema."""
    if not all(tables):
        return ()
    baskets, payments, items, labels = tables

    # A basket needs a payment to contribute. Reserve the two line statistics
    # beside the payment statistics so both branches share one basket index.
    ledger = {}
    for weight, _, basket, _ in payments:
        entry = ledger.get(basket)
        if entry is None:
            ledger[basket] = [1, weight, 0, 0]
        else:
            entry[0] += 1
            entry[1] += weight

    parcels = {}
    for weight, _, parcel, _ in labels:
        count, total = parcels.get(parcel, (0, 0))
        parcels[parcel] = count + 1, total + weight

    # Perform both lookups before writing. A miss consumes just that line.
    # Switch to explicit checks for the rest to avoid repeated exceptions.
    lines = iter(items)
    try:
        for quantity, parcel, _, basket in lines:
            entry = ledger[basket]
            count, total = parcels[parcel]
            entry[2] += count
            entry[3] += quantity * total
    except KeyError:
        for quantity, parcel, _, basket in lines:
            entry = ledger.get(basket)
            if entry is None:
                continue
            label = parcels.get(parcel)
            if label is not None:
                entry[2] += label[0]
                entry[3] += quantity * label[1]

    stores = {}
    for weight, basket, store, _ in baskets:
        entry = ledger.get(basket)
        if entry is None or entry[2] == 0:
            continue
        payments_n, payments_sum, lines_n, lines_sum = entry
        count = payments_n * lines_n
        total = weight * payments_sum * lines_sum
        result = stores.get(store)
        if result is None:
            stores[store] = [count, total]
        else:
            result[0] += count
            result[1] += total

    return tuple((store, *stores[store]) for store in sorted(stores))
