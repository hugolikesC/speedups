"""Preview eight featured offers across a clothing catalogue's shelves."""

from random import Random


def label():
    return "Seasonal clothing offers by colour and size"


def k():
    return 8


def score(item, read):
    """Saving in cents for this swatch, or -1 if no selected size fits."""
    stock = read(f"stock_{item}")
    if not stock or not (stock & read("sizes")):
        return -1
    style, shade = divmod(item, 8)
    if read("retiring") & (1 << shade):
        rate = read("clearance")
    else:
        rate = read(f"rate_{style}")
    if not rate:
        return 0
    return (read(f"price_{style}") * rate + 5000) // 10000


def post(value):
    """Zero for unavailable, then a base tier and one tier per full $5."""
    return 0 if value < 0 else 1 + min(value // 500, 20)


def _leaders(tiers, count):
    result = []
    for tier in range(21, -1, -1):
        i = tiers.find(tier)
        while i >= 0:
            result.append(i)
            if len(result) == count:
                return tuple(result)
            i = tiers.find(tier, i + 1)


def special(payload):
    initial, frames = payload
    fields = dict(initial)
    stock_names = tuple(f"stock_{i}" for i in range(96))
    styles_by_name = tuple((f"price_{s}", f"rate_{s}") for s in range(12))
    offers = bytearray(96)
    visible = bytearray(256)
    count = k()
    identity = bytes(range(256))
    previous = None
    cutoff = 0
    mask = identity
    results = []
    for changes, items in frames:
        # Import a broad replacement in bulk. Small edits can refresh only
        # the affected swatches or styles.
        all_styles = previous is None or len(changes) >= 24
        if all_styles:
            fields.update(changes)
            stock = bytearray(map(fields.__getitem__, stock_names))
            changes = ()
        all_sizes = False
        styles = set()
        refresh = []
        for name, value in changes:
            if fields[name] == value:
                continue
            fields[name] = value
            if name.startswith("stock_"):
                i = int(name[6:])
                stock[i] = value
                refresh.append(i)
            elif name == "sizes":
                all_sizes = True
            elif name in ("retiring", "clearance"):
                all_styles = True
            else:
                styles.add(int(name.split("_")[1]))

        # Each style has just two possible offers before checking sizes.
        retiring = fields["retiring"]
        for style in (range(12) if all_styles else styles):
            price_name, rate_name = styles_by_name[style]
            price = fields[price_name]
            normal = 1 + min(20, (price * fields[rate_name] + 5000) // 5_000_000)
            outlet = 1 + min(20, (price * fields["clearance"] + 5000) // 5_000_000)
            base = 8 * style
            for shade in range(8):
                offers[base + shade] = outlet if retiring & (1 << shade) else normal
            if not all_styles:
                refresh.extend(range(base, base + 8))

        selected = fields["sizes"]
        for i in (range(96) if all_styles or all_sizes else refresh):
            visible[i] = offers[i] if stock[i] & selected else 0

        # The lookup follows the current order and keeps duplicate placements.
        tiers = bytes(items).translate(visible)
        contenders = tiers.translate(mask)
        if contenders == previous:
            results.append(results[-1])
            continue

        answer = _leaders(tiers, count)
        results.append(answer)
        floor = tiers[answer[-1]]
        if floor != cutoff:
            cutoff = floor
            mask = bytes(floor) + identity[floor:]
            contenders = tiers.translate(mask)
        previous = contenders
    return tuple(results)


def cases(seed):
    random = Random(seed).random

    def draw(limit):
        return int(random() * limit)

    def sample(n, size):
        ids = list(range(n))
        for i in range(size):
            j = i + draw(n - i)
            ids[i], ids[j] = ids[j], ids[i]
        return ids[:size]

    def stock():
        return sum(1 << size for size in range(6) if draw(5) < 3)

    def rates():
        return 500 * draw(8)

    def settings():
        return [
            ("sizes", 1 << draw(6)),
            ("retiring", sum(1 << shade for shade in sample(8, 2))),
            ("clearance", 4000 + 500 * draw(7)),
            *((f"rate_{s}", rates()) for s in range(12)),
            *((f"stock_{i}", stock()) for i in range(96)),
        ]

    def initial():
        prices = tuple((f"price_{s}", 500 * (4 + draw(37)) - 1) for s in range(12))
        return prices + tuple(settings())

    def editing():
        start = initial()
        state = dict(start)
        slots = [i for _ in range(6) for i in sample(96, 24)]
        frames = [((), tuple(slots))]
        for step in range(1, 36):
            changes = []
            action = step % 6
            shelf = 24 * draw(6)
            if action == 0:
                changes.append(("sizes", 1 << draw(6)))
            elif action == 1:
                # Stock correction on one swatch already on the page.
                key = f"stock_{slots[shelf + draw(24)]}"
                changes.append((key, state[key] ^ (1 << draw(6))))
            elif action == 2:
                # Replace a handful of tiles on one shelf, avoiding local repeats.
                showing = slots[shelf:shelf + 24]
                unused = [i for i in range(96) if i not in showing]
                for offset in sample(24, 1 + draw(4)):
                    slots[shelf + offset] = unused.pop(draw(len(unused)))
            elif action == 3:
                changes.append((f"rate_{draw(12)}", rates()))
            elif action == 4:
                base = draw(12) * 8
                changes.extend((f"stock_{base + c}", stock()) for c in sample(8, 2 + draw(4)))
            else:
                a, b = sample(24, 2)
                slots[shelf + a], slots[shelf + b] = slots[shelf + b], slots[shelf + a]
            state.update(changes)
            frames.append((tuple(changes), tuple(slots)))
        return start, tuple(frames)

    def regional():
        start = initial()
        state = dict(start)
        core = tuple(i for _ in range(5) for i in sample(96, 24))
        frames = []
        for _ in range(32):
            # Switch warehouse and promotion plan, retaining five central shelves.
            changes = tuple((name, value) for name, value in settings() if state[name] != value)
            state.update(changes)
            local = tuple(sample(96, 12 + draw(17)))
            frames.append((changes, core + local))
        return start, tuple(frames)

    return {"ordinary": editing(), "adverse": regional()}
