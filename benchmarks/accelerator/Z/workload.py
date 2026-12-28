"""Refresh-cost badges for a local source browser's symbol rows."""

from random import Random


_LOCAL = ("rev", "indexed", "schema", "size", "lo", "hi")


def label():
    return "Source browser index refresh badges"


def score(item, read):
    """Bytes to reread for this file, or -1 if its index is current."""
    suffix = "_" + str(item)
    indexed = read("indexed" + suffix)
    if indexed < 0 or read("schema" + suffix) != read("parser"):
        return read("size" + suffix)
    revision = read("rev" + suffix)
    if revision == indexed:
        return -1
    size = read("size" + suffix)
    if revision != indexed + 1:
        return size
    radius = read("radius")
    left = max(0, read("lo" + suffix) - radius)
    right = min(size, read("hi" + suffix) + radius)
    return right - left


def post(value):
    """Display class for a current, small, medium, large or very large job."""
    if value < 0:
        return 0
    if value <= 4096:
        return 1
    if value <= 65536:
        return 2
    if value <= 262144:
        return 3
    return 4


def special(payload):
    initial, frames = payload
    data = dict(initial)
    parser, radius = data["parser"], data["radius"]
    n = (len(initial) - 2) // len(_LOCAL)
    records = []
    targets = {}
    for i in range(n):
        suffix = "_" + str(i)
        record = []
        for column, field in enumerate(_LOCAL):
            name = field + suffix
            record.append(data[name])
            targets[name] = (i, column)
        records.append(record)

    all_dirty = b"\x01" * n
    dirty = bytearray(all_dirty)
    badges = bytearray(256)
    prior_items, codes, reply = (), b"", ()
    answers = []
    for changes, items in frames:
        for name, value in changes:
            if name == "parser":
                if value != parser:
                    parser = value
                    dirty[:] = all_dirty
            elif name == "radius":
                if value != radius:
                    radius = value
                    dirty[:] = all_dirty
            else:
                i, column = targets[name]
                record = records[i]
                if record[column] != value:
                    record[column] = value
                    dirty[i] = 1

        rebuild = items != prior_items
        if rebuild:
            codes = bytes(items)
        # Leave invisible files dirty until they actually appear.
        for i, pending in enumerate(dirty):
            if not pending or i not in codes:
                continue
            revision, indexed, schema, size, lo, hi = records[i]
            if indexed < 0 or schema != parser:
                count = size
            elif revision == indexed:
                count = -1
            elif revision == indexed + 1:
                count = min(size, hi + radius) - max(0, lo - radius)
            else:
                count = size
            badge = post(count)
            if badge != badges[i]:
                badges[i] = badge
                rebuild = True
            dirty[i] = 0

        if rebuild:
            # Every complete symbol view is a gather from the file badges.
            reply = tuple(codes.translate(badges))
        answers.append(reply)
        prior_items = items
    return tuple(answers)


def _draw(rng, limit):
    return int(rng.random() * limit)


def _size(rng):
    limit = (12000, 64000, 180000, 480000)[_draw(rng, 4)]
    return 512 + _draw(rng, limit)


def _metadata(rng):
    data = {"parser": 3, "radius": 1024}
    for i in range(20):
        rev = 10 + _draw(rng, 90)
        lag = _draw(rng, 10)
        indexed = rev if lag < 6 else rev - 1 if lag < 9 else -1
        schema = 2 if _draw(rng, 10) == 0 else 3
        size = _size(rng)
        lo = _draw(rng, size)
        hi = min(size, lo + _draw(rng, 3000))
        for field, value in zip(_LOCAL, (rev, indexed, schema, size, lo, hi)):
            data[field + "_" + str(i)] = value
    return data


def _edit(rng, data, change, i, replace=False):
    suffix = "_" + str(i)
    change["rev" + suffix] = data["rev" + suffix] + 1
    if replace:
        size = _size(rng)
        lo, hi = 0, size
    else:
        old = data["size" + suffix]
        lo = _draw(rng, old + 1)
        removed = _draw(rng, min(256, old - lo) + 1)
        inserted = 1 + _draw(rng, 512)
        size = old + inserted - removed
        hi = lo + inserted
    change["size" + suffix] = size
    change["lo" + suffix] = lo
    change["hi" + suffix] = hi


def _finish(data, change, i):
    suffix = "_" + str(i)
    change["indexed" + suffix] = data["rev" + suffix]
    change["schema" + suffix] = data["parser"]


def _panel(rng, start, files, low, spread):
    rows = []
    for i in range(start, start + files):
        rows.extend([i] * (low + _draw(rng, spread)))
    return rows


def _ordinary(rng):
    data = _metadata(rng)
    initial = tuple(data.items())
    frames = []
    for other in (5, 10, 15):
        main = _panel(rng, 0, 5, 20, 16)
        active = _draw(rng, 5)
        for step in range(12):
            change = {}
            if step in (1, 5, 10):
                _edit(rng, data, change, active)
            elif step == 2:
                _finish(data, change, other + _draw(rng, 5))
            elif step in (3, 9, 11):
                _finish(data, change, active)
            elif step == 6:
                # A rebuild opens a different package in the results pane.
                side = _panel(rng, other, 5, 32, 23)
                for i in range(other, other + 5):
                    _edit(rng, data, change, i, replace=True)
            elif step in (7, 8):
                for i in range(other + step - 7, other + 5, 2):
                    _finish(data, change, i)
            data.update(change)
            rows = side if step in (6, 7) else main
            frames.append((tuple(change.items()), tuple(rows)))
    return initial, tuple(frames)


def _adverse(rng):
    data = _metadata(rng)
    initial = tuple(data.items())
    frames = []
    for step in range(32):
        change = {}
        if step in (8, 22):
            change["parser"] = data["parser"] + 1
        if step in (4, 14, 24):
            change["radius"] = (4096, 512, 2048)[step // 10]
        for i in range(20):
            event = _draw(rng, 10)
            if event < 5:
                _edit(rng, data, change, i, replace=event < 3)
            elif event < 9:
                # Completed work used the parser installed before this refresh.
                _finish(data, change, i)
        data.update(change)
        rows = _panel(rng, 0, 20, 6, 5)
        for j in range(len(rows) - 1, 0, -1):
            dest = _draw(rng, j + 1)
            rows[j], rows[dest] = rows[dest], rows[j]
        frames.append((tuple(change.items()), tuple(rows)))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _ordinary(rng), "adverse": _adverse(rng)}
