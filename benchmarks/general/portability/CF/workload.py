"""Reconcile parcel inquiries with the first scan in a delivery import."""

from random import Random


def project(row):
    # The manifest prints a two-digit, one-based piece number.
    return row[2] * 100 + (row[3] - row[1] + 1)


def special(rows, requests):
    # Store zero-based piece offsets and shift each requested label once.
    first = {}
    insert = first.setdefault
    for i, row in enumerate(rows):
        insert(row[2] * 100 + row[3] - row[1], i)
    return tuple(first.get(label - 1, -1) for label in requests)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    manifests, loading, field = [], [], []
    shipment = 1000000 + draw(7000000)
    for route in range(9):
        manifest, dock, van = [], [], []
        minute = 480
        for stop in range(28 + draw(7)):
            shipment += 1 + draw(6)
            pieces = 1 if draw(5) else 2 + draw(2)
            manifest.append((shipment, pieces))
            if route == 8:
                continue  # Neither device on this route has uploaded yet.
            minute += 5 + draw(13)
            status = 1 if draw(10) else 2
            for offset in range(pieces):
                dock.append((route, 0, shipment, offset, pieces, 0, 360 + stop))
                van.append((100 + route, 1, shipment, offset + 1, pieces, status, minute))
        manifests.append(manifest)
        if route < 8:
            loading.append(dock)
            field.append(van)

    # One loading handset synced only after all eight driver uploads.
    uploads = loading[:-1] + field + loading[-1:]
    rows = tuple(row for batch in uploads for row in batch)

    def ticket(entry):
        number, count = entry
        return number * 100 + 1 + draw(count)

    ordinary = [ticket(m[draw(len(m))]) for m in manifests[:8] for _ in range(5)]
    ordinary.append(ticket(manifests[8][0]))
    ordinary.append(ordinary[draw(40)])  # Reopened inquiry.
    adverse = tuple(ticket(entry) for manifest in manifests[7:] for entry in manifest)
    return {"ordinary": (rows, tuple(ordinary)), "adverse": (rows, adverse)}
