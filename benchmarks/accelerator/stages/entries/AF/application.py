"""Format packing bench labels from parcel dispatch records."""

_SERVICE_CODES = "ESPX"
_SERVICES = ("Economy", "Standard", "Priority", "Express")
_HEADER = 15


def label():
    return "Carton sizes and shipping bands for a packing bench"


def make(seed, n, k):
    cartons = ("200x150x075", "240x170x090", "300x200x120", "325x235x150",
               "360x255x165", "400x300x200", "450x320x240", "500x350x300")
    records = []
    for i in range(n):
        # An odd stride permutes the 4 x 16 x 8 x 32 profile choices.
        slot = (997 * seed + 5779 * (i % k)) % 16384
        package, step = divmod(slot, 32)
        route, box = divmod(package, 8)
        service, zone = divmod(route, 16)
        grams = 250 * (step + 1) + (17 * seed + package) % 250
        reference = f"{seed:010d}{i + 1:04d}"
        lane = f"{_SERVICE_CODES[service]}{zone + 1:02d}"
        records.append(f"{reference} {lane} {cartons[box]} {grams:05d}")
    return tuple(records)


def prepare(item):
    # The dispatch reference and its separator occupy the first 15 characters.
    return item[_HEADER:]


def _route(code):
    service = _SERVICES[_SERVICE_CODES.index(code[0])]
    return f"{service} zone {int(code[1:])} - Box "


def _carton(size):
    a, b, c = map(int, size.split("x"))
    return f"{a / 10:g} x {b / 10:g} x {c / 10:g} cm", a * b * c


def _band(steps):
    return f" - {steps / 2:g} kg band"


def finish(value):
    code, size, grams = value.split()
    box, volume = _carton(size)
    # The label rule counts 5000 cubic millimetres as one gram.
    chargeable = max(volume, int(grams) * 5000)
    steps = (chargeable + 2_499_999) // 2_500_000
    return _route(code) + box + _band(steps)


def fast(items):
    labels = {}
    routes = {}
    cartons = {}
    lines = []
    for item in items:
        profile = item[_HEADER:]
        text = labels.get(profile)
        if text is None:
            code, size, grams = profile.split()
            prefix = routes.get(code)
            if prefix is None:
                prefix = routes[code] = _route(code)

            package = cartons.get(size)
            if package is None:
                box, volume = _carton(size)
                package = cartons[size] = (box, (volume + 2_499_999) // 2_500_000, {})

            # The same carton and effective band share a suffix on every route.
            box, minimum, suffixes = package
            steps = (int(grams) + 499) // 500
            if steps < minimum:
                steps = minimum
            suffix = suffixes.get(steps)
            if suffix is None:
                suffix = suffixes[steps] = box + _band(steps)
            text = labels[profile] = prefix + suffix
        lines.append(text)
    return tuple(lines)
