"""Bound dependency tracking to stretches with apparent input reuse."""

from collections import defaultdict


def _repeats(values):
    return len(values) >= 16 and len(set(values[:16])) < 16


def _worth_tracking(items, fields, following):
    edits, upcoming = following
    if not items or not upcoming or len(edits) * 2 > len(fields):
        return False
    if items == upcoming:
        # No index is needed to replay an unchanged request.
        return any(fields[name] != value for name, value in edits)
    return items[0] in upcoming and items[len(items) // 2] in upcoming


def _tracked(score, key, fields, users):
    def read(name):
        users[name].add(key)
        return fields[name]

    return score(key, read)


def _project(post, raw, memo):
    if _repeats(raw) or (memo and raw and raw[0] in memo and raw[-1] in memo):
        for value in dict.fromkeys(raw):
            if value not in memo:
                memo[value] = post(value)
        return map(memo.__getitem__, raw)
    return map(post, raw)


def _patch(cache, updates, cutoff):
    # No position index. Ties with the cutoff conservatively force a rerank.
    unchanged = True
    for key, new in updates:
        old = cache[key]
        if old != new:
            cache[key] = new
            if cutoff is None or old >= cutoff or new >= cutoff:
                unchanged = False
    return unchanged


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial)
    replies = []
    previous = last_scores = cache = users = None
    memo = {}

    for t, (changes, items) in enumerate(frames):
        same = items == previous
        if same and not changes:
            replies.append(replies[-1])
            continue

        patch = None
        if changes and users is None:
            if same and all(fields[name] == value for name, value in changes):
                replies.append(replies[-1])
                continue
            cache = None  # Discard results lacking read traces before a write.
            fields.update(changes)
        elif changes:
            # Tear off a bucket on the first real change to its field. A
            # retired read path may still cause a harmless extra cache miss.
            dirty = set()
            for name, value in changes:
                if fields[name] != value:
                    fields[name] = value
                    dirty.update(users.pop(name, ()))
            if same:
                patch = dirty.intersection(active)
                dirty.difference_update(patch)
            for key in dirty:
                cache.pop(key, None)
            if same and not patch:
                replies.append(replies[-1])
                continue

        keep = t + 1 < len(frames) and _worth_tracking(items, fields, frames[t + 1])
        if cache is None and not keep and not _repeats(items):
            # No source index, including on single-use batches.
            if len(items) < 16 and not memo:
                if fields:
                    values = tuple([post(score(x, fields.__getitem__)) for x in items])
                else:
                    values = tuple(map(post, map(score, items)))
            else:
                if fields:
                    raw = [score(x, fields.__getitem__) for x in items]
                else:
                    raw = list(map(score, items))
                values = tuple(_project(post, raw, memo))
        else:
            if cache is None:
                cache = {}
                if keep and frames[t + 1][0]:
                    users = defaultdict(set)
                active = missing = set(items)
            elif patch:
                missing = patch
            else:
                active = set(items)
                # Probe only this request, even when the cache has grown.
                missing = [x for x in active if x not in cache]

            if missing:
                missing = tuple(missing)
                if not fields:
                    raw = list(map(score, missing))
                elif keep and users is not None:
                    raw = [_tracked(score, x, fields, users) for x in missing]
                else:
                    raw = [score(x, fields.__getitem__) for x in missing]
                updates = zip(missing, _project(post, raw, memo))
                if patch:
                    # Skipped changes below the cutoff leave its score valid.
                    cutoff = last_scores[replies[-1][-1]] if k else None
                    if _patch(cache, updates, cutoff):
                        if not keep:
                            cache = users = None
                        replies.append(replies[-1])
                        continue
                else:
                    cache.update(updates)
            values = tuple(map(cache.__getitem__, items))
            if not keep:
                cache = users = None

        if not k:
            replies.append(values)
        elif values == last_scores:
            replies.append(replies[-1])
        else:
            replies.append(_rank(values, k))
            last_scores = values
        previous = items
    return tuple(replies)
