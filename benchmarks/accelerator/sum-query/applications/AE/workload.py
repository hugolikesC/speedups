"""Contribution margins for alternative event photo print packages."""


SOURCE = "sum(event[0] * pack[3] - (event[0] + event[1]) * (pack[0] * lab[0] + pack[1] * lab[1] + pack[2] * lab[2] + rate[0]) - lab[3] - event[2] * rate[1] - event[3] * rate[2] for event in events for pack in packages for lab in quotes for rate in shipping)"


def direct(data):
    events = data["events"]
    packages = data["packages"]
    quotes = data["quotes"]
    shipping = data["shipping"]
    return sum(
        event[0] * pack[3]
        - (event[0] + event[1]) * (pack[0] * lab[0] + pack[1] * lab[1] + pack[2] * lab[2] + rate[0])
        - lab[3] - event[2] * rate[1] - event[3] * rate[2]
        for event in events
        for pack in packages
        for lab in quotes
        for rate in shipping
    )


def generate(seed, n):
    """Generate order records, proposed menus and compatible supplier quotes."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(limit):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * limit) >> 64

    events, packages, quotes, shipping = [], [], [], []
    for _ in range(n):
        paid = 8 + draw(93)
        gifts = 1 + paid // 24 + draw(3)
        per_parcel = 1 + draw(6)
        parcels = (paid + gifts + per_parcel - 1) // per_parcel
        remote = draw(1 + parcels // 3)
        events.append((paid, gifts, parcels - remote, remote))

    for _ in range((n + 3) // 4):
        standard = 2 + draw(7)
        large = 1 + draw(3)
        wallet = 4 * draw(4)
        retail = 500 + 85 * standard + 480 * large + 15 * wallet + 50 * draw(7)
        packages.append((standard, large, wallet, retail))

    for _ in range((n + 7) // 8):
        # Per-print prices for the three sizes, followed by setup per event.
        quotes.append((16 + draw(27), 140 + draw(171), 4 + draw(11), 600 + draw(1601)))

    for _ in range((n + 7) // 8):
        days = 2 + draw(7)
        local = 250 + 65 * (8 - days) + draw(171)
        remote = local + 250 + draw(401)
        shipping.append((25 + draw(100), local, remote, days))

    return {"events": tuple(events), "packages": tuple(packages),
            "quotes": tuple(quotes), "shipping": tuple(shipping)}
