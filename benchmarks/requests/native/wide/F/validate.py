"""Check one wide conditional-query stream and return all reference answers."""


def _index(i, limit, role):
    if type(i) is not int:
        raise TypeError(f"{role} requires a plain integer index")
    if not 0 <= i < limit:
        raise ValueError(f"{role} index out of range")


def _scalar(x, role):
    if x is None:
        return
    if type(x) is int:
        if not -(10**18) <= x <= 10**18:
            raise ValueError(f"{role} outside the integer range")
    elif type(x) is bytes or type(x) is str:
        if len(x) > 2048:
            raise ValueError(f"{role} longer than 2048 units")
    else:
        raise TypeError(f"{role} must be a plain int, str, bytes or None")


def _check_stream(initial, count, compute, frames):
    if type(initial) is not tuple or type(count) is not int:
        raise TypeError("expected a plain input tuple and a plain integer count")
    if not callable(compute) or type(frames) is not list:
        raise TypeError("expected a callable and a plain list of frames")
    if not 1100 <= len(initial) <= 16_384 or not 1100 <= count <= 16_384:
        raise ValueError("inputs and questions must each number 1100 to 16384")
    if not 64 <= len(frames) <= 160:
        raise ValueError("expected 64 to 160 frames")
    for x in initial:
        _scalar(x, "input")
    total = 0
    for t, frame in enumerate(frames):
        if type(frame) is not tuple:
            raise TypeError(f"frame {t} must be a plain tuple")
        if len(frame) != 2:
            raise ValueError(f"frame {t} must contain edits and requests")
        edits, requests = frame
        if type(edits) is not dict or type(requests) is not tuple:
            raise TypeError(f"frame {t} needs a plain edit dict and request tuple")
        total += len(requests)
        if len(requests) > 256 or total > 20_000:
            raise ValueError(f"too many requests at frame {t}")
        for i, x in edits.items():
            _index(i, len(initial), "edit")
            _scalar(x, "replacement")
        for q in requests:
            _index(q, count, "request")
    if total < 1800:
        raise ValueError("fewer than 1800 individual requests")


class _Replay:
    def __init__(self, initial, compute):
        self.inputs = list(initial)
        self.compute = compute
        self.memo = {}
        self.remaining = 80_000
        self.failed = False

    def read(self, i):
        try:
            _index(i, len(self.inputs), "read")
        except (TypeError, ValueError):
            self.failed = True
            raise
        return self.inputs[i]

    def visit(self, q, room):
        # Height counts this call and the longest actually selected child path.
        entry = self.memo.get(q)
        if room == 0 or (entry is not None and entry[1] > room):
            raise ValueError("a selected path exceeds 24 compute calls")
        if entry is not None:
            return entry
        # Every edge descends strictly, so an unfinished question cannot recur.
        if not self.remaining:
            raise ValueError("more than 80000 reached question and frame pairs")
        self.remaining -= 1
        height = 1

        def ask(child):
            nonlocal height
            try:
                _index(child, q, "ask")
                value, below = self.visit(child, room - 1)
            except (TypeError, ValueError):
                self.failed = True
                raise
            height = max(height, 1 + below)
            return value

        try:
            answer = self.compute(q, self.read, ask)
        except Exception as exc:
            if self.failed and isinstance(exc, (TypeError, ValueError)):
                raise
            raise ValueError(f"compute failed for question {q}") from exc
        if self.failed:
            raise ValueError("compute caught a failed read or ask")
        _scalar(answer, "answer")
        entry = answer, height
        self.memo[q] = entry
        return entry

    def frame(self, edits, requests):
        self.memo.clear()
        for i, value in edits.items():
            self.inputs[i] = value
        return tuple(self.visit(q, 24)[0] for q in requests)


def validate(sample) -> list[tuple]:
    """Check (initial, count, compute, frames) and replay only reached questions."""
    if type(sample) is not tuple:
        raise TypeError("sample must be a plain tuple")
    if len(sample) != 4:
        raise ValueError("expected initial, count, compute and frames")
    initial, count, compute, frames = sample
    _check_stream(initial, count, compute, frames)
    replay = _Replay(initial, compute)
    replies = []
    for t, (edits, requests) in enumerate(frames):
        try:
            replies.append(replay.frame(edits, requests))
        except (TypeError, ValueError) as exc:
            raise type(exc)(f"frame {t} failed because {exc}") from exc
    return replies
