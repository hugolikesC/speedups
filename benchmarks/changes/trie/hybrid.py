"""Optional illustration of an active reverse index over the simple trie.

This uses the local candidate.py and is separate from the frozen candidate.
"""
from candidate import _answer


class _Watch:
    def __init__(self, state):
        self.state = state
        self.keys = set()

    def get(self, key):
        self.keys.add(key)
        return self.state.get(key)


def run(evaluate, initial, frames):
    state, roots, active, users = initial.copy(), {}, {}, {}
    for patch, requests in frames:
        for key, new in patch.items():
            old = state.get(key)
            if type(old) is type(new) and old == new:
                continue
            if new is None:
                state.pop(key, None)
            else:
                state[key] = new
            # Drop only active certificates. Historical branches survive.
            for request in users.pop(key, ()):
                _, keys = active.pop(request)
                for k in keys:
                    if k != key:
                        readers = users[k]
                        readers.remove(request)
                        if not readers:
                            del users[k]
        answers = []
        for request in requests:
            if request not in active:
                watch = _Watch(state)
                result = _answer(evaluate, request, watch, roots)
                # A hit traverses precisely its distinct keys. Before a miss
                # every probe belongs to the prefix of the real evaluation.
                active[request] = result, watch.keys
                for key in watch.keys:
                    users.setdefault(key, set()).add(request)
            answers.append(active[request][0])
        yield answers
