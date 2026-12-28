"""Two complete online controls and a full-order oracle."""
from collections import OrderedDict
from functools import lru_cache
from heapq import nlargest
from itertools import repeat
from typing import NamedTuple

MODES = ("map", "watch", "map-top", "watch-top")
CONTROLS = ("Direct", "Bounded")


class Job(NamedTuple):
    name: str
    score: object
    post: object
    initial: object
    k: object
    capacity: int
    frames: tuple

    @property
    def mode(self):
        return ("map" if self.initial is None else "watch") + ("" if self.k is None else "-top")


def emit(values, k):
    if k is None:
        return values
    positions = range(len(values))
    if 4*k >= len(values):
        return tuple(sorted(positions, key=values.__getitem__, reverse=True)[:k])
    return tuple(nlargest(k, positions, key=values.__getitem__))


class Direct:
    def __init__(self, score, post, initial, k, capacity):
        self.score, self.post, self.k = score, post, k
        self.fields = None if initial is None else initial.copy()

    def apply(self, items, changes):
        state = self.fields
        if state is None:
            raw = map(self.score, items)
        else:
            state.update(changes)
            raw = map(self.score, items, repeat(state.__getitem__))
        return emit(tuple(map(self.post, raw)), self.k)


class Bounded:
    """LRU of final values, lazy read-set validation and a separate LRU for post."""
    def __init__(self, score, post, initial, k, capacity):
        self.k, self.capacity = k, capacity
        self.fields = None if initial is None else initial.copy()
        transform = lru_cache(maxsize=capacity)(post) if capacity else post
        if initial is None:
            def evaluate(x):
                return transform(score(x))
            self.plain = lru_cache(maxsize=capacity)(evaluate) if capacity else evaluate
        else:
            self.score, self.post = score, transform
            self.known = OrderedDict()
            self.epoch = object()

    def apply(self, items, changes):
        state = self.fields
        limit = self.capacity
        if state is None:
            fn = self.plain
            if limit >= len(items):
                return emit(tuple(map(fn, items)), self.k)
            unique = dict.fromkeys(items)
            for x in unique:
                unique[x] = fn(x)
        else:
            if changes and any(state[name] != value for name, value in changes.items()):
                state.update(changes)
                self.epoch = object()
            epoch, records, unique = self.epoch, self.known, dict.fromkeys(items)
            score, post = self.score, self.post

            def read(name):
                value = seen[name] = state[name]
                return value

            for x in unique:
                previous = records.get(x)
                if previous is not None:
                    value, previous_fields, checked = previous
                    if checked is epoch or all(state[n] == v for n, v in previous_fields):
                        if checked is not epoch:
                            records[x] = value, previous_fields, epoch
                        records.move_to_end(x)
                        unique[x] = value
                        continue
                if limit:
                    seen = {}
                    value = post(score(x, read))
                    records[x] = value, tuple(seen.items()), epoch
                    records.move_to_end(x)
                    if len(records) > limit:
                        records.popitem(last=False)
                else:
                    value = post(score(x, state.__getitem__))
                unique[x] = value
        return emit(tuple(map(unique.__getitem__, items)), self.k)


def reference(job):
    state = None if job.initial is None else dict(job.initial)
    answers = []
    for items, changes in job.frames:
        if state is not None:
            for name, value in changes.items():
                state[name] = value
        pairs = []
        for i, x in enumerate(items):
            y = job.score(x) if state is None else job.score(x, state.__getitem__)
            v = job.post(y)
            if type(y) is not int or type(v) is not int:
                raise ValueError("non-integer callback")
            pairs.append((v, i))
        if job.k is None:
            answers.append(tuple(v for v, i in pairs))
        else:
            winners = sorted(pairs, key=lambda pair: (-pair[0], pair[1]))[:job.k]
            answers.append(tuple(i for v, i in winners))
    return tuple(answers)
