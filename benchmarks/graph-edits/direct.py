"""Full evaluation of every node or exactly the ancestors of requested targets."""
from operator import itemgetter


def _plan(initial, nodes, targets, prune):
    first = len(initial)
    required = set(targets)
    if prune:
        for offset in reversed(range(len(nodes))):
            if first + offset in required:
                required.update(nodes[offset][1])
    operations = []
    for j, (fn, deps) in enumerate(nodes, start=first):
        if not prune or j in required:
            operations.append((j, fn, deps))
    return operations


class Full:
    prune = False

    def __init__(self, initial, nodes, targets):
        self.steps = _plan(initial, nodes, targets, self.prune)
        self.values = [*initial, *([None] * len(nodes))]
        self.targets = targets

    def apply(self, edits):
        slots = self.values
        for i, x in edits.items():
            slots[i] = x
        for index, fn, args in self.steps:
            slots[index] = fn(*[slots[i] for i in args])
        return tuple(slots[i] for i in self.targets)


class Reachable:
    """Specialize common arities and evaluate reachable nodes once per frame."""

    def __init__(self, initial, nodes, targets):
        self.values = list(initial) + [None] * len(nodes)
        self.steps = []
        self.targets = targets
        self.project = itemgetter(*targets) if len(targets) > 1 else None
        for i, fn, args in _plan(initial, nodes, targets, True):
            count = len(args)
            a = args[0] if count else None
            b = args[1] if count > 1 else None
            c = args[2] if count > 2 else None
            gather = itemgetter(*args) if count > 3 else None
            self.steps.append((i, fn, count, a, b, c, gather))

    def apply(self, edits):
        slots = self.values
        for i, x in edits.items():
            slots[i] = x
        for i, fn, count, a, b, c, gather in self.steps:
            if count == 1:
                slots[i] = fn(slots[a])
            elif count == 2:
                slots[i] = fn(slots[a], slots[b])
            elif count == 3:
                slots[i] = fn(slots[a], slots[b], slots[c])
            elif count:
                slots[i] = fn(*gather(slots))
            else:
                slots[i] = fn()
        if self.project is not None:
            return self.project(slots)
        return (slots[self.targets[0]],) if self.targets else ()
