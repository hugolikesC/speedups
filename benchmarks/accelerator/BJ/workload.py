"""Offline colour matching for a hobby shop's model paint catalogue."""

from random import Random


_PRICES = (
    "line00", "line01", "line02", "line03", "line04", "line05", "line06", "line07",
    "line08", "line09", "line10", "line11", "line12", "line13", "line14", "line15",
)
_BASES = (
    (144, 77, 43), (112, 123, 74), (48, 92, 152), (179, 51, 40),
    (211, 196, 158), (85, 87, 89), (232, 164, 55), (44, 146, 131),
)


def label():
    return "Hobby shop offline paint swatch search"


def score(item, read):
    """Return the weighted squared colour error, or -1 for a hidden product."""
    tag = item >> 24
    if not (read("finishes") & (1 << (tag & 3))):
        return -1
    if not (tag & 4) and read("stock_only"):
        return -1
    if read(_PRICES[tag >> 3]) > read("budget"):
        return -1
    target = read("sample")
    dr = ((item >> 16) & 255) - (target >> 16)
    dg = ((item >> 8) & 255) - ((target >> 8) & 255)
    db = (item & 255) - (target & 255)
    return 3 * dr * dr + 4 * dg * dg + 2 * db * db


def post(value):
    """Convert the error to a zero for hidden or a one-to-five match badge."""
    if value < 0:
        return 0
    if value <= 576:
        return 5
    if value <= 3600:
        return 4
    if value <= 14400:
        return 3
    if value <= 57600:
        return 2
    return 1


def cases(seed):
    uniform = Random(seed).random

    def draw(n):
        return int(uniform() * n)

    def shade(spread):
        rgb = 0
        for base in _BASES[draw(len(_BASES))]:
            c = base + draw(2 * spread + 1) - spread
            rgb = (rgb << 8) | min(255, max(0, c))
        return rgb

    def stream(roaming):
        # Uniform price within each line. Different finishes and stocks
        # belong to the individual products on a colour chart.
        catalogue = []
        for line in range(len(_PRICES)):
            for _ in range(64):
                finish = draw(4)
                stocked = int(draw(5) != 0)
                tag = (line << 3) | (stocked << 2) | finish
                catalogue.append((tag << 24) | shade(40))

        prices = tuple((field, 250 + 25 * draw(24)) for field in _PRICES)
        initial = prices + (("sample", shade(20)), ("finishes", 15),
                            ("budget", 650), ("stock_only", 0))

        def mix(start, stop):
            for i in range(start, stop):
                j = i + draw(len(catalogue) - i)
                catalogue[i], catalogue[j] = catalogue[j], catalogue[i]

        mix(0, 192)
        pinned = tuple(catalogue[:4])
        frames = []
        for step in range(28):
            changes = []
            if step and (roaming or step == 14):
                changes.append(("sample", shade(20)))
            if step and draw(4) == 0:
                changes.append((_PRICES[draw(len(_PRICES))], 250 + 25 * draw(24)))
            if step and step % 7 == 2:
                changes.append(("budget", 425 + 25 * draw(14)))
            if step and step % 7 == 4:
                changes.append(("finishes", (3, 5, 7, 12, 15)[draw(5)]))
            if step and step % 7 == 6:
                changes.append(("stock_only", (step // 7 + 1) % 2))

            if roaming:
                count = 160 + draw(65)
                mix(0, count)
            else:
                count = 192
                if step:
                    # Replace a handful of slots with products off the page.
                    for _ in range(4 + draw(9)):
                        i = draw(count)
                        j = count + draw(len(catalogue) - count)
                        catalogue[i], catalogue[j] = catalogue[j], catalogue[i]
            items = pinned + tuple(catalogue[:count])
            frames.append((tuple(changes), items))
        return initial, tuple(frames)

    return {"ordinary": stream(False), "adverse": stream(True)}


def _visibility(settings):
    # A tag encodes price line, stock and finish, independently of RGB.
    mask = settings["finishes"]
    enabled = bytes((mask >> f) & 1 for f in range(4))
    allowed = (bytes(4) if settings["stock_only"] else enabled) + enabled
    budget = settings["budget"]
    hidden = bytes(8)
    return b"".join(allowed if settings[name] <= budget else hidden for name in _PRICES)


def _matcher(target):
    red, green, blue = target >> 16, (target >> 8) & 255, target & 255

    def match(item):
        dr = ((item >> 16) & 255) - red
        dg = ((item >> 8) & 255) - green
        db = (item & 255) - blue
        return post(3 * dr * dr + 4 * dg * dg + 2 * db * db)

    return match


class _Badges(dict):
    """One sample's observed products, indexed by their visibility class."""

    def __init__(self, match, visible, items, answers):
        super().__init__(zip(items, answers))
        self.match = match
        self.visible = visible
        self.members = [[] for _ in visible]
        for item in self:
            self.members[item >> 24].append(item)

    def __missing__(self, item):
        tag = item >> 24
        value = self.match(item) if self.visible[tag] else 0
        self[item] = value
        self.members[tag].append(item)
        return value

    def revise(self, visible):
        old = self.visible
        if old != visible:
            for tag, products in enumerate(self.members):
                if products and visible[tag] != old[tag]:
                    for item in products:
                        del self[item]
                    products.clear()
            self.visible = visible


def special(payload):
    """Answer each page in order. Index prior results only on sample reuse."""
    initial, frames = payload
    settings = dict(initial)
    target = previous_items = previous_visible = cache = None
    pages = []
    for changes, items in frames:
        settings.update(changes)
        if changes or previous_visible is None:
            visible = _visibility(settings)
        else:
            visible = previous_visible
        if settings["sample"] != target:
            target = settings["sample"]
            match = _matcher(target)
            cache = None
            reply = tuple(match(i) if visible[i >> 24] else 0 for i in items)
        elif visible == previous_visible and items == previous_items:
            reply = pages[-1]
        else:
            if cache is None:
                cache = _Badges(match, previous_visible, previous_items, pages[-1])
            cache.revise(visible)
            reply = tuple(map(cache.__getitem__, items))
        pages.append(reply)
        previous_items, previous_visible = items, visible
    return tuple(pages)
