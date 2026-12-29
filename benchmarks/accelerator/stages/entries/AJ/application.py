"""Print handling bands and estimated charges on synthetic parcel labels."""

_PREFIX = 16  # Ten manifest digits, hyphen, four line digits and a space.


def label():
    return "Parcel handling bands and shipping charge labels"


def make(seed, n, k):
    """Build a manifest with k distinct packing and destination records."""
    if not n:
        return ()
    requests = []
    for residue in range(k):
        # An odd stride permutes the 64 sizes, 32 loads and four zones.
        code = (181 * seed + 3037 * residue) % 8192
        size, option = divmod(code, 128)
        load, zone = divmod(option, 4)
        length = (235, 320, 420, 610)[size // 16]
        width = (155, 215, 280, 360)[size // 4 % 4]
        height = (18, 65, 145, 235)[size % 4]
        tare = 50 + 2 * height + (17 * seed + 19 * size) % 67
        grams = tare + load * (height + 25)
        requests.append(b"%03dx%03dx%03d/%05d/%d" %
                        (length, width, height, grams, zone + 1))
    manifest = b"%010d-" % seed
    return tuple(manifest + b"%04d " % (i + 1) + requests[i % k] for i in range(n))


def prepare(item):
    """Drop the manifest and line numbers to obtain the rate request."""
    return item[_PREFIX:]


def _packing(box):
    short, middle, long = sorted(map(int, box.split(b"x")))
    # A half-kilogram of billable volume occupies 2,500,000 cubic mm.
    minimum = (short * middle * long + 2_499_999) // 2_500_000
    if short <= 25 and middle <= 250 and long <= 350:
        return b"FLAT", 0, minimum
    if short <= 160 and middle <= 300 and long <= 450:
        return b"PACK", 75, minimum
    if short <= 350 and middle <= 400 and long <= 600:
        return b"CARTON", 150, minimum
    return b"LARGE", 350, minimum


def _render(band, surcharge, units, zone):
    cents = 250 + 40 * zone + surcharge + (30 + 5 * zone) * units
    return b"Z%d %s %d.%d kg $%d.%02d" % (
        zone, band, units // 2, 5 * (units % 2), cents // 100, cents % 100)


def finish(value):
    """Assign a handling band and bill the larger of scale and volume weights."""
    box, grams, zone = value.split(b"/")
    band, surcharge, minimum = _packing(box)
    units = max(minimum, (int(grams) + 499) // 500)
    return _render(band, surcharge, units, int(zone))


def fast(items):
    """Share complete requests, carton calculations and rounded tariff labels."""
    if not items:
        return ()
    requests, boxes, labels = {}, {}, {}
    output = []
    for item in items:
        value = item[_PREFIX:]
        tag = requests.get(value)
        if tag is None:
            box, grams, zone = value.split(b"/")
            profile = boxes.get(box)
            if profile is None:
                profile = boxes[box] = _packing(box)
            band, surcharge, minimum = profile
            units = (int(grams) + 499) // 500
            if units < minimum:
                units = minimum
            # Each handling band has one surcharge, regardless of box size.
            tariff = (band, units, zone)
            tag = labels.get(tariff)
            if tag is None:
                tag = labels[tariff] = _render(band, surcharge, units, int(zone))
            requests[value] = tag
        output.append(tag)
    return tuple(output)
