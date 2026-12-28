"""Name scanned leaves from a library's packed periodical identifiers."""


def label():
    return "Library scan filenames for bound periodicals"


def unique(seed, n):
    # A contiguous scan queue in a cyclic synthetic catalogue.
    population = 900 * 100 * 52 * 256
    start = (seed * 1_000_003) % population
    items = []
    for offset in range(n):
        issue_id, leaf = divmod((start + offset) % population, 256)
        volume_id, issue = divmod(issue_id, 52)
        title, volume = divmod(volume_id, 100)
        item = ((title + 1) * 1_000_000_000 + (volume + 1) * 1_000_000
                + (issue + 1) * 1_000 + leaf + 1)
        items.append(item)
    return tuple(items)


def convert(item):
    issue_id, leaf = divmod(item, 1000)
    volume_id, issue = divmod(issue_id, 1000)
    title, volume = divmod(volume_id, 1000)
    return f"{title:03d}_{volume:03d}_{issue:03d}_{leaf:03d}.tif"


def fast(items):
    names = dict.fromkeys(items) if len(items) >= 16 else None
    # Only the inclusive upper endpoint has a four-digit title number.
    render = convert if 10**12 in (names or items) else "{:015_d}.tif".format
    if names is None or 4 * len(names) > 3 * len(items):
        return tuple(map(render, items))
    if len(names) == 1:
        return (render(items[0]),) * len(items)

    # Replace only the values of the local dictionary. Its keys stay fixed.
    names.update(zip(names, map(render, names)))
    return tuple(map(names.__getitem__, items))
