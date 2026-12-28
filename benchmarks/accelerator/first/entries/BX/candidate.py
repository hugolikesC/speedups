"""Delay source indexing until a short prefix suggests reuse."""

from itertools import chain, islice


_LIMIT = 4096


class _Reads(dict):
    """Union of fields read since the last invalidation."""

    def __missing__(self, name):
        value = self.state[name]
        self[name] = value
        return value


class _Results(dict):
    def __missing__(self, raw):
        value = self.convert(raw)
        if len(self) == 512:
            self.clear()
        self[raw] = value
        return value


class _Values(dict):
    def __missing__(self, item):
        value = self.convert(self.first(item))
        self[item] = value
        return value


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    if values[0] == values[-1] and values.count(values[0]) == len(values):
        return tuple(range(k))
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if len(frames) == 1 and len(frames[0][1]) < 24:
        changes, items = frames[0]
        if initial:
            fields = dict(initial)
            fields.update(changes)
            values = tuple(post(score(x, fields.__getitem__)) for x in items)
        else:
            values = tuple(map(post, map(score, items)))
        return (_rank(values, k) if k else values,)

    if initial:
        state = dict(initial)
        if len(frames) == 1:
            reads = state
        else:
            reads = _Reads()
            reads.state = state

        def first(item):
            return score(item, reads.__getitem__)
    else:
        first = score

    # Probe actual scores once, and consume that prefix as part of the answer.
    convert = post
    probe_post = True

    def calculate(keys):
        nonlocal convert, probe_post
        raw = map(first, keys)
        if probe_post and len(keys) >= 128:
            probe_post = False
            head = tuple(islice(raw, 24))
            if len(set(head)) <= 16:
                results = _Results()
                results.convert = post
                convert = results.__getitem__
            raw = chain(head, raw)
        return map(convert, raw)

    table = None
    previous = old_values = None
    old_prefix = ()
    answers = []
    for changes, items in frames:
        if changes:
            state.update(changes)
        if changes and len(frames) > 1:
            for name, value in changes:
                # dict.get never calls __missing__ for an unobserved field.
                if reads.get(name, value) != value:
                    reads.clear()
                    table = None
                    previous = None
                    old_prefix = ()
                    break
        if items == previous:
            answers.append(answers[-1])
            continue

        n = len(items)
        prefix = ()
        if table is None and 24 <= n <= _LIMIT:
            head = items[:48]
            prefix = set(head)
            repeats = len(head) - len(prefix)
            if (old_prefix and not prefix.isdisjoint(old_prefix)
                    and 4 * len(prefix.intersection(previous)) >= len(prefix)):
                # Seed from work already paid for by the previous answer.
                table = _Values(zip(previous, old_values))
            elif 6 * repeats >= len(head) or 2 * repeats * n >= len(head) ** 2:
                unique = dict.fromkeys(items)
                table = _Values(zip(unique, calculate(unique)))
                del unique
            if table is not None:
                table.first = first
                table.convert = convert

        if table is None or n > _LIMIT:
            values = tuple(calculate(items))
        else:
            # During stable runs no prefix samples or key sets are needed.
            before = len(table)
            values = tuple(map(table.__getitem__, items))
            if 2 * (len(table) - before) > n:
                table = None
            elif len(table) > _LIMIT:
                table.clear()
                table.update(zip(items, values))

        if not k:
            answer = values
        elif values == old_values:
            answer = answers[-1]
        else:
            answer = _rank(values, k)
        answers.append(answer)
        previous = items
        old_prefix = prefix
        old_values = values if n <= _LIMIT else None
        del values
    return tuple(answers)
