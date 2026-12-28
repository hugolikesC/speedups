"""Resolve the first depot scan for each parcel in a batch of inquiries."""

from random import Random


def project(row):
    return row[1]


def special(rows, requests):
    """Scan the ledger once, retaining only the first index for each inquiry."""
    outstanding = set(requests)
    first = {}
    for i, row in enumerate(rows):
        parcel = row[1]
        if parcel in outstanding:
            first[parcel] = i
            outstanding.remove(parcel)
            if not outstanding:
                break
    return tuple(first.get(parcel, -1) for parcel in requests)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    count = 600 + draw(81)
    held = 5 + draw(4)
    manifest = []
    issued = set()
    while len(manifest) < count + 16:
        parcel = 100_000_000 + draw(900_000_000)
        if parcel not in issued:
            issued.add(parcel)
            manifest.append(parcel)

    # Provisional route stays fixed across intake and the later handling scan.
    events = []
    for i, parcel in enumerate(manifest[:count]):
        route = 1 + draw(36)
        arrived = draw(6 * 3600)
        handled = arrived + 600 + draw(6600)
        events.append((arrived, parcel, 0, route))
        events.append((handled, parcel, 2 if i < held else 1, route))
    rows = tuple(sorted(events))
    pending = manifest[count:]

    # An exception desk checks its open tickets, then revisits individual ones.
    tickets = manifest[:held] + pending[:1]
    ordinary = tuple(tickets) + tuple(tickets[draw(len(tickets))]
                                     for _ in range(64 - len(tickets)))

    # Reconcile the latest intake together with preannounced parcels still due.
    recent = [parcel for _, parcel, action, _ in rows if action == 0][-48:]
    adverse = tuple(recent + pending)
    return {"ordinary": (rows, ordinary), "adverse": (rows, adverse)}
