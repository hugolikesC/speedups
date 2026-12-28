"""Select bounded lookups using evidence from the current job."""

from collections import defaultdict
from heapq import nlargest
from itertools import chain, islice
from operator import itemgetter


_LIMIT = 2048


def _probe(head, n):
    keys = set(head)
    repeats = len(head) - len(keys)
    return keys, 8 * repeats >= len(head) or (repeats >= 3 and n >= 256)


class _Posts(dict):
    __slots__ = ("post",)

    def __init__(self, post):
        self.post = post

    def __missing__(self, raw):
        result = self[raw] = self.post(raw)
        return result


class _Scores(dict):
    __slots__ = ("score", "fields", "posts", "watch", "budget")

    def __init__(self, score, fields, posts, track):
        self.score = score
        self.fields = fields
        self.posts = posts
        if track:
            self.watch = defaultdict(set)
        self.budget = 4 * _LIMIT if track else 0

    def _tracked(self, item):
        def read(name):
            if self.budget:
                self.budget -= 1
                self.watch[name].add(item)
            return self.fields[name]

        return self.score(item, read)

    def __missing__(self, item):
        if self.fields is None:
            raw = self.score(item)
        elif self.budget:
            raw = self._tracked(item)
        else:
            raw = self.score(item, self.fields.__getitem__)
        value = self[item] = self.posts[raw]
        return value


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial) if initial else None
    index = posts = None
    prior = set()
    old_items = old_values = None
    answers = []
    for changes, items in frames:
        changed = False
        for name, value in changes:
            if fields[name] != value:
                fields[name] = value
                changed = True
                if index is not None:
                    if not index.budget:
                        index = None
                    else:
                        for item in index.watch.pop(name, ()):
                            index.pop(item, None)

        if not changed and items == old_items:
            answers.append(answers[-1])
            continue

        n = len(items)
        eligible = 16 <= n <= _LIMIT
        use_index = False
        if eligible:
            keys, repeated = _probe(items[:64], n)
            sparse = not changed or 4 * len(changes) <= len(fields)
            overlap = sparse and 2 * len(keys & prior) >= len(keys)
            prior = keys
            use_index = repeated or overlap
            if use_index and index is None:
                if posts is None:
                    posts = _Posts(post)
                seed = overlap and not changed and old_values is not None
                # Seeded answers have no read history. Drop them on any edit.
                track = fields is not None and not seed and sparse and len(frames) > 1
                index = _Scores(score, fields, posts, track)
                if seed:
                    index.update(zip(old_items, old_values))

        if use_index:
            values = itemgetter(*items)(index)
            if len(index) > _LIMIT:
                index = None
        else:
            raw = (map(score, items) if fields is None else
                   (score(x, fields.__getitem__) for x in items))
            if n > _LIMIT and k:
                leaders = nlargest(k, enumerate(map(post, raw)), key=itemgetter(1))
                answers.append(tuple(i for i, _ in leaders))
                old_items = old_values = None
                continue
            convert = post
            if eligible:
                # Keep the actual scores from the probe and stream the tail.
                head = tuple(islice(raw, 64))
                if _probe(head, n)[1]:
                    if posts is None:
                        posts = _Posts(post)
                    convert = posts.__getitem__
                raw = chain(head, raw)
            values = tuple(map(convert, raw))

        if posts is not None and len(posts) > _LIMIT:
            posts.clear()
        if not k:
            answer = values
        elif values == old_values:
            answer = answers[-1]
        else:
            answer = _rank(values, k)
        answers.append(answer)
        if n <= _LIMIT:
            old_items, old_values = items, values
        else:
            old_items = old_values = None

    return tuple(answers)
