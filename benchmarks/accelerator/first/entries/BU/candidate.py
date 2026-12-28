"""Evaluate directly until a frame shows repetition or overlap."""

from itertools import groupby, repeat


_LIMIT = 4096


class _Memo(dict):
    __slots__ = ("score", "post", "fields")

    def __init__(self, score, post, fields):
        self.score = score
        self.post = post
        self.fields = fields

    def __missing__(self, x):
        if self.fields:
            raw = self.score(x, self.fields.__getitem__)
        else:
            raw = self.score(x)
        result = self.post(raw)
        if len(self) < _LIMIT:
            self[x] = result
        return result


def _runs(items, memo, k):
    """Evaluate consecutive equal keys together and rank spans before expansion."""
    if not k:
        out = []
        for x, group in groupby(items):
            out.extend(repeat(memo[x], len(list(group))))
        return tuple(out)

    spans = []
    start = 0
    for x, group in groupby(items):
        end = start + len(list(group))
        spans.append((memo[x], start, end))
        start = end
    spans.sort(key=lambda span: span[0], reverse=True)
    winners = []
    for _, start, end in spans:
        winners.extend(range(start, min(end, start + k - len(winners))))
        if len(winners) == k:
            break
    return tuple(winners)


def run(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial) if initial else None
    previous = values = memo = None
    replies = []
    for changes, items in frames:
        for name, value in changes:
            if fields[name] != value:
                fields.update(changes)
                previous = values = memo = None
                break

        if items == previous:
            replies.append(replies[-1])
            continue

        n = len(items)
        if n > 1 and items[0] == items[-1] and items.count(items[0]) == n:
            if k:
                reply = tuple(range(k))
            else:
                if memo is None:
                    memo = _Memo(score, post, fields)
                reply = (memo[items[0]],) * n
            values = None
        else:
            runs = (n >= 12 and items[0] == items[1] == items[2]
                    and items[-1] == items[-2] == items[-3]
                    and items[n // 2] in (items[n // 2 - 1], items[n // 2 + 1]))
            if memo is None and n >= 8:
                # Promote the preceding frame only after seeing overlap.
                if (values and len(values) <= 2 * n and items[n // 3] in previous
                        and items[2 * n // 3] in previous):
                    memo = _Memo(score, post, fields)
                    memo.update(zip(previous, values))
                elif runs or 4 * len(set(items[:32])) <= 3 * min(n, 32):
                    memo = _Memo(score, post, fields)

            if runs:
                reply = _runs(items, memo, k)
                values = None
            else:
                if memo is not None:
                    before = len(memo)
                    values = tuple(map(memo.__getitem__, items))
                    if n >= 8 and 4 * (len(memo) - before) > 3 * n:
                        memo = None
                elif fields:
                    values = [post(score(x, fields.__getitem__)) for x in items]
                else:
                    values = tuple(map(post, map(score, items)))

                if not k:
                    reply = tuple(values)
                elif k == 1:
                    reply = (values.index(max(values)),)
                else:
                    reply = tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])
                if n > _LIMIT:
                    values = None

        if memo is not None and len(memo) >= _LIMIT:
            memo = None
        previous = items
        replies.append(reply)
    return tuple(replies)
