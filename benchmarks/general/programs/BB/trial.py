"""Share a decision and a growing result prefix across interleaved records."""

from bisect import bisect_left
from random import Random


def label():
    return (
        "Warehouse pick lists with changing carton sizes by supplier",
        "Factory logs with a selected event code per machine family",
        "Catalog previews with changing title widths by section",
        "Factory diagnostics scanning new event codes in every family",
    )


def _shorten(text, width):
    return text if len(text) <= width else text[:width - 3] + "..."


def _operation(name):
    if name == "pack":
        return divmod
    if name == "count":
        return bytes.count
    if name == "title":
        return _shorten
    raise ValueError(name)


def direct(payload):
    name, records, requests = payload
    evaluate = _operation(name)
    replies = []
    for settings, n in requests:
        replies.append(tuple([evaluate(value, settings[g]) for g, value in records[:n]]))
    return tuple(replies)


def strong(payload):
    """Memoize only requested (record, setting) pairs."""
    name, records, requests = payload
    evaluate = _operation(name)
    indexed = [(g, value, {}) for g, value in records]
    replies = []
    for settings, n in requests:
        out = []
        for g, value, cache in indexed[:n]:
            tag = settings[g]
            result = cache.get(tag)
            if result is None:
                result = evaluate(value, tag)
                cache[tag] = result
            out.append(result)
        replies.append(tuple(out))
    return tuple(replies)


def optimized(payload):
    """Keep one active prefix and lazy alternative prefixes per group."""
    name, records, requests = payload
    evaluate = _operation(name)
    by_group = {}
    for i, (g, _) in enumerate(records):
        if g not in by_group:
            by_group[g] = []
        by_group[g].append(i)

    # First occurrence order lets small requests stop at the first absent group.
    groups = [(g, pos, {}, [None, 0]) for g, pos in by_group.items()]
    view = [None] * len(records)
    replies = []
    skipped = None
    for settings, n in requests:
        if not n:
            replies.append(())
            continue
        # A fully novel profile has no reusable cells. Serve it once without
        # replacing the active view, but admit it on a consecutive repeat.
        if (replies and settings != skipped and
                all(settings[g] not in versions for g, _, versions, _ in groups)):
            replies.append(tuple([evaluate(value, settings[g])
                                  for g, value in records[:n]]))
            skipped = settings
            continue
        skipped = None
        for g, pos, versions, live in groups:
            if pos[0] >= n:
                break
            tag = settings[g]
            start = live[1] if live[0] == tag else 0
            if start == len(pos) or pos[start] >= n:
                continue

            end = bisect_left(pos, n, start)
            values = versions.get(tag)
            if values is None:
                values = []
                versions[tag] = values
            known = len(values)
            for j in range(start, min(known, end)):
                view[pos[j]] = values[j]
            for j in range(known, end):
                i = pos[j]
                result = evaluate(records[i][1], tag)
                values.append(result)
                view[i] = result
            live[0], live[1] = tag, end
        replies.append(tuple(view[:n]))
    return tuple(replies)


def _pick_requests(draw, options, size):
    state = [choices[0] for choices in options]
    requests = []
    for step in range(64):
        if step and step % 6:
            g = int(draw() * len(options))
            choices = options[g]
            index = (choices.index(state[g]) + 1 + int(draw() * (len(choices) - 1)))
            state[g] = choices[index % len(choices)]
        n = size // 5 + int((size - size // 5 + 1) * draw())
        requests.append((tuple(state), n))
    return tuple(requests)


def _picking(draw):
    groups = 10
    rows = tuple((int(draw() * groups), 1 + int(draw() * 8000))
                 for _ in range(280))
    choices = tuple((6, 12, 24) if g % 2 else (8, 16, 32) for g in range(groups))
    return "pack", rows, _pick_requests(draw, choices, len(rows))


def _events(draw, scan):
    groups = 8
    size = 176 if scan else 240
    codes = 64 if scan else 8
    rows = tuple((int(draw() * groups), bytes(int(draw() * codes) for _ in range(48)))
                 for _ in range(size))
    if scan:
        starts = tuple(int(draw() * codes) for _ in range(groups))
        requests = tuple((tuple((s + j) % codes for s in starts),
                          size - int(draw() * 40)) for j in range(32))
    else:
        # Edit the monitored event for one family, then expand the visible log.
        filters = list(range(groups))
        polls = []
        for _ in range(20):
            g = int(draw() * groups)
            filters[g] = (filters[g] + 1 + int(draw() * 3)) % codes
            for n in (60, 120, size):
                polls.append((tuple(filters), n))
        requests = tuple(polls)
    return "count", rows, requests


def _catalog(draw):
    groups = 9
    words = ("oak", "linden", "silver", "handmade", "walnut", "desk", "lamp",
             "glass", "recycled", "green", "large", "linen", "ceramic", "white")
    rows = []
    for _ in range(224):
        g = int(draw() * groups)
        text = " ".join(words[int(draw() * len(words))]
                        for _ in range(3 + int(draw() * 7)))
        rows.append((g, text))
    widths = [24] * groups
    previews = []
    for _ in range(14):
        g = int(draw() * groups)
        n = 32 + int(draw() * 128)
        for width in (16, 32, 48):
            widths[g] = width
            previews.append((tuple(widths), n))
        widths[g] = (16, 24, 32, 48)[int(draw() * 4)]
        previews.append((tuple(widths), len(rows)))
    return "title", tuple(rows), tuple(previews)


def cases(seed):
    draw = Random(seed).random
    return {
        "first": _picking(draw),
        "second": _events(draw, False),
        "third": _catalog(draw),
        "adverse": _events(draw, True),
    }
