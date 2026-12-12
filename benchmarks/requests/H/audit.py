"""Full replay of nested questions, with a fresh memo for every frame."""


def _index(i, stop, role):
    if type(i) is not int:
        raise TypeError(f"{role} index must be a plain int")
    if not 0 <= i < stop:
        raise ValueError(f"{role} index out of range")


def _value(x, role, bounded):
    if x is None:
        return
    kind = type(x)
    if kind is int:
        if not -(10**18) <= x <= 10**18:
            raise ValueError(f"{role} integer out of range")
    elif kind is str or kind is bytes:
        if bounded and len(x) > 2048:
            raise ValueError(f"{role} exceeds 2048 bytes or characters")
    else:
        raise TypeError(f"{role} must be a plain int, str, bytes or None")


class _Frame:
    """Memo entries hold a completed answer and its longest live path in calls."""

    def __init__(self, inputs, compute, bounded):
        self.inputs = inputs
        self.compute = compute
        self.bounded = bounded
        self.memo = {}
        self.rejected = False

    def read(self, i):
        try:
            _index(i, len(self.inputs), "read")
        except (TypeError, ValueError):
            self.rejected = True
            raise
        return self.inputs[i]

    def visit(self, q, ancestors):
        if ancestors >= 24:
            raise ValueError("live path exceeds 24 calls")
        cached = self.memo.get(q)
        if cached is not None:
            # A hit saves execution, but the whole cached path is still live.
            if ancestors + cached[1] > 24:
                raise ValueError("live path exceeds 24 calls")
            return cached

        height = 1

        def ask(p):
            nonlocal height
            try:
                _index(p, q, "ask")
                answer, child_height = self.visit(p, ancestors + 1)
            except (TypeError, ValueError):
                self.rejected = True
                raise
            height = max(height, 1 + child_height)
            return answer

        try:
            result = self.compute(q, self.read, ask)
        except Exception as exc:
            if self.rejected:
                raise
            raise ValueError(f"compute failed for question {q}") from exc
        if self.rejected:
            raise ValueError("compute suppressed a rejected read or ask")
        _value(result, "answer", self.bounded)
        entry = result, height
        self.memo[q] = entry
        return entry


def _replay(sample, bounded):
    if type(sample) is not tuple:
        raise TypeError("sample must be a plain tuple")
    if len(sample) != 4:
        raise ValueError("expected (initial, count, compute, frames)")
    initial, count, compute, frames = sample
    if type(initial) is not tuple or type(frames) is not list:
        raise TypeError("expected a plain initial tuple and a plain frame list")
    if type(count) is not int or not callable(compute):
        raise TypeError("count must be a plain int and compute must be callable")
    if count < 0:
        raise ValueError("negative question count")
    if bounded:
        if not 60 <= len(initial) <= 800:
            raise ValueError("expected 60 to 800 inputs")
        if not 150 <= count <= 2000:
            raise ValueError("expected 150 to 2000 possible questions")
        if not 60 <= len(frames) <= 160:
            raise ValueError("expected 60 to 160 frames")

    for value in initial:
        _value(value, "input", bounded)
    inputs = list(initial)
    replies = []
    total = 0
    for t, frame in enumerate(frames):
        if type(frame) is not tuple:
            raise TypeError(f"frame {t} must be a plain tuple")
        if len(frame) != 2:
            raise ValueError(f"frame {t} must be an (edits, requests) pair")
        edits, requests = frame
        if type(edits) is not dict or type(requests) is not tuple:
            raise TypeError(f"frame {t} needs a plain dict and a plain tuple")
        total += len(requests)
        if bounded and len(requests) > 200:
            raise ValueError(f"frame {t} exceeds 200 requests")
        if bounded and total > 20_000:
            raise ValueError("more than 20000 requests")

        try:
            for i, value in edits.items():
                _index(i, len(inputs), "edit")
                _value(value, "replacement", bounded)
                inputs[i] = value
            current = _Frame(inputs, compute, bounded)
            answers = []
            for q in requests:
                _index(q, count, "request")
                answers.append(current.visit(q, 0)[0])
            replies.append(tuple(answers))
        except (TypeError, ValueError) as exc:
            error = TypeError if isinstance(exc, TypeError) else ValueError
            raise error(f"frame {t} failed because {exc}") from exc
    if bounded and total < 2000:
        raise ValueError("fewer than 2000 requests")
    return replies


def validate(sample) -> list[tuple]:
    """Return every ordered frame reply, allowing small and empty samples."""
    return _replay(sample, False)


def validate_workload(sample) -> list[tuple]:
    """Also enforce the study counts, request limits and per-value payload bound."""
    return _replay(sample, True)
