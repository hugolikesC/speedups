"""Project each row across a batch of requested prefixes, then transpose."""

from itertools import repeat
from operator import itemgetter


def _title(text, width):
    return text if len(text) <= width else text[:width - 3] + "..."


def _plan(group, profiles, count):
    # Profiles run longest first. A tag's first encounter is its last
    # required endpoint. Equal tags share one slot in the local result.
    slots = {}
    tags = []
    ends = []
    take = []
    for settings, n in profiles:
        tag = settings[group]
        if tag not in slots:
            slots[tag] = len(tags)
            tags.append(tag)
            ends.append(n)
        take.append(slots[tag])
    # The histogram loop executes in Python, unlike a native byte scan.
    # Reserve it for high fan-out even on long logs.
    by_code = itemgetter(*(tags[i] for i in take)) if count and len(tags) >= 16 else None
    gather = itemgetter(*take) if len(tags) < len(profiles) else None
    return tags, ends, len(tags), gather, by_code


def _rectangle(records, start, stop, profiles, evaluate):
    """Return one tuple per profile. Only the visible prefix is meaningful."""
    width = len(profiles)
    if width == 1:
        settings = profiles[0][0]
        return (tuple([evaluate(value, settings[g]) for g, value in records[start:stop]]),)

    plans = {}
    columns = []
    for i in range(start, stop):
        group, value = records[i]
        plan = plans.get(group)
        if plan is None:
            plan = plans[group] = _plan(group, profiles, evaluate is bytes.count)
        tags, ends, capacity, gather, by_code = plan
        while ends[-1] <= i:
            ends.pop()
            tags.pop()
        size = len(tags)
        if size == 1:
            # The invisible suffix consumes no extra evaluations or storage.
            columns.append(repeat(evaluate(value, tags[0]), width))
        elif by_code is not None and size >= 16 and (size - 1) * len(value) >= 256:
            # Replace many scans with a single exact byte histogram.
            bins = [0] * 256
            for byte in value:
                bins[byte] += 1
            columns.append(by_code(bins))
        else:
            local = [evaluate(value, tag) for tag in tags]
            if size < capacity:
                local.extend(repeat(None, capacity - size))
            columns.append(local if gather is None else gather(tuple(local)))
    return zip(*columns)


def _snapshots(records, profiles, evaluate):
    size = profiles[0][1]
    width = len(profiles)
    if width * size <= 2 * sum(n for _, n in profiles):
        rows = _rectangle(records, 0, size, profiles, evaluate)
        return {settings: row[:n] for (settings, n), row in zip(profiles, rows)}

    # Skewed lengths. Process horizontal bands. At least half of the
    # remaining profiles see each band in full, then at least half finish.
    output = [[] for _ in profiles]
    start = 0
    while width:
        stop = profiles[width // 2][1]
        rows = _rectangle(records, start, stop, profiles[:width], evaluate)
        for j, row in enumerate(rows):
            output[j].extend(row[:profiles[j][1] - start])
        start = stop
        while width and profiles[width - 1][1] <= stop:
            width -= 1
    return {settings: tuple(row) for (settings, _), row in zip(profiles, output)}


def _compact(records, jobs, limit):
    # Wide control panels may contain many unrelated settings. Use a
    # dense numbering for only the groups in the longest visible prefix.
    ids = {}
    rows = [(ids.setdefault(g, len(ids)), value) for g, value in records[:limit]]
    if len(ids) == 1:
        g = next(iter(ids))
        return rows, [((settings[g],), n) if n else ((), 0) for settings, n in jobs]
    take = itemgetter(*ids)
    return rows, [(take(settings), n) if n else ((), 0) for settings, n in jobs]


def improved(payload):
    name, records, requests = payload
    if name == "pack":
        evaluate = divmod
    elif name == "count":
        evaluate = bytes.count
    elif name == "title":
        evaluate = _title
    else:
        raise ValueError(name)

    # A single evaluation of the longest demand for an entire profile
    # also supplies all shorter requests for that same profile.
    size = len(records)
    jobs = [(settings, slice(n).indices(size)[1]) for settings, n in requests]
    limit = max((n for _, n in jobs), default=0)
    if not limit:
        return ((),) * len(jobs)
    if any(n and len(settings) > limit for settings, n in jobs):
        records, jobs = _compact(records, jobs, limit)
    longest = {}
    for settings, n in jobs:
        if n and n > longest.get(settings, 0):
            longest[settings] = n
    profiles = sorted(longest.items(), key=itemgetter(1), reverse=True)
    snapshots = _snapshots(records, profiles, evaluate)
    return tuple(snapshots[settings][:n] if n else () for settings, n in jobs)
