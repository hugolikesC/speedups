"""Fixed policies for one ordered batch of pure calls with shareable answers."""
from collections import defaultdict
from operator import itemgetter


def tight(fn, items, key=None):
    """Evaluate every position, ignoring the optional reuse key."""
    return [fn(x) for x in items], len(items)


class _Answers(dict):
    __slots__ = ("fn",)

    def __missing__(self, item):
        answer = self.fn(item)
        self[item] = answer
        return answer


def bulk(fn, items, key=None):
    """Evaluate each first occurrence and reuse answers in blocks of 512."""
    out = []
    if key is None:
        memo = _Answers()
        memo.fn = fn
        for i in range(0, len(items), 512):
            block = items[i:i + 512]
            # With a single argument, itemgetter would return the bare answer.
            if len(block) == 1:
                out.append(memo[block[0]])
            else:
                out.extend(itemgetter(*block)(memo))
    else:
        # Subscription invokes the factory synchronously on a missing key.
        memo = defaultdict(lambda: fn(current))
        for i in range(0, len(items), 512):
            block = items[i:i + 512]
            out.extend([memo[key(current := x)] for x in block])
    return out, len(memo)


def compact(fn, items, key=None):
    """Group equal keys, evaluate first representatives, then expand in order."""
    if key is None:
        values = dict.fromkeys(items)
        for x in values:
            values[x] = fn(x)
        return [values[x] for x in items], len(values)

    # Each position points to the first original item with the same key.
    # Only the first positions need answers. Replay uses integer list indices.
    first = {}
    n = len(items)
    positions = list(map(first.setdefault, map(key, items), range(n)))
    if len(positions) != n:
        raise RuntimeError("projection or dictionary lookup raised StopIteration")
    answers = [None] * n
    for i in first.values():
        answers[i] = fn(items[i])
    calls = len(first)
    del first
    return [answers[i] for i in positions], calls
