"""Online controls and the single fixed accelerator recipe."""
from collections import Counter
from collections.abc import Mapping
from functools import cache
from heapq import nlargest
from itertools import repeat
from types import SimpleNamespace

METHODS = ("Direct", "Frame", "Across", "Special", "Integrated")
CAPACITY = 4096


def project(values, k):
    # nlargest preserves the input order of equal keys. Positions enter in ascending order.
    if not k:
        return values
    return tuple(nlargest(k, range(len(values)), key=values.__getitem__))


def direct(app, family, payload):
    initial, frames = payload
    score, post = app.score, app.post
    if family == "PLAIN":
        return tuple(tuple(map(post, map(score, items))) for _, items in frames)
    k = app.k() if family == "RANK" else 0
    state = dict(initial)
    read = state.__getitem__
    answers = []
    for changes, items in frames:
        state.update(changes)
        values = tuple(map(post, map(score, items, repeat(read))))
        answers.append(project(values, k))
    return tuple(answers)


def frame(app, family, payload):
    initial, frames = payload
    score, post = app.score, app.post
    plain = family == "PLAIN"
    k = app.k() if family == "RANK" else 0
    state = dict(initial)
    read = state.__getitem__
    answers = []
    for changes, items in frames:
        state.update(changes)
        distinct = dict.fromkeys(items)
        if plain:
            for x in distinct:
                distinct[x] = post(score(x))
        else:
            for x in distinct:
                distinct[x] = post(score(x, read))
        answers.append(project(tuple(map(distinct.__getitem__, items)), k))
    return tuple(answers)


def across(app, family, payload):
    """One unlimited stream-local cache with conservative field notifications."""
    initial, frames = payload
    score, post = app.score, cache(app.post)
    if family == "PLAIN":
        @cache
        def value(item):
            return post(score(item))
        return tuple(tuple(map(value, items)) for _, items in frames)

    k = app.k() if family == "RANK" else 0
    state = dict(initial)
    watchers = {name: set() for name in state}
    results = {}
    lookup = results.get
    answers = []
    last = None

    def read(name):
        watchers[name].add(item)
        return state[name]

    for changes, items in frames:
        for name, replacement in changes:
            if state[name] != replacement:
                state[name] = replacement
                interested = watchers[name]
                for x in interested:
                    results.pop(x, None)
                interested.clear()
        values = []
        for item in items:
            value = lookup(item)
            if value is None:  # All valid final scores are exact integers.
                value = results[item] = post(score(item, read))
            values.append(value)
        current = tuple(values)
        if k and current == last:
            answers.append(answers[-1])
        else:
            answers.append(project(current, k))
        last = current
    return tuple(answers)


def integrated(accelerator, app, family, payload, observe=None):
    initial, frames = payload
    engine = accelerator(capacity=CAPACITY, strategy="auto", verify=False)
    plain = family == "PLAIN"
    op = engine.map(app.score) if plain else engine.watch(app.score, dict(initial))
    op = op.then(app.post)
    if family == "RANK":
        op = op.top(app.k())
    if observe is None:
        if plain:
            result = tuple(op.apply(items) for _, items in frames)
        else:
            result = tuple(op.apply(items, dict(changes)) for changes, items in frames)
    else:
        answers = []
        for changes, items in frames:
            answers.append(op.apply(items) if plain else op.apply(items, dict(changes)))
            observe(op.stats, len(items))
        result = tuple(answers)
    del op, engine
    return result


def bind(accelerator, app, family):
    """Bind only code and the input contract. No job-specific state or inputs."""
    return {"Direct": lambda payload: direct(app, family, payload),
            "Frame": lambda payload: frame(app, family, payload),
            "Across": lambda payload: across(app, family, payload),
            "Special": app.special,
            "Integrated": lambda payload: integrated(accelerator, app, family, payload)}


def counters(accelerator, app, family, payload, method):
    """One separate unclocked pass. Never instrument the specialist's private algorithm."""
    counts = dict(evaluations=0, downstream=0)
    strategies = Counter()
    if method == "Integrated":
        def observe(stats, n):
            row = stats() if callable(stats) else stats
            field = row.__getitem__ if isinstance(row, Mapping) else lambda key: getattr(row, key)
            observed = field("inputs")
            if type(observed) is not int or observed != n:
                raise ValueError("incorrect telemetry size")
            for name in counts:
                count = field(name)
                if type(count) is not int or count < 0:
                    raise ValueError("invalid work count")
                counts[name] += count
            strategy = field("strategy")
            if not isinstance(strategy, str) or not 1 <= len(strategy) <= 80 or not strategy.isprintable():
                raise ValueError("invalid strategy")
            strategies[str(strategy)] += 1
        result = integrated(accelerator, app, family, payload, observe)
        counts["strategies"] = dict(strategies)
    else:
        def score(*args):
            counts["evaluations"] += 1
            return app.score(*args)

        def post(value):
            counts["downstream"] += 1
            return app.post(value)

        wrapped = SimpleNamespace(score=score, post=post, k=getattr(app, "k", None))
        result = {"Direct": direct, "Frame": frame, "Across": across}[method](wrapped, family, payload)
    return result, counts
