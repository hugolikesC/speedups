"""Job-local result sharing with subscriptions installed on actual reads."""


class _Fields(dict):
    def __init__(self, initial):
        self.initial = initial

    def __missing__(self, name):
        # Only previously unassigned reads need the original field values.
        # All names are known, so this happens at most once per job.
        overrides = self.copy()
        self.update(self.initial)
        self.update(overrides)
        return self[name]


class _Answers(dict):
    def __init__(self, score, post):
        self.score = score
        self.post = post

    def __missing__(self, item):
        result = self.post(self.score(item))
        self[item] = result
        return result


def _observe(score, fields, users):
    def observed(item):
        names = []

        def read(name):
            bucket = users.get(name)
            if bucket is None:
                bucket = users[name] = {}
            if item not in bucket:
                # Every field read by this item shares its one list of names.
                bucket[item] = names
                names.append(name)
            return fields[name]

        return score(item, read)

    return observed


def _replace(changes, fields, users, answers):
    if not users:
        fields.update(changes)
        return
    for name, value in changes:
        if fields.get(name) == value:
            continue
        fields[name] = value
        bucket = users.get(name)
        if bucket:
            # Unlink the other subscriptions before processing the next edit.
            for item, names in bucket.items():
                del answers[item]
                for other in names:
                    if other != name:
                        del users[other][item]
            bucket.clear()


def _leaders(values, k, resident):
    if k == 1:
        return (values.index(max(values)),)
    if k * resident <= len(values):
        # Heavy duplication can fill all places from the best score alone.
        highest = max(values)
        if values.count(highest) >= k:
            positions = []
            pos = -1
            for _ in range(k):
                pos = values.index(highest, pos + 1)
                positions.append(pos)
            return tuple(positions)
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()

    last_edit = -1
    if initial:
        fields = _Fields(initial)
        users = {}
        # Only inspect trailing change lists. No item or field index is built.
        last_edit = len(frames) - 1
        while last_edit and not frames[last_edit][0]:
            last_edit -= 1
        compute = _observe(score, fields, users) if last_edit else None
    else:
        compute = score

    answers = _Answers(compute, post)
    lookup = answers.__getitem__
    replies = []
    previous = previous_values = None
    for index, (changes, items) in enumerate(frames):
        before = len(answers)
        if changes:
            _replace(changes, fields, users, answers)
        if index == last_edit:
            # Future misses need no subscription, even for a one-frame job.
            answers.score = lambda item: score(item, lambda name: fields[name])
            users.clear()

        if before == len(answers) and items == previous:
            replies.append(replies[-1])
            continue

        values = tuple(map(lookup, items))
        if not k:
            replies.append(values)
        elif values == previous_values:
            replies.append(replies[-1])
        else:
            replies.append(_leaders(values, k, len(answers)))
        previous = items
        previous_values = values
    return tuple(replies)
