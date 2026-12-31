"""Count border pixels excluded from a photo lab's proposed proof sheets."""

SOURCE = (
    "sum(job[2] * stock[3] * (photo[2] * photo[3] - (photo[2] - 2 * crop[1]) * (photo[3] - 2 * crop[1])) "
    "for job in jobs for photo in photos if photo[1] == job[1] "
    "for guide in guides if guide[0] == photo[0] "
    "for crop in crops if crop[1] <= guide[3] "
    "for stock in stocks if stock[1] == crop[2])"
)


def direct(data):
    jobs = data["jobs"]
    photos = data["photos"]
    guides = data["guides"]
    crops = data["crops"]
    stocks = data["stocks"]
    return sum(
        job[2] * stock[3] * (photo[2] * photo[3] - (photo[2] - 2 * crop[1]) * (photo[3] - 2 * crop[1]))
        for job in jobs
        for photo in photos if photo[1] == job[1]
        for guide in guides if guide[0] == photo[0]
        for crop in crops if crop[1] <= guide[3]
        for stock in stocks if stock[1] == crop[2]
    )


def generate(seed, n):
    if not 1 <= n <= 8192:
        raise ValueError("n must be from 1 through 8192")
    state = seed % 2147483646 + 1

    def draw(limit):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * limit // 2147483647

    def group(i, count):
        # Establish each catalogue entry, then favour popular low numbers.
        if i <= count:
            return 1 + i % count
        return 1 + min(draw(count), draw(count), draw(count))

    def shuffled(rows):
        for i in range(n - 1, 0, -1):
            j = draw(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
        return tuple(rows)

    galleries = (n + 3) // 4
    families = (n + 5) // 6
    trims = (8, 64, 32, 128, 16, 0, 48, 96, 24, 80, 160, 192)
    margins = (16, 24, 32, 48, 64, 80, 96, 128, 160)
    jitter = (0, 0, 0, -1, 1)
    sizes = ((3600, 2400), (3000, 4000), (2400, 2400), (6000, 4000))
    jobs, photos, guides, crops, stocks = [], [], [], [], []
    for i in range(n):
        number = i + 1
        # Order number, gallery, sets requested, destination lab.
        jobs.append((number, group(i, galleries), 1 + draw(4), 1 + draw(8)))
        width, height = sizes[draw(len(sizes))]
        photos.append((number, group(i, galleries), width, height))

        # Clearances at the nearer horizontal and vertical edges, in pixels.
        horizontal = margins[draw(len(margins))] + jitter[draw(len(jitter))]
        vertical = margins[draw(len(margins))] + jitter[draw(len(jitter))]
        guides.append((number, horizontal, vertical, min(horizontal, vertical)))

        # Profile number, inset on every edge, paper family, colour preset.
        crops.append((number, trims[i % len(trims)], group(i, families), 1 + draw(12)))
        # Lot number, paper family, grams per square metre, samples per set.
        stocks.append((number, group(i, families), 180 + 10 * draw(16), 1 + draw(3)))

    return {
        "jobs": shuffled(jobs),
        "photos": shuffled(photos),
        "guides": shuffled(guides),
        "crops": shuffled(crops),
        "stocks": shuffled(stocks),
    }
