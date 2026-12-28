"""Share work across byte mappings using the exact alphabet of the current job."""

from random import Random


def label():
    return ("Render an indexed sprite through animated palettes",
            "Locate a part number under alternate separator rules",
            "List the depots used by each delivery plan",
            "Recolor a dense tile with unrelated palettes")


def _prepare(payload):
    kind, path, tables, data, query = payload
    if len(path) > 1 and len(data) + len(query) > 256:
        combined = path[0]
        for table in path[1:]:
            combined = combined.translate(table)
        path = (combined,)
    for table in path:
        data = data.translate(table)
        if query:
            query = query.translate(table)
    return kind, tables, data, query


def direct(payload):
    kind, tables, data, query = _prepare(payload)
    if kind == "render":
        return tuple(map(data.translate, tables))
    if kind == "search":
        return tuple(data.translate(t).find(query.translate(t)) for t in tables)
    return tuple(bytes(sorted(set(data.translate(t)))) for t in tables)


def _grouped(kind, tables, data, query, alphabet):
    # The same key guarantees identical mapped data and mapped query.
    memo = {}
    answers = []
    for table in tables:
        key = alphabet.translate(table)
        result = memo.get(key)
        if result is None:
            if kind == "render":
                result = data.translate(table)
            elif kind == "search":
                result = data.translate(table).find(query.translate(table))
            else:
                # For coverage, the mapped alphabet already contains every depot.
                result = bytes(sorted(set(key)))
            memo[key] = result
        answers.append(result)
    return tuple(answers)


def strong(payload):
    kind, tables, data, query = _prepare(payload)
    alphabet = set(data)
    alphabet.update(query)
    return _grouped(kind, tables, data, query, bytes(alphabet))


def _alphabet(data, query):
    # Guess a small dictionary, then delete exactly those codes in one C pass.
    # Only residual bytes need individual insertion into the set.
    if len(data) < 512:
        return bytes(set(data + query))
    sample = data[::len(data) // 256]
    known = bytes(set(sample + query))
    residual = data.translate(None, known)
    return known + bytes(set(residual)) if residual else known


def optimized(payload):
    if len(payload[2]) == 1:
        return direct(payload)
    kind, tables, data, query = _prepare(payload)
    return _grouped(kind, tables, data, query, _alphabet(data, query))


def _draw(rng, choices, n):
    pick = rng.random
    size = len(choices)
    return bytes(choices[int(pick() * size)] for _ in range(n))


def cases(seed):
    rng = Random(seed)
    codes = bytes(range(256))

    # Sprite indices select a bank. A lamp blinks while a separate water
    # ramp cycles in the full scene palette, outside this sprite.
    bank = 16 * (1 + int(8 * rng.random()))
    shift = codes[bank:] + codes[:bank]
    width = 72 + int(18 * rng.random())
    sprite = _draw(rng, codes[:16], width * 72)
    base = bytearray(_draw(rng, codes, 256))
    base[bank + 14:bank + 16] = b'\x30\xf0'
    ramp = bytes(range(0, 256, 8))
    palettes = []
    for frame in range(32):
        t = base.copy()
        t[bank + 16:bank + 48] = ramp[frame:] + ramp[:frame]
        if frame % 2:
            t[bank + 14:bank + 16] = b'\xf0\x30'
        palettes.append(bytes(t))
    first = ("render", (shift,), tuple(palettes), sprite, b"")

    # A catalog contains old underscore numbers and newer dash numbers.
    number = _draw(rng, b"0123456789", 5)
    query = b"WX-" + number
    rows = [b"PX-" + _draw(rng, b"0123456789", 5)
            for _ in range(1800 + int(500 * rng.random()))]
    rows[30 + int(300 * rng.random())] = b"wx_" + number
    rows[-1 - int(100 * rng.random())] = query
    rules = []
    for mask in range(32):
        t = bytearray(codes)
        for bit, separator in enumerate(b"/.:_~"):
            if mask & (1 << bit):
                t[separator] = ord("-")
        rules.append(bytes(t))
    second = ("search", (codes.lower(),), tuple(rules), b"\n".join(rows), query)

    # Local delivery manifests touch only some of the national zone codes.
    region = 4 + int(120 * rng.random())
    size = 12 + int(13 * rng.random())
    manifest = _draw(rng, codes[region:region + size], 12000 + int(4000 * rng.random()))
    routes = tuple(_draw(rng, codes[:48], 256) for _ in range(10))
    third = ("cover", (), routes, manifest, b"")

    # A small, high-color image and independently selected palettes.
    tile = _draw(rng, codes, 700 + int(300 * rng.random()))
    colors = tuple(_draw(rng, codes, 256) for _ in range(12))
    adverse = ("render", (), colors, tile, b"")
    return {"first": first, "second": second, "third": third, "adverse": adverse}
