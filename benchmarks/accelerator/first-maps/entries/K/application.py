"""Turn printable lighting inventory labels into console names."""


def label():
    return "Studio fixture labels to lighting console names"


def unique(seed, n):
    zones = ("Front", "Rear", "Left", "Right")
    fixtures = ("Spot", "Wash", "Beam", "Strip", "Flood", "Panel", "Strobe", "PAR")
    areas, kinds = len(zones), len(fixtures)
    start, zone = divmod(seed - 1, areas)
    serial, kind = divmod(start, kinds)
    return tuple(
        f"{zones[(zone + i // kinds) % areas]} {fixtures[(kind + i) % kinds]} {serial + i + 1:08d}"
        for i in range(n)
    )


def convert(item):
    return item.upper().replace(" ", "_")


def fast(items):
    if not items:
        return ()
    first = items[0]
    if first == items[-1] and items.count(first) == len(items):
        return (convert(first),) * len(items)

    # Only pay for a full index when a short sample shows substantial reuse.
    group = len(items) >= 64 and len(set(items[:16])) <= 8
    labels = dict.fromkeys(items) if group else items
    names = "\n".join(labels).upper().replace(" ", "_").split("\n")
    if group:
        lookup = dict(zip(labels, names))
        return tuple(map(lookup.get, items))
    return tuple(names)
