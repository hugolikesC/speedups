"""Propagate exact changes through the target ancestors of a fixed DAG."""

from heapq import heapify, heappop, heappush
from operator import itemgetter


def _links(initial, nodes, targets):
    """Mark target ancestors and build reverse edges in a single backward pass."""
    base = len(initial)
    end = max(base, max(targets, default=-1) + 1)
    links = [None] * end
    for t in targets:
        links[t] = [end]  # Virtual last node for refreshing the output tuple.
    for i in range(end - 1, base - 1, -1):
        if links[i] is None:
            continue
        for p in nodes[i - base][1]:
            group = links[p]
            if group is None:
                links[p] = [i]
            elif group[-1] != i:
                # Repeated parents still occur in the callback's argument list.
                group.append(i)
    return links


def _compact(initial, nodes, targets, links):
    """Renumber a small reachable subset without preserving large index gaps."""
    base = len(initial)
    live = [i for i, group in enumerate(links) if group is not None]
    slot = dict(zip(live, range(len(live))))
    slot[len(links)] = len(live)
    inputs = {i: slot[i] for i in live if i < base}
    local = slot.__getitem__
    jobs = []
    for i in live[len(inputs):]:
        fn, parents = nodes[i - base]
        jobs.append((fn, tuple(map(local, parents))))
    return (tuple(map(initial.__getitem__, inputs)), jobs, tuple(map(local, targets)),
            [list(map(local, links[i])) for i in live], inputs)


class _Graph:
    def __init__(self, initial, nodes, targets):
        links = _links(initial, nodes, targets)
        self.remap = None
        if 2 * links.count(None) > len(links):
            initial, nodes, targets, links, self.remap = _compact(
                initial, nodes, targets, links)

        base = len(initial)
        end = len(links)
        self.inputs = links[:base]
        self.values = values = [None] * end
        self.jobs = jobs = [None] * end
        self.order = order = []
        self.pending = [False] * (end + 1)
        for i, value in enumerate(initial):
            if links[i]:
                values[i] = value

        # The cold pass also prepares direct unary and binary calls.
        for i in range(base, end):
            users = links[i]
            if not users:
                continue
            fn, parents = nodes[i - base]
            if not parents:
                values[i] = fn()
                continue
            first = parents[0]
            second = gather = None
            if len(parents) == 1:
                values[i] = fn(values[first])
            elif len(parents) == 2:
                second = parents[1]
                values[i] = fn(values[first], values[second])
            else:
                second = parents[1]
                gather = itemgetter(*parents)
                values[i] = fn(*gather(values))
            users.reverse()
            jobs[i] = i, fn, first, second, gather, users
            order.append(jobs[i])

        if len(targets) > 1:
            self.take = itemgetter(*targets)
        else:
            self.take = lambda v: tuple(map(v.__getitem__, targets))
        self.output = self.take(values)
        # A sweep needs evidence of work proportional to the index space.
        self.budget = max(8, (end + 15) // 16)

    def _sweep(self):
        # Before a node's turn its bit means queued. Afterward the same bit
        # says whether its output changed. An already processed heap prefix
        # has clear bits and has already queued all its affected successors.
        mark = self.pending
        values = self.values
        for i, fn, a, b, gather, _ in self.order:
            if not mark[i] and not mark[a]:
                if b is None:
                    continue
                if not mark[b] and (gather is None or not any(gather(mark))):
                    continue
            if b is None:
                new = fn(values[a])
            elif gather is None:
                new = fn(values[a], values[b])
            else:
                new = fn(*gather(values))
            old = values[i]
            mark[i] = old is not new and (type(old) is not type(new) or old != new)
            values[i] = new
        self.pending = [False] * len(mark)
        self.output = self.take(values)
        return self.output

    def apply(self, edits):
        if not edits:
            return self.output
        index = self.remap
        if index is not None:
            edits = {index[i]: value for i, value in edits.items() if i in index}

        # Install every changed input before any callback can run.
        values, inputs = self.values, self.inputs
        changed = []
        for i, new in edits.items():
            if not inputs[i]:
                continue
            old = values[i]
            if old is new or (type(old) is type(new) and old == new):
                continue
            values[i] = new
            changed.append(i)
        if not changed:
            return self.output

        mark = self.pending
        budget = self.budget
        if len(changed) >= budget:
            for i in changed:
                mark[i] = True
            return self._sweep()

        heap = []
        for i in changed:
            if len(inputs[i]) >= budget:
                # Every distinct child of this input is due. Existing explicit
                # marks and changed inputs can coexist at the start of a sweep.
                for p in changed:
                    mark[p] = True
                return self._sweep()
            for child in inputs[i]:
                if not mark[child]:
                    mark[child] = True
                    heap.append(child)
        if len(heap) >= budget:
            return self._sweep()

        heapify(heap)
        jobs = self.jobs
        end = len(jobs)
        while heap:
            i = heappop(heap)
            mark[i] = False
            while i != end:
                _, fn, a, b, gather, users = jobs[i]
                if b is None:
                    new = fn(values[a])
                elif gather is None:
                    new = fn(values[a], values[b])
                else:
                    new = fn(*gather(values))
                old = values[i]
                if old is new or (type(old) is type(new) and old == new):
                    break
                values[i] = new
                if len(users) == 1:
                    child = users[0]
                    if not heap or child < heap[0]:
                        # Next in order, so bypass a matching push and pop.
                        i = child
                        continue
                    if not mark[child]:
                        mark[child] = True
                        heappush(heap, child)
                else:
                    # Count this completed branch against the sweep threshold.
                    budget -= 1
                    if len(users) >= budget:
                        for child in users:
                            mark[child] = True
                        return self._sweep()
                    for child in users:
                        if not mark[child]:
                            mark[child] = True
                            heappush(heap, child)
                    if len(heap) >= budget:
                        return self._sweep()
                break
            else:
                self.output = self.take(values)
        return self.output


def make(initial, nodes, targets):
    """Initialize one independent graph. The first apply({}) returns its cold result."""
    return _Graph(initial, nodes, targets)
