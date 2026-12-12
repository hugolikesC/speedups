"""Matched direct baselines for pure acyclic requests. No dependency tracking."""


class _Engine:
    __slots__ = ("state", "read", "count", "compute", "keep", "memo", "__weakref__")

    def __init__(self, initial, count, compute, keep):
        self.state = list(initial)
        self.read = self.state.__getitem__
        self.count = count
        self.compute = compute
        self.keep = keep
        self.memo = None

    def apply(self, edits, requests):
        memo = self.memo
        if edits:
            state = self.state
            pending = edits.items()
            if memo is not None:
                # Skip equal replacements until the first real edit. Then
                # discard everything and finish the very same iterator.
                pending = iter(pending)
                for i, value in pending:
                    old = state[i]
                    if old is not value and (type(old) is not type(value) or old != value):
                        memo = self.memo = None
                        state[i] = value
                        break
            for i, value in pending:
                state[i] = value

        if not requests:
            return ()
        if memo is None:
            memo = [...] * self.count
            if self.keep:
                self.memo = memo
        compute, read = self.compute, self.read

        def ask(q):
            answer = memo[q]
            if answer is ...:
                memo[q] = answer = compute(q, read, ask)
            return answer

        try:
            out = []
            for q in requests:
                answer = memo[q]
                if answer is ...:
                    memo[q] = answer = compute(q, read, ask)
                out.append(answer)
            return tuple(out)
        finally:
            ask = None  # Break the recursive function's closure cycle now.


def simple(initial, count, compute):
    """Start with a fresh memo on every nonempty request frame."""
    return _Engine(initial, count, compute, False)


def retained(initial, count, compute):
    """Share the entire memo until any input actually changes."""
    return _Engine(initial, count, compute, True)
