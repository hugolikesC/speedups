"""Compose cold batches directly and build item lookups on evidence of reuse."""

from operator import itemgetter


def _finish(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


def _probe(items):
    return set(items[::len(items) // 32 + 1])


def _fresh(score, post, fields, items, probe):
    # Keep both stages lazy. Only collect distinct keys if the sample repeats.
    step = len(items) // 32 + 1
    repeated = len(probe) * step < len(items)
    keys = dict.fromkeys(items) if repeated else items
    if fields:
        raw = (score(x, fields.__getitem__) for x in keys)
    else:
        raw = map(score, keys)
    final = map(post, raw)
    if not repeated:
        return tuple(final)
    keys.update(zip(keys, final))
    return itemgetter(*items)(keys)


class _Subscribers(dict):
    def __missing__(self, name):
        self[name] = group = set()
        return group


class _Answers(dict):
    def __init__(self, score, post, fields, changing):
        self.score = score
        self.post = post
        self.fields = fields
        self.users = _Subscribers() if changing else None

    def __missing__(self, key):
        fields = self.fields
        users = self.users
        if users is not None:
            def read(name):
                users[name].add(key)
                return fields[name]

            raw = self.score(key, read)
            del read
        elif fields:
            raw = self.score(key, fields.__getitem__)
        else:
            raw = self.score(key)
        self[key] = value = self.post(raw)
        return value

    def replace(self, changes):
        changed = False
        for name, value in changes:
            if self.fields[name] != value:
                changed = True
                self.fields[name] = value
                # Another changed field may have already removed the same key.
                for key in self.users.pop(name, ()):
                    self.pop(key, None)
        return changed


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if len(frames) == 1:
        changes, items = frames[0]
        if not initial and len(items) < 8:
            values = tuple(map(post, map(score, items)))
        else:
            fields = dict(initial)
            fields.update(changes)
            values = _fresh(score, post, fields, items, _probe(items))
        return (_finish(values, k),)

    changing = bool(initial) and any(changes for changes, _ in frames)
    table = _Answers(score, post, dict(initial), changing)
    batches = {}
    untracked = False
    previous = None
    probe = None
    replies = []
    for changes, items in frames:
        if changes:
            before = len(table)
            if table.replace(changes) and (untracked or len(table) != before):
                batches.clear()
                previous = None
                untracked = False
        if items == previous:
            replies.append(replies[-1])
            continue
        previous = items
        saved = batches.get(items)
        if saved is not None:
            replies.append(saved)
            continue

        # Keep a warm table across disjoint bursts. Seed it from a deferred
        # direct pass only if its sample reappears and fields are static.
        hot = changing and not replies
        if items and table:
            hot = items[0] in table or items[-1] in table or items[len(items) // 2] in table
        if not hot and probe and not probe.isdisjoint(items):
            if not changing:
                table.update(zip(deferred_keys, deferred_values))
            probe = None
            hot = True

        if hot and items:
            values = itemgetter(*items)(table) if len(items) > 1 else (table[items[0]],)
        elif items:
            probe = _probe(items)
            values = _fresh(score, post, table.fields, items, probe)
            untracked = True
            if not changing:
                deferred_keys, deferred_values = items, values
        else:
            values = ()
        result = _finish(values, k)
        batches[items] = result
        replies.append(result)
    return tuple(replies)
