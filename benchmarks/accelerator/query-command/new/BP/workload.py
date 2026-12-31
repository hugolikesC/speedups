"""Bytes sent to dealer tablets for offline bicycle tyre colour catalogues."""

SOURCE = "sum((dealer[2] + dealer[3]) * (colour[3] + size[3] + edition[2]) for edition in editions for dealer in dealers if dealer[0] == edition[0] for colour in colours if colour[2] < edition[1] for size in sizes if size[0] == colour[0])"


def direct(data):
    editions = data["editions"]
    dealers = data["dealers"]
    colours = data["colours"]
    sizes = data["sizes"]
    return sum((dealer[2] + dealer[3]) * (colour[3] + size[3] + edition[2]) for edition in editions for dealer in dealers if dealer[0] == edition[0] for colour in colours if colour[2] < edition[1] for size in sizes if size[0] == colour[0])


def generate(seed, n):
    """Build a season of local issues and tyre ranges from integer draws."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 through 8192 rows")
    state = seed % 2147483646 + 1

    def draw(stop):
        nonlocal state
        state = state * 48271 % 2147483647
        return state * stop // 2147483647

    def freeze(rows):
        for i in range(len(rows) - 1, 0, -1):
            j = draw(i + 1)
            rows[i], rows[j] = rows[j], rows[i]
        return tuple(rows)

    districts = (n + 5) // 6
    families = (n + 3) // 4
    captions = [90 + draw(111) for _ in range(districts)]
    palettes = [draw(24) for _ in range(families)]
    widths = [(32, 38), (40, 47), (50, 57)]
    fittings = [widths[draw(len(widths))] for _ in range(families)]

    editions, dealers, colours, sizes = [], [], [], []
    for i in range(n):
        issue, district = divmod(i, districts)
        cutoff = 30 * (issue + 1)
        editions.append((district, cutoff, captions[district] + draw(21), issue + 1))
        dealers.append((district, i + 1, 1 + draw(7), draw(4)))

        variant, family = divmod(i, families)
        shade = (palettes[family] + 7 * variant) % 24
        if variant == 0:
            # An existing shade is in every issue for this range.
            launch = -1 - draw(90)
        elif draw(5) == 0:
            # Some releases fall on the catalogue closing day itself.
            launch = 30 * variant
        else:
            launch = 30 * (variant - 1) + draw(100)
        colours.append((family, shade, launch, 1300 + draw(5701)))
        diameter = (584, 622)[variant // 2]
        width = fittings[family][variant % 2]
        sizes.append((family, diameter, width, 400 + draw(1901)))

    return {
        "editions": freeze(editions),
        "dealers": freeze(dealers),
        "colours": freeze(colours),
        "sizes": freeze(sizes),
    }
