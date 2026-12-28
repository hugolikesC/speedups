"""One-job mapping with lazy reuse and a checked score floor for narrow ranks."""

from itertools import chain, compress, islice, repeat
from operator import gt


class _Memo(dict):
    def __init__(self, compute):
        self.compute = compute

    def __missing__(self, key):
        self[key] = result = self.compute(key)
        return result


def _top(values, k, floor):
    if k == 1:
        return (values.index(max(values)),), None
    n = len(values)
    if n < 128 or n < 16 * k:
        order = sorted(range(n), key=values.__getitem__, reverse=True)
        return tuple(order[:k]), None

    if floor is None:
        # Roughly sqrt(n*k) scores. The sample itself witnesses k positions
        # at or above its kth score, regardless of the input distribution.
        stride = 1 << (((n // k).bit_length() - 1) // 2)
        floor = sorted(values[::stride], reverse=True)[k - 1]
    order = list(compress(range(n), map(gt, values, repeat(floor))))
    if len(order) < k:
        start = 0
        try:
            while len(order) < k:
                pos = values.index(floor, start)
                order.append(pos)
                start = pos + 1
        except ValueError:
            # A floor kept from a previous batch can be too high.
            order = list(range(n))
    order.sort(key=values.__getitem__, reverse=True)
    if len(order) >= 2 * k:
        floor = values[order[2 * k - 1]]
    return tuple(order[:k]), floor


def _aligned(a, b):
    return ((a[0] == b[0]) + (a[-1] == b[-1])
            + (a[len(a) // 2] == b[len(b) // 2])) >= 2


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if not initial and not k and len(frames) == 1 and len(frames[0][1]) < 24:
        return (tuple(map(post, map(score, frames[0][1]))),)

    fields = dict(initial)
    answers = []
    rows = {}
    users = {}
    memo = post_table = floor = None
    previous = previous_values = ()
    epoch = resume = 0
    sample_post = probe_shuffle = True
    convert = post

    def tracked(key):
        def read(name):
            group = users.get(name)
            if group is None:
                group = users[name] = set()
            group.add(key)
            return fields[name]

        return score(key, read)

    for i, (changes, items) in enumerate(frames):
        changed = 0
        for name, value in changes:
            if fields[name] != value:
                fields[name] = value
                epoch = i
                changed += 1
                for key in users.pop(name, ()):
                    memo.pop(key, None)
        if not items:
            answers.append(())
            continue

        # Keep one index per first key. A full comparison and the change
        # epoch, never just this index, certify a replay.
        old = rows.get(items[0])
        rows[items[0]] = i
        if old is not None and old >= epoch and frames[old][1] == items:
            answers.append(answers[old])
            continue

        posted = len(post_table) if post_table else 0
        aligned = False
        if previous and i >= resume and 2 * changed <= len(fields):
            aligned = _aligned(items, previous)
            if not aligned and probe_shuffle and len(items) >= 16:
                probe_shuffle = False
                aligned = items[0] in previous and items[-1] in previous
        if aligned or (memo and items[0] in memo and items[-1] in memo):
            warm = memo is not None or not fields
            if memo is None:
                memo = _Memo(lambda x: convert(tracked(x) if fields else score(x)))
                if not fields:
                    memo.update(zip(previous, previous_values))
            before = len(memo)
            values = tuple(map(memo.__getitem__, items))
            if warm and 4 * (len(memo) - before) > 3 * len(items):
                # Persistent endpoints can hide a completely new interior.
                memo = None
                users.clear()
                resume = i + 3
        else:
            # On mostly new inputs, stream both stages without a source table.
            fold = len(items) >= 24 and len(set(items[:16])) <= 12
            keys = dict.fromkeys(items) if fold else items
            if fields:
                raw = (score(x, fields.__getitem__) for x in keys)
            else:
                raw = map(score, keys)
            if sample_post and len(keys) >= 16:
                first = tuple(islice(raw, 16))
                if len(set(first)) <= 12:
                    post_table = _Memo(post)
                    convert = post_table.__getitem__
                raw = chain(first, raw)
                sample_post = False
            if fold:
                # Only replace existing values in this private dictionary.
                keys.update(zip(keys, map(convert, raw)))
                values = tuple(map(keys.__getitem__, items))
            else:
                values = tuple(map(convert, raw))
            del keys, raw

        if post_table and len(items) >= 16 and 4 * (len(post_table) - posted) > 3 * len(items):
            post_table = None
            convert = post
        previous, previous_values = items, values
        if k:
            reply, floor = _top(values, k, floor)
            answers.append(reply)
        else:
            answers.append(values)
    return tuple(answers)
