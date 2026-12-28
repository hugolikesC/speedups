"""Use observed repetition to promote short-lived lookup tables."""

from collections import defaultdict
from heapq import nlargest
from itertools import chain, islice


class _Memo(dict):
    __slots__ = ("compute",)

    def __missing__(self, key):
        value = self.compute(key)
        self[key] = value
        return value


def _dense(xs):
    probe = xs[::(len(xs) + 63) // 64]
    return 4 * len(set(probe)) <= 3 * len(probe)


def _overlap(xs, prior):
    first, last = xs[0] in prior, xs[-1] in prior
    return first if first == last else xs[len(xs) // 2] in prior


def _rank(values, k):
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if 24 * k < n:
        best = max(values)
        if values.count(best) >= k:
            winners = []
            pos = -1
            for _ in range(k):
                pos = values.index(best, pos + 1)
                winners.append(pos)
            return tuple(winners)
        return tuple(nlargest(k, range(n), key=values.__getitem__))
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial) if initial else None
    finish = post
    exact = False
    saved = index = readers = previous = group = None
    replies = []

    for number, (changes, items) in enumerate(frames):
        lost = {} if changes and readers is not None else None
        for name, value in changes:
            if fields[name] == value:
                continue
            fields[name] = value
            if readers is None:
                index = previous = None
            else:
                for key in readers.pop(name, ()):
                    old = index.pop(key, None)
                    if old is not None:
                        lost[key] = old

        same = items == previous
        if same and not lost:
            replies.append(replies[-1])
            continue
        if not items:
            previous = None
            replies.append(())
            continue
        if k and items[0] == items[-1] and items.count(items[0]) == len(items):
            previous = None
            replies.append(tuple(range(k)))
            continue
        if same and lost and exact:
            # Every missing key is requested. Refill until a change matters.
            for key, old in lost.items():
                new = index[key]
                if old != new and (not k or old >= cutoff or new >= cutoff):
                    break
            else:
                replies.append(replies[-1])
                continue

        before = len(saved) if saved is not None else 0
        if index is not None and not same and not _overlap(items, index):
            index = readers = previous = None
        if (index is None and previous and (group or len(previous) <= 4 * len(items))
                and _overlap(items, group or previous)):
            # Keep the paid-for grouping, or promote the last ordered results.
            index = group or _Memo(zip(previous, values))
            if fields is None:
                index.compute = lambda x: finish(score(x))
            else:
                index.compute = lambda x: finish(score(x, fields.__getitem__))

        if index is not None:
            if not same:
                exact = False
            values = tuple(map(index.__getitem__, items))
        else:
            track = False
            if fields and number + 1 < len(frames):
                edits, upcoming = frames[number + 1]
                track = 0 < 2 * len(edits) <= len(fields) and _overlap(items, upcoming)

            if track:
                # Track actual reads when the next request suggests reuse.
                readers = defaultdict(set)

                def observe(key):
                    def read(name):
                        readers[name].add(key)
                        return fields[name]
                    return score(key, read)

                exact = True
                group = index = _Memo.fromkeys(items)
                index.compute = lambda x: finish(observe(x))
                keys = group
                raw = map(observe, keys)
            else:
                group = _Memo.fromkeys(items) if len(items) >= 8 and _dense(items) else None
                keys = group if group else items
                if fields is None:
                    raw = map(score, keys)
                else:
                    raw = (score(x, fields.__getitem__) for x in keys)

            # Put the observed prefix back in front of the untouched iterator.
            if saved is None and len(keys) >= 48:
                probe = tuple(islice(raw, 64))
                raw = chain(probe, raw)
                if _dense(probe):
                    saved = _Memo()
                    saved.compute = post
                    finish = saved.__getitem__
            if group:
                group.update(zip(group, map(finish, raw)))
                values = tuple(map(group.__getitem__, items))
            else:
                values = tuple(map(finish, raw))

        if saved is not None and 4 * (len(saved) - before) > 3 * len(items):
            finish, saved = post, None
        if k:
            answer = _rank(values, k)
            cutoff = values[answer[-1]]
        else:
            answer = values
        previous = items
        replies.append(answer)

    return tuple(replies)
