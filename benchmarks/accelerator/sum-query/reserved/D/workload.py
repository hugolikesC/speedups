"""Payouts if a record shop sells all consigned stock at its current grades."""

SOURCE = "sum(batch[2] * share[2] + batch[3] * share[3] for batch in stock for share in consignments if share[1] == batch[0])"


def direct(data):
    stock = data["stock"]
    consignments = data["consignments"]
    return sum(batch[2] * share[2] + batch[3] * share[3]
               for batch in stock for share in consignments if share[1] == batch[0])


def generate(seed, n):
    # Specify the integer stream and the swaps to keep fixtures reproducible.
    cursor = seed % 2147483646 + 1

    def draw(bound):
        nonlocal cursor
        cursor = 48271 * cursor % 2147483647
        return cursor * bound // 2147483647

    stock = []
    consignments = []
    extra_bins = extra_shares = n // 5
    lots = n - extra_bins
    payees = 3 + lots // 12
    code = 100 + draw(500)
    for i in range(lots):
        code += 2 + draw(7)
        # Include one split lot in both locations whenever the quotas allow.
        # Allocate the remaining second locations and payees independently.
        remaining = lots - i
        both = extra_bins > 0 if i == 0 else draw(remaining) < extra_bins
        split = extra_shares > 0 if i == 0 else draw(remaining) < extra_shares
        extra_bins -= both
        extra_shares -= split
        for location in ((1, 2) if both else (1,)):
            units = 1 + draw(4 if location == 1 else 7)
            marked = draw(units + 1) if draw(4) == 0 else 0
            stock.append((code, location, units - marked, marked))

        # An owned lot and a sold-out agreement can have no counterpart.
        agreement = code + 1 if i and draw(13) == 0 else code
        owner = 1 + draw(payees)
        regular = 500 + 50 * draw(51)
        reduced = regular - 50 * (1 + draw(regular // 100))
        if split:
            partner = 1 + (owner + draw(payees - 1)) % payees
            quarters = 1 + draw(3)
            full_share = regular * quarters // 4
            reduced_share = reduced * quarters // 4
            consignments.append((partner, agreement, full_share, reduced_share))
            regular -= full_share
            reduced -= reduced_share
        consignments.append((owner, agreement, regular, reduced))

    for rows in (stock, consignments):
        for i in range(n - 1, 0, -1):
            j = draw(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
    return {"stock": tuple(stock), "consignments": tuple(consignments)}
