"""Exact, run-local memoization by a trie of observed dynamic read paths."""


_MISS = object()


class _Decision:
    __slots__ = ("key", "branches")

    def __init__(self, key):
        self.key = key
        self.branches = {}


def _answer(evaluate, request, state, roots):
    node = roots.get(request, _MISS)
    while type(node) is _Decision:
        value = state.get(node.key)
        node = node.branches.get((type(value), value), _MISS)
    if node is not _MISS:
        # Even None, False and 0 are distinct valid terminal answers.
        return node

    # An unseen branch requires a complete real evaluation. A repeated
    # read in this snapshot gives the same answer and keeps its first slot.
    trace = {}

    def read(key):
        value = state.get(key)
        trace[key] = value
        return value

    output = evaluate(request, read)
    table, token = roots, request
    for key, value in trace.items():
        node = table.get(token, _MISS)
        if node is _MISS:
            node = table[token] = _Decision(key)
        elif type(node) is not _Decision or node.key != key:
            raise ValueError("inconsistent read prefix")
        table, token = node.branches, (type(value), value)
    if token in table:
        raise ValueError("inconsistent terminal prefix")
    table[token] = output
    return output


def run(evaluate, initial, frames):
    """Yield one fresh answer list after each complete delta, with no lookahead.

    All inputs and outputs must meet the read-only deterministic evaluator
    contract. Every learned branch is retained until this run ends.
    """
    state = initial.copy()
    roots = {}
    for delta, requests in frames:
        for key, value in delta.items():
            if value is None:
                state.pop(key, None)
            else:
                state[key] = value
        recent = {}
        answers = []
        for request in requests:
            if request not in recent:
                recent[request] = _answer(evaluate, request, state, roots)
            answers.append(recent[request])
        yield answers
