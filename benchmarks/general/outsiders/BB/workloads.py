"""Locate queued thumbnails on responsive, album-specific contact sheets."""

from random import Random


def label():
    return (
        "Locate pending thumbnails in album order as the window resizes",
        "Locate scattered favorites from many albums in review order",
    )


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(n * draw())

    def job(groups, queue):
        # Cell pitch includes the gap between neighboring thumbnails.
        pitch = tuple((88, 104, 128, 152, 184)[pick(5)] for _ in range(groups))
        width = 800 + pick(600)
        requests = []
        for page in range(1, 9):
            loaded = min(48 * page, len(queue))
            target = 704 + pick(833)
            steps = 5 + pick(4)
            for tick in range(1, steps + 1):
                pane = width + (target - width) * tick // steps
                columns = tuple(pane // cell for cell in pitch)
                requests.append((columns, loaded))
            width = target
        return "pack", tuple(queue), tuple(requests)

    albums = 8 + pick(3)
    pending = []
    for album in range(albums):
        # Slot zero is the album cover. Omit previously reviewed images.
        for slot in range(1, 23 + pick(15)):
            if pick(12):
                pending.append((album, slot))
    ordinary = job(albums, pending)

    albums = 28 + pick(9)
    favorites = []
    for album in range(albums):
        slots = list(range(1, 151 + pick(351)))
        for _ in range(4 + pick(5)):
            favorites.append((album, slots.pop(pick(len(slots)))))
    for i in range(len(favorites) - 1, 0, -1):
        j = pick(i + 1)
        favorites[i], favorites[j] = favorites[j], favorites[i]
    adverse = job(albums, favorites)
    return {"ordinary": ordinary, "adverse": adverse}


def _plain(operation, records, requests):
    if operation == "pack":
        apply = divmod
    elif operation == "count":
        apply = bytes.count
    elif operation == "title":
        def apply(value, width):
            return value if len(value) <= width else value[:width - 3] + "..."
    else:
        raise ValueError(operation)
    return tuple(tuple([apply(value, settings[g]) for g, value in records[:n]])
                 for settings, n in requests)


def special(payload):
    """Reuse consecutive coordinate ranges even across different albums."""
    operation, records, requests = payload
    if operation != "pack":
        return _plain(operation, records, requests)

    # Identify consecutive slots. Stop if the mean run cannot reach four.
    starts = []
    for i, (group, slot) in enumerate(records):
        if i == 0 or group != previous or slot != following:
            starts.append(i)
            if 4 * len(starts) > len(records):
                return _plain(operation, records, requests)
        previous, following = group, slot + 1

    ends = starts[1:] + [len(records)]
    runs = [(i, end, *records[i]) for i, end in zip(starts, ends)]
    templates = {}
    replies = []
    for columns, n in requests:
        out = []
        for i, end, group, first in runs:
            if i >= n:
                break
            take = min(n, end) - i
            width = columns[group]
            key = first, width
            coords = templates.get(key)
            if coords is None:
                coords = templates[key] = []
            known = len(coords)
            if known < take:
                coords.extend(divmod(x, width) for x in range(first + known, first + take))
            out.extend(coords if known <= take else coords[:take])
        replies.append(tuple(out))
    return tuple(replies)
