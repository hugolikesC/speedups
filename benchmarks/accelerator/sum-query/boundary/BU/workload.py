"""Total page impressions across eligible catalogue quotes."""


SOURCE = (
    "sum((run[1] + run[2]) * (book[1] + guide[1] + insert[1] + coupon[1]) "
    "for run in mailings "
    "for book in catalogues if book[0] == run[0] "
    "for guide in directories if guide[0] == run[3] "
    "for insert in features if insert[0] == book[2] "
    "for coupon in coupons if coupon[0] != insert[2])"
)


def direct(data):
    mailings = data["mailings"]
    catalogues = data["catalogues"]
    directories = data["directories"]
    features = data["features"]
    coupons = data["coupons"]
    return sum((run[1] + run[2]) * (book[1] + guide[1] + insert[1] + coupon[1])
               for run in mailings
               for book in catalogues if book[0] == run[0]
               for guide in directories if guide[0] == run[3]
               for insert in features if insert[0] == book[2]
               for coupon in coupons if coupon[0] != insert[2])


def generate(seed, n):
    """Build five independent orderings with shared categories."""
    if not 1 <= n <= 8192:
        raise ValueError("unsupported number of rows")
    state = seed % (1 << 32)

    def draw(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) % (1 << 32)
        return (state * limit) >> 32

    def categories(average):
        return min(n, max(2, (n + average - 1) // average))

    def keys(groups, preference):
        # Offer every category, then favor the leading fifth of categories.
        labels = list(range(groups))
        popular = (groups + 4) // 5
        for _ in range(n - groups):
            labels.append(draw(popular if draw(10) < preference else groups))
        for i in range(n - 1, 0, -1):
            j = draw(i + 1)
            labels[i], labels[j] = labels[j], labels[i]
        return labels

    families = categories(5)
    districts = categories(9)
    topics = categories(4)
    sponsors = min(48, categories(6))

    mailings = []
    for family, district in zip(keys(families, 7), keys(districts, 5)):
        copies = 50 * (1 + draw(2000))
        spares = (copies * (1 + draw(5)) + 99) // 100
        mailings.append((family, copies, spares, district))

    pages = (16, 24, 32, 36, 48, 64, 80, 96, 128)
    catalogues = tuple(
        (family, pages[draw(len(pages))], topic, serial)
        for serial, (family, topic) in enumerate(zip(keys(families, 4), keys(topics, 6)))
    )
    directories = []
    for serial, district in enumerate(keys(districts, 3)):
        dealers = 1 + draw(120)
        directories.append((district, 4 * ((dealers + 47) // 48), dealers, serial))

    features = tuple(
        (topic, 4 * (1 + draw(3)), sponsor, serial)
        for serial, (topic, sponsor) in enumerate(zip(keys(topics, 5), keys(sponsors, 7)))
    )
    coupons = []
    for serial, sponsor in enumerate(keys(sponsors, 5)):
        offers = 1 + draw(64)
        coupons.append((sponsor, 4 * ((offers + 23) // 24), offers, serial))

    return {
        "mailings": tuple(mailings),
        "catalogues": catalogues,
        "directories": tuple(directories),
        "features": features,
        "coupons": tuple(coupons),
    }
