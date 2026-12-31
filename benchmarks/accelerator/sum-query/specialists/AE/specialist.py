"""Total contribution margin for the fixed event photo package query."""

from operator import itemgetter


def _totals(rows):
    if len(rows) == 1:
        return rows[0]
    return (sum(map(itemgetter(0), rows)), sum(map(itemgetter(1), rows)),
            sum(map(itemgetter(2), rows)), sum(map(itemgetter(3), rows)))


def solve(data):
    events = data["events"]
    packages = data["packages"]
    quotes = data["quotes"]
    shipping = data["shipping"]
    if not (events and packages and quotes and shipping):
        return 0

    paid, gifts, local, remote = _totals(events)
    standard, large, wallets, retail = _totals(packages)
    small_fee, large_fee, wallet_fee, setup = _totals(quotes)
    if len(shipping) == 1:
        sleeve, nearby_fee, remote_fee, _ = shipping[0]
    else:
        sleeve = sum(map(itemgetter(0), shipping))
        nearby_fee = sum(map(itemgetter(1), shipping))
        remote_fee = sum(map(itemgetter(2), shipping))

    # First subtotal spans events, packages and labs. It repeats per courier.
    sets = paid + gifts
    printing = standard * small_fee + large * large_fee + wallets * wallet_fee
    subtotal = (paid * retail * len(quotes) - sets * printing
                - setup * len(events) * len(packages))

    # Delivery spans events and couriers. It repeats per package and lab.
    delivery = sets * sleeve + local * nearby_fee + remote * remote_fee
    return subtotal * len(shipping) - delivery * len(packages) * len(quotes)
