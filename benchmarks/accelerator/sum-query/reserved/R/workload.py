"""Dry mix required for a bakery's pilot qualification runs."""

SOURCE = "sum(1000 * lot[3] + lot[2] * (run[3] + run[1] * (card[3] + card[2] * (tray[2] * tray[3] + run[2]))) for lot in mixes for card in cards if card[0] == lot[1] for tray in trays if tray[0] == card[1] for run in runs if run[0] == tray[1])"


def direct(data):
    mixes = data["mixes"]
    cards = data["cards"]
    trays = data["trays"]
    runs = data["runs"]
    return sum(
        1000 * lot[3] + lot[2] * (run[3] + run[1] * (card[3] + card[2] * (tray[2] * tray[3] + run[2])))
        for lot in mixes
        for card in cards if card[0] == lot[1]
        for tray in trays if tray[0] == card[1]
        for run in runs if run[0] == tray[1]
    )


def generate(seed, n):
    """Build equal-size lot, fill card, tray setup and run catalogues."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be between 1 and 8192")
    stream = 1 + seed % 2147483646

    def draw(limit):
        nonlocal stream
        stream = (stream * 48271) % 2147483647
        return stream % limit

    def shuffled(rows):
        for j in range(len(rows) - 1, 0, -1):
            k = draw(j + 1)
            rows[j], rows[k] = rows[k], rows[j]
        return tuple(rows)

    kinds = min(n, max(2, n // 2))
    stations = min(n, max(2, n // 3))
    recipe = [470 + draw(181) for _ in range(kinds)]
    # Larger portions generally need fewer cavities on a tray.
    sizes = ((25, 24), (40, 18), (55, 12), (75, 8), (95, 6))
    moulds = [sizes[draw(len(sizes))] for _ in range(kinds)]
    order = shuffled(list(range(kinds)))
    mixes, cards, trays, runs = [], [], [], []
    for i in range(n):
        # Cover every key first. Further lots, setups and runs need not be balanced.
        family = i if i < kinds else draw(kinds)
        mixes.append((i, family, recipe[family] + draw(11) - 5, 10 + draw(21)))

        variant, family = divmod(i, kinds)
        form = order[(family + variant) % kinds]
        portion, _ = moulds[form]
        cards.append((family, form, portion + draw(5) - 2, 10 + draw(36)))

        form = i if i < kinds else draw(kinds)
        _, cavities = moulds[form]
        trays.append((form, i % stations, cavities, 2 + draw(5)))

        station = i if i < stations else draw(stations)
        runs.append((station, 1 + draw(3), draw(3), 50 + draw(101)))

    return {"mixes": shuffled(mixes), "cards": shuffled(cards),
            "trays": shuffled(trays), "runs": shuffled(runs)}
