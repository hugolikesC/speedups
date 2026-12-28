"""Gather projected answers by integer key, evaluating only on missing keys."""

from collections import defaultdict
from operator import itemgetter


class _Answers(dict):
    __slots__ = ("first", "post")

    def __init__(self, first, post):
        self.first = first
        self.post = post

    def __missing__(self, key):
        result = self.post(self.first(key))
        self[key] = result
        return result


def _cold(items, table):
    # Probe at most 64 positions, counting one miss per absent sample key.
    n = len(items)
    if n <= 64:
        sample = items
    else:
        step = (n + 31) // 32
        sample = items[:16] + items[16:-16:step] + items[-16:]
    distinct = set(sample)
    reuse = len(sample) - len(distinct)
    if table:
        reuse += sum(map(table.__contains__, distinct))
    return 8 * reuse < len(sample)


def _top(values, k):
    if k == 1:
        return (values.index(max(values)),)
    n = len(values)
    if n >= 64:
        peak = max(values)
        count = values.count(peak)
        if count == n:
            return tuple(range(k))
        if count >= k:
            # Every winner has this value. The searches never overlap.
            answer = []
            start = 0
            for _ in range(k):
                pos = values.index(peak, start)
                answer.append(pos)
                start = pos + 1
            return tuple(answer)
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if initial:
        fields = dict(initial)

        def plain(item):
            return score(item, fields.__getitem__)
    else:
        plain = score

    if len(frames) == 1:
        changes, items = frames[0]
        if changes:
            fields.update(changes)
        if len(items) < 8 or _cold(items, None):
            values = tuple(map(post, map(plain, items)))
        else:
            values = itemgetter(*items)(_Answers(plain, post))
        return (_top(values, k) if k else values,)

    if initial:
        users = defaultdict(set)

        def watched(item):
            def read(name):
                users[name].add(item)
                return fields[name]
            return score(item, read)

        table = _Answers(watched, post)
    else:
        table = _Answers(score, post)

    answers = []
    previous = previous_values = None
    probe = direct = False
    for changes, items in frames:
        invalid = False
        for field, value in changes:
            if fields[field] != value:
                fields[field] = value
                # A direct reply has no dependency record. A tracked one
                # can survive changes to fields without subscribers.
                gone = users.pop(field, ())
                if direct or gone:
                    invalid = True
                for key in gone:
                    table.pop(key, None)

        if not invalid and previous == items:
            answers.append(answers[-1])
            continue
        previous = items
        n = len(items)
        # After a miss-heavy gather, test whether the next one is worthwhile.
        direct = probe and n >= 8 and _cold(items, table)
        if direct:
            values = tuple(map(post, map(plain, items)))
        else:
            before = len(table)
            if n >= 2:
                values = itemgetter(*items)(table)
            elif n:
                values = (table[items[0]],)
            else:
                values = ()
            probe = 2 * (len(table) - before) > n

        if not k:
            answers.append(values)
        elif previous_values == values:
            answers.append(answers[-1])
        else:
            answers.append(_top(values, k))
            previous_values = values
    return tuple(answers)
