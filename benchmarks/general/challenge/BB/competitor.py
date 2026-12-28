"""Eager group patches and an immutable full preview for prefix requests."""

from collections import defaultdict


def _title(text, width):
    if len(text) > width:
        return text[:width - 3] + "..."
    return text


def competitor(payload):
    name, records, requests = payload
    if name == "pack":
        apply = divmod
    elif name == "count":
        apply = bytes.count
    elif name == "title":
        apply = _title
    else:
        raise ValueError(name)

    # Build the index only on the first substantial preview.
    size = len(records)
    small = size // 8
    active = None
    answers = []
    for settings, n in requests:
        if not n:
            answers.append(())
            continue
        if settings == active:
            answers.append(snapshot[:n])
            continue
        if n < small:
            answers.append(tuple([apply(x, settings[g]) for g, x in records[:n]]))
            continue
        if active is None:
            index = defaultdict(list)
            for i, (g, x) in enumerate(records):
                index[g].append((i, x))
            groups = [(g, rows, {}) for g, rows in index.items()]
            view = [None] * size
            pending = [(rows, memo, settings[g]) for g, rows, memo in groups]
        else:
            pending = [(rows, memo, settings[g]) for g, rows, memo in groups
                       if settings[g] != active[g]]
            if not pending:
                answers.append(snapshot[:n])
                continue
            if len(pending) == len(groups) and all(t not in m for _, m, t in pending):
                answers.append(tuple([apply(x, settings[g]) for g, x in records[:n]]))
                continue

        for rows, memo, setting in pending:
            patch = memo.get(setting)
            if patch is None:
                patch = [(i, apply(x, setting)) for i, x in rows]
                if len(memo) == 16:
                    memo.clear()
                memo[setting] = patch
            for i, value in patch:
                view[i] = value
        active = settings
        snapshot = tuple(view)
        answers.append(snapshot[:n])
    return tuple(answers)
