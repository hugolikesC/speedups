"""Independent job validation, direct evaluation and complete position ordering."""
from hashlib import sha256
import re

FAMILIES = ("PLAIN", "WATCH", "RANK")
CODES = tuple((chr(64 + i//26) if i >= 26 else "") + chr(65+i%26) for i in range(99))
FAMILY = {code: FAMILIES[i % 3] for i, code in enumerate(CODES)}
KINDS = ("ordinary", "adverse")
LIMIT = 1 << 20


class Invalid(ValueError):
    """Bounded public failure descriptions."""


def need(value, reason):
    if not value:
        raise Invalid(reason)


def integer(x, low=1-(1 << 63), high=(1 << 63)-1):
    return type(x) is int and low <= x <= high


def label(value):
    return type(value) is str and re.fullmatch("[a-zA-Z0-9 -]{1,60}", value) is not None


def stamp(obj):
    raw = ascii(obj).encode("ascii")
    need(len(raw) <= LIMIT, "representation exceeds 1 MiB")
    return sha256(raw).hexdigest()


def fields(pairs, allowed=None):
    need(type(pairs) is tuple and len(pairs) <= 128, "field collection")
    found = set()
    for pair in pairs:
        need(type(pair) is tuple and len(pair) == 2, "field pair")
        name, value = pair
        need(type(name) is str and re.fullmatch("[A-Za-z0-9_]{1,32}", name)
             and name not in found and integer(value), "field assignment")
        need(allowed is None or name in allowed, "unknown field")
        found.add(name)
    return found


def validate(payload, family, k):
    need(family in FAMILIES and type(payload) is tuple and len(payload) == 2, "payload")
    initial, frames = payload
    names = fields(initial)
    need(bool(names) == (family != "PLAIN"), "initial fields")
    need(integer(k, 1, 256) if family == "RANK" else integer(k, 0, 0), "ranking width")
    need(type(frames) is tuple and 8 <= len(frames) <= 48, "frame count")
    total = 0
    for frame in frames:
        need(type(frame) is tuple and len(frame) == 2, "frame")
        changes, items = frame
        fields(changes, names)
        need(type(items) is tuple and 8 <= len(items) <= 2048 and k <= len(items)
             and all(map(integer, items)), "items or ranking width")
        total += len(items)
    need(1024 <= total <= 24000, "total items")
    return stamp(payload)


def generate(app, family, seed, k):
    result = app.cases(seed)
    need(type(result) is dict and tuple(result) == KINDS and all(type(s) is str for s in result),
         "expected ordinary then adverse")
    for payload in result.values():
        validate(payload, family, k)
    return result


def descriptor(app, family):
    title = app.label()
    need(label(title) and title == app.label(), "application label")
    need(all(callable(getattr(app, name, None)) for name in ("cases", "score", "post", "special")),
         "missing function")
    k = app.k() if family == "RANK" else 0
    if family == "RANK":
        again = app.k()
        need(integer(k, 1, 256) and integer(again, k, k), "unstable ranking width")
    return title, k


def fresh(payload):
    """Recreate all tuple containers. Keep sharing within the stream and immutable leaves."""
    seen = {}

    def copy(node):
        key = id(node)
        if key not in seen:
            if not node or type(node[0]) is not tuple:
                seen[key] = tuple(iter(node))
            else:
                seen[key] = tuple(map(copy, node))
        return seen[key]
    return copy(payload)


def answer(app, family, payload, k):
    """Call both stages for every position, including repeats. Use a complete stable total order."""
    identity = validate(payload, family, k)
    initial, frames = payload
    state = {name: v for name, v in initial}
    all_items, transformed = set(), {}
    requests = changes = effective = distinct = reads = 0
    replies = []

    def evaluate(item):
        active = True

        def read(name):
            nonlocal reads
            need(active and type(name) is str and name in state, "invalid read")
            reads += 1
            return state[name]

        try:
            return app.score(item, read)
        finally:
            active = False

    for replacements, items in frames:
        for name, value in replacements:
            effective += state[name] != value
            state[name] = value
            changes += 1
        unique = {}
        values = []
        for item in items:
            raw = app.score(item) if family == "PLAIN" else evaluate(item)
            need(integer(raw), "invalid score")
            need(unique.setdefault(item, raw) == raw, "inconsistent duplicate score")
            value = app.post(raw)
            need(integer(value), "invalid post")
            need(transformed.setdefault(raw, value) == value, "inconsistent transformation")
            values.append(value)
        all_items.update(items)
        requests += len(items)
        distinct += len(unique)
        if family == "RANK":
            by_score = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(by_score[:k]))
        else:
            replies.append(tuple(values))
    result = tuple(replies)
    info = dict(input=identity, output=stamp(result), fields=len(initial), frames=len(frames), k=k,
                changes=changes, effective=effective, inputs=requests, frame_items=distinct,
                unique_items=len(all_items), unique_scores=len(transformed), reads=reads)
    return result, info


def compare(result, expected):
    need(type(result) is tuple and len(result) == len(expected), "reply count or type")
    for index, (got, wanted) in enumerate(zip(result, expected)):
        need(type(got) is tuple and len(got) == len(wanted) and all(type(x) is int for x in got)
             and got == wanted, f"answer frame {index}")
