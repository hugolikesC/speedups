"""Job-local reuse of final answers, raw score collisions and tied rankings."""

from collections import defaultdict
from functools import cache
from operator import itemgetter


class _Watched(dict):
    """Map item to final value. A field owns its set of readers until it changes."""

    def __init__(self, fields, score, finish, last_edit):
        self.fields = fields
        self.score = score
        self.finish = finish
        self.last_edit = last_edit
        self.readers = defaultdict(set)

    def __missing__(self, item):
        def read(name):
            if name in self.last_edit:
                self.readers[name].add(item)
            return self.fields[name]

        raw = self.score(item, read if self.last_edit else self.fields.__getitem__)
        result = self.finish(raw)
        self[item] = result
        return result

    def change(self, index, changes):
        invalidated = False
        for name, value in changes:
            last = self.last_edit[name] == index
            if last:
                del self.last_edit[name]
            if self.fields[name] == value:
                if last:
                    self.readers.pop(name, None)
                continue
            self.fields[name] = value
            readers = self.readers.pop(name, None)
            if readers:
                # A past branch may leave a redundant subscription.
                invalidated = True
                if len(readers) >= len(self):
                    self.clear()
                    continue
                remove = self.pop
                for item in readers:
                    remove(item, None)
        return invalidated


def _top(values, k):
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if values[0] == values[-1] and values.count(values[0]) == n:
        return tuple(range(k))
    if 8 * k <= n:
        # Stop once the best score alone fills the board. Searches never overlap.
        best = max(values)
        winners = []
        start = 0
        find = values.index
        try:
            for _ in range(k):
                pos = find(best, start)
                winners.append(pos)
                start = pos + 1
            return tuple(winners)
        except ValueError:
            pass
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if len(frames) == 1 and len(frames[0][1]) <= 8:
        changes, items = frames[0]
        if initial:
            fields = dict(initial)
            fields.update(changes)
            values = tuple(post(score(x, fields.__getitem__)) for x in items)
        else:
            values = tuple(map(post, map(score, items)))
        return (_top(values, k) if k else values,)

    finish = cache(post)
    live = None
    if not initial:
        @cache
        def evaluate(item):
            return finish(score(item))
    else:
        fields = dict(initial)
        fields.update(frames[0][0])
        last_edit = {name: i for i, (changes, _) in enumerate(frames)
                     if i for name, _ in changes}
        if last_edit:
            live = _Watched(fields, score, finish, last_edit)
        else:
            @cache
            def evaluate(item):
                return finish(score(item, fields.__getitem__))

    replies = []
    previous = ranked = None
    for i, (changes, items) in enumerate(frames):
        if live is not None and i and changes and live.change(i, changes):
            previous = None
        if items == previous:
            replies.append(replies[-1])
            continue
        previous = items
        if live is None:
            values = tuple(map(evaluate, items))
        elif len(items) > 1:
            values = itemgetter(*items)(live)
        else:
            values = (live[items[0]],) if items else ()

        if not k:
            replies.append(values)
        elif values == ranked:
            replies.append(replies[-1])
        else:
            replies.append(_top(values, k))
            ranked = values
    return tuple(replies)
