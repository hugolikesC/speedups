"""Parcel quotes from successive versions of outbound delivery records."""

from random import Random


def compute(row):
    """Return routing status, billable half-kilograms and charge in cents."""
    grams = row[4]
    if grams > 30000:
        return (2, 0, 0)
    length, width, height = row[5], row[6], row[7]
    if length > 120 or length + 2 * (width + height) > 300:
        return (2, 0, 0)

    service = row[2]
    units = (grams + 499) // 500
    if service == 0:
        if grams > 10000 or length > 60 or width > 40 or height > 35:
            return (1, 0, 0)
        return (0, units, 240 + 25 * row[3] + 15 * (units - 1))

    volume_units = (length * width * height + 2499) // 2500
    if volume_units > units:
        units = volume_units
    zone = row[3]
    if service == 1:
        charge = 350 + 55 * zone + (14 + zone) * (units - 1)
    else:
        charge = 575 + 80 * zone + (23 + 2 * zone) * (units - 1)
    return (0, units, charge + 260 * row[8] + 120 * row[9])


def special(rows, requests):
    """Reuse an adjacent quote when every tariff input is identical."""
    previous = None
    replies = []
    for row in rows:
        key = row[2:]
        if key != previous:
            reply = compute(row)
            previous = key
        replies.append(reply)
    return tuple(replies)


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    def shipment():
        category = pick(16)
        if category < 10:
            sides = (18 + pick(39), 10 + pick(30), 4 + pick(22))
            mass = 150 + pick(6000)
        elif category < 15:
            sides = (50 + pick(51), 24 + pick(37), 12 + pick(28))
            mass = 1500 + pick(22000)
        else:
            sides = (90 + pick(51), 32 + pick(35), 20 + pick(31))
            mass = 18000 + pick(17000)
        length, width, height = sorted(sides, reverse=True)
        service = pick(3)
        zone = 1 + pick(5)
        remote = int(service != 0 and pick(8) == 0)
        signature = int(service != 0 and pick(4) == 0)
        return service, zone, mass, length, width, height, remote, signature

    def manifest(mixed):
        rows = []
        remaining = 0
        for parcel in range(1, 301 + pick(81)):
            if not remaining:
                item = shipment()
                remaining = 1 if mixed else 12 + pick(23)
            remaining -= 1
            service, zone, mass, length, width, height, remote, signature = item
            # Individual orders can request a signature within a packing run.
            if service and pick(10) == 0:
                signature = 1 - signature
            rows.append((parcel, 0, service, zone, mass, length, width, height,
                         remote, signature))
            if pick(14) == 0:
                # Keep the original quote and the corrected quote in order.
                if pick(3) == 0:
                    zone = 1 + (zone + pick(4)) % 5
                else:
                    mass += 1 + pick(900)
                rows.append((parcel, 1, service, zone, mass, length, width, height,
                             remote, signature))
        return tuple(rows), ()

    return {"ordinary": manifest(False), "adverse": manifest(True)}
