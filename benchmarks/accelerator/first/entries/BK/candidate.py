"""Select direct mapping, local grouping or tracked reuse within one job."""

from collections import defaultdict
from heapq import nlargest


def _tracked(score, key, fields, users):
    def read(name):
        users[name].add(key)
        return fields[name]

    return score(key, read)


def _project(post, raw, saved):
    # The sample consists entirely of required intermediate results.
    if len(raw) < 12:
        return tuple(map(post, raw))
    if len(saved) > max(128, 4 * len(raw)):
        saved.clear()
    sample = raw[::(len(raw) + 31) // 32]
    if 4 * len(set(sample).difference(saved)) > 3 * len(sample):
        return tuple(map(post, raw))
    for value in set(raw).difference(saved):
        saved[value] = post(value)
    return tuple(map(saved.__getitem__, raw))


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    if k * 16 < len(values):
        return tuple(nlargest(k, range(len(values)), key=values.__getitem__))
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial)
    if len(frames) == 1 and len(frames[0][1]) < 16:
        changes, items = frames[0]
        if fields:
            fields.update(changes)
            values = tuple(post(score(x, fields.__getitem__)) for x in items)
        else:
            values = tuple(map(post, map(score, items)))
        return (_rank(values, k) if k else values,)

    answers = []
    previous = prior_keys = prior_values = None
    covered = blind = False
    cache = {}
    projected = {}
    users = defaultdict(set)
    admissions = pause = 0

    for frame, (changes, items) in enumerate(frames):
        same = items == previous
        if same and not changes:
            answers.append(answers[-1])
            continue

        changed = False
        old_size = len(cache)
        lost = {}
        for name, new in changes:
            if fields[name] != new:
                fields[name] = new
                changed = True
                for key in users.pop(name, ()):
                    old = cache.pop(key, None)
                    if old is not None:
                        lost[key] = old

        if same and (not changed or (covered and not blind and lost.keys().isdisjoint(prior_keys))):
            answers.append(answers[-1])
            continue

        n = len(items)
        if 2 * len(lost) > old_size:
            # Back off after a change defeats most tracked entries.
            pause = 3
        if pause or (blind and changed) or admissions > max(128, 4 * n):
            cache.clear()
            users.clear()
            admissions = 0
            covered = blind = False

        keys = prior_keys if same else set(items)
        if same and covered:
            todo = lost.keys() & keys
        else:
            todo = keys.difference(cache) if cache else keys
        group = 4 * len(todo) <= 3 * n
        future = frame + 1 < len(frames)
        if pause:
            keep = False
            pause -= 1
        elif group:
            keep = True
        elif prior_keys and (same or 2 * len(keys & prior_keys) >= len(keys)):
            if not changed and not cache and len(previous) <= 3 * n:
                # Recover a direct result lazily. Without read evidence a
                # watched seed expires on the first effective field change.
                cache.update(zip(previous, prior_values))
                blind = bool(fields)
                admissions += len(cache)
                todo = keys.difference(cache)
                group = 4 * len(todo) <= 3 * n
            keep = group or future
        else:
            keep = False

        grouped = keep or group
        source = tuple(todo) if grouped else items
        if fields and keep and future and not blind:
            raw = tuple(_tracked(score, x, fields, users) for x in source)
        elif fields:
            raw = tuple(score(x, fields.__getitem__) for x in source)
        else:
            raw = tuple(map(score, source))
        values = _project(post, raw, projected)

        safe_rank = False
        if grouped:
            table = cache if keep else {}
            table.update(zip(source, values))
            if keep:
                admissions += len(source)
            if same and covered and 4 * len(source) <= n:
                if all(lost[x] == table[x] for x in source):
                    answers.append(answers[-1])
                    continue
                if k:
                    # Changes strictly below the prior boundary leave the
                    # winners in order. Keep the exact new values for later.
                    floor = prior_values[answers[-1][-1]]
                    safe_rank = all(lost[x] < floor and table[x] < floor for x in source)
            values = tuple(map(table.__getitem__, items))

        if not k:
            answer = values
        elif safe_rank or values == prior_values:
            answer = answers[-1]
        else:
            answer = _rank(values, k)
        answers.append(answer)
        previous, prior_keys, prior_values = items, keys, values
        covered = keep
    return tuple(answers)
