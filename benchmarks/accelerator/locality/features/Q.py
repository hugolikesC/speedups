"""True means the estimated share of untouched tickets averages over half
across the first three revisions or fewer. False includes no revisions.
The estimate treats two bins, their two aisles and one tool as independent
uniform draws. Edits to a popular tool can affect far more tickets.
"""


def group(payload):
    (_, aisles, bins, bookings, _), frames = payload
    a, b, t = len(aisles), len(bins), len(bookings)
    revisions = frames[1:4]
    untouched = 0
    for access, stock, slots in revisions:
        pairs = (a - len(access)) * (b - len(stock))
        untouched += pairs * pairs * (t - len(slots))
    return 2 * untouched > len(revisions) * a * a * b * b * t
