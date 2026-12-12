"""A fixed reverse index for incremental evaluation of complete edit journals."""

from operator import itemgetter


class _Answers(dict):
    __slots__ = ("compute",)

    def __missing__(self, request):
        answer = self[request] = self.compute(request)
        return answer


def _sweep(fields, original):
    """Drop retired subscriptions, including those on never-edited fields."""
    for key in list(fields):
        cell = fields[key]
        if len(cell) == 2:
            if cell[1]:
                continue
            cell.pop()
        elif len(cell) > 2:
            cell[1:] = filter(None, cell[1:])
        if len(cell) == 1:
            old, value = original(key), cell[0]
            if old is value or (type(old) is type(value) and old == value):
                del fields[key]


def run(evaluate, initial, frames):
    """Cache every requested ID until an observed answer changes."""
    original = initial.get
    fields = {}
    find = fields.get
    answers = _Answers()
    token = None

    def read(key):
        # One lookup gives both the current value and its subscribers.
        cell = find(key)
        if cell is None:
            cell = fields[key] = [original(key), token]
        elif cell[-1] is not token:
            # All reads during one evaluation use the same token.
            cell.append(token)
        return cell[0]

    def compute(request):
        nonlocal token
        token = [request]
        return evaluate(request, read)

    answers.compute = compute
    previous = project = saved = positions = None
    retired, sweep_at = 0, 4096

    for delta, requests in frames:
        dirty = []
        for key, value in delta.items():
            cell = find(key)
            if cell is None:
                fields[key] = [value]
                continue
            old = cell[0]
            if old is value or (type(old) is type(value) and old == value):
                continue
            cell[0] = value
            # Popping the ID disables every other edge of that calculation.
            # A future evaluation receives a different token, even on equal output.
            if len(cell) == 2:
                subscriber = cell.pop()
                if subscriber:
                    q = subscriber.pop()
                    del answers[q]
                    dirty.append(q)
            elif len(cell) > 2:
                for subscriber in cell[1:]:
                    if subscriber:
                        q = subscriber.pop()
                        del answers[q]
                        dirty.append(q)
                del cell[1:]

        retired += len(dirty)
        # Reclaim dead edges in batches, or earlier if a few outputs touch
        # a growing number of distinct input keys.
        if retired and (retired > max(2048, 4 * len(answers))
                        or len(fields) > max(sweep_at, 16 * len(answers))):
            _sweep(fields, original)
            retired, sweep_at = 0, max(4096, 2 * len(fields))

        n = len(requests)
        if n < 2:
            if dirty:
                previous = project = saved = positions = None
            yield [answers[requests[0]]] if n else []
            continue

        if requests != previous:
            previous = requests.copy()
            positions = None
            project = itemgetter(*requests)
            saved = project(answers)
        elif dirty:
            # Sparse edits can patch an unchanged vector with unique IDs.
            sparse = n >= 64 and len(dirty) * 10 <= n
            if sparse and positions is None:
                positions = dict(zip(requests, range(n)))
            if sparse and len(positions) == n:
                if type(saved) is tuple:
                    saved = list(saved)
                for q in dirty:
                    i = positions.get(q)
                    if i is not None:
                        saved[i] = answers[q]
            else:
                saved = project(answers)
        yield list(saved)
