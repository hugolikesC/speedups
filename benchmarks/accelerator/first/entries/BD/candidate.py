"""Compose lazy maps, admitting reuse from completed positions within a batch."""

from itertools import islice


class _Memo(dict):
    """Keep the earliest keys once full so a long scan cannot evict them."""

    def lookup_with(self, compute):
        self.compute = compute
        return self.__getitem__

    def __missing__(self, key):
        answer = self.compute(key)
        if len(self) < 512:
            self[key] = answer
        return answer


def _batch(raw, post, items, ranked):
    if len(items) < 256:
        values = map(post, map(raw, items))
        return list(values) if ranked else tuple(values)

    # Start with actual answers. Each distinct input reaches the second
    # map once, so its size measures sharing beyond repeated items.
    tail = iter(items)
    outputs = _Memo()
    answers = _Memo()
    head = []
    for item in islice(tail, 16):
        result = answers.get(item)
        if result is None:
            value = raw(item)
            result = outputs.get(value)
            if result is None:
                outputs[value] = result = post(value)
            answers[item] = result
        head.append(result)

    # Let a longer cycle earn a second check even if its prefix is unique.
    share_items = len(answers) <= 12 or items[0] in items[16:80]
    share_post = len(outputs) * 4 <= len(answers) * 3
    finish = outputs.lookup_with(post) if share_post else post

    # Recheck each admitted stage on the next 64 real positions. Both
    # tables are still below capacity, so growth counts misses exactly.
    if share_items or share_post:
        old_items, old_outputs = len(answers), len(outputs)
        block = islice(tail, 64)
        if share_items:
            # A later change to finish also applies to new item misses.
            lookup = answers.lookup_with(lambda item: finish(raw(item)))
            head.extend(map(lookup, block))
            calls = len(answers) - old_items
            share_items = calls <= 48
        else:
            head.extend(map(finish, map(raw, block)))
            calls = 64
        if (len(outputs) - old_outputs) * 4 > calls * 3:
            finish = post

    if share_items:
        head.extend(map(lookup, tail))
    else:
        head.extend(map(finish, map(raw, tail)))
    return head if ranked else tuple(head)


def run(score, post, k, payload):
    initial, frames = payload
    if initial:
        fields = dict(initial)

        def raw(item):
            return score(item, fields.__getitem__)
    else:
        raw = score

    replies = []
    previous = None
    for changes, items in frames:
        if changes:
            fields.update(changes)
        elif items == previous:
            replies.append(replies[-1])
            continue

        values = _batch(raw, post, items, k)
        if k == 0:
            answer = values
        elif k == 1:
            answer = (values.index(max(values)),)
        else:
            order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
            answer = tuple(order[:k])
        replies.append(answer)
        previous = items
    return tuple(replies)
