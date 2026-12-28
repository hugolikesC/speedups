"""Lazy field subscriptions with a cutoff test for stable rankings."""

from collections import defaultdict
from operator import itemgetter


def _overlap(frames, index, items):
    # Probe a few actual keys before paying for subscriptions on a cold job.
    if index + 1 == len(frames) or not items:
        return False
    changes, upcoming = frames[index + 1]
    if not upcoming or (not changes and upcoming == items):
        return False
    quarter = len(upcoming) // 4
    return upcoming[quarter] in items and upcoming[-1 - quarter] in items


def _gather(items, memo):
    if len(items) == 1:
        return (memo[items[0]],)
    return itemgetter(*items)(memo)


def _local(score, post, fields, items):
    # A broad field change still permits deduplication within this batch.
    packed = len(items) >= 16 and len(set(items[:16])) <= 12
    keys = tuple(set(items)) if packed else items
    if fields:
        values = tuple(post(score(x, fields.__getitem__)) for x in keys)
    else:
        values = tuple(map(post, map(score, keys)))
    if packed:
        return _gather(items, dict(zip(keys, values)))
    return values


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial) if initial else None
    if len(frames) == 1:
        changes, items = frames[0]
        if changes:
            fields.update(changes)
        values = _local(score, post, fields, items)
        return (_rank(values, k) if k else values,)

    readers = defaultdict(set) if initial else {}
    memo = {}
    live = previous = broad = None
    replies = []

    def tracked(item):
        def read(name):
            readers[name].add(item)
            return fields[name]
        return score(item, read)

    for index, (changes, items) in enumerate(frames):
        changed = bypass = False
        invalid = None
        for name, value in changes:
            if fields[name] == value:
                continue
            fields[name] = value
            changed = True
            if name == broad:
                bypass = True
            bucket = readers.pop(name, None)
            if bucket:
                if len(bucket) * 2 >= len(memo):
                    # Repeated edits to a high-fanout field make tracking costly.
                    broad, bypass = name, True
                elif invalid is None:
                    invalid = bucket
                else:
                    invalid.update(bucket)

        same = items == previous
        if same and (not changed or (live is not None and not invalid and not bypass)):
            replies.append(replies[-1])
            continue
        previous = items
        if bypass or not items or len(memo) > 4 * len(items):
            memo.clear()
            readers.clear()
            live = invalid = None

        if same and live is not None:
            # Only changed keys in the current frame can affect this reply.
            keep = True
            for item in invalid:
                if item not in live:
                    memo.pop(item, None)
                    continue
                old = memo[item]
                new = memo[item] = post(tracked(item))
                if old != new and (not k or old >= cutoff or new >= cutoff):
                    keep = False
            if keep:
                replies.append(replies[-1])
                continue
            values = _gather(items, memo)
        else:
            if invalid:
                for item in invalid:
                    memo.pop(item, None)
            if live is not None:
                # Forget a cold working set and reconsider the next batch.
                if items[0] not in memo and items[len(items) // 2] not in memo:
                    memo.clear()
                    readers.clear()
                    live = None

            if live is not None or (not bypass and _overlap(frames, index, items)):
                live = set(items)
                missing = live.difference(memo) if memo else live
                if fields:
                    for item in missing:
                        memo[item] = post(tracked(item))
                else:
                    for item in missing:
                        memo[item] = post(score(item))
                values = _gather(items, memo)
            else:
                values = _local(score, post, fields, items)

        if k:
            reply = _rank(values, k)
            cutoff = values[reply[-1]]
            replies.append(reply)
        else:
            replies.append(values)
    return tuple(replies)
