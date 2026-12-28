"""Online pure maps with branch-sensitive invalidation and output cutoffs."""

from itertools import islice


class _Memo(dict):
    """Only a miss crosses into Python during a mapped dictionary lookup."""

    def __init__(self, evaluate):
        self.evaluate = evaluate

    def __missing__(self, key):
        value = self.evaluate(key)
        self[key] = value
        return value


class _Watch:
    def __init__(self, score, initial):
        # Move a value into a cell only on its first read. Untouched fields
        # require neither a subscriber set nor a first-touch mark.
        unseen = self.unseen = initial.copy()
        cells = self.cells = _Memo(lambda name: [unseen.pop(name), set(), False])
        trace = self.trace = []

        def read(name):
            cell = cells[name]
            if not cell[2]:
                cell[2] = True
                trace.append(cell)
            return cell[0]

        self.read = read
        self.score = score
        self.links = {}

    def evaluate(self, key):
        raw = self.score(key, self.read)
        trace = self.trace
        if trace:
            for cell in trace:
                cell[1].add(key)
                cell[2] = False
            self.links[key] = tuple(trace)
            trace.clear()
        return raw

    def invalidate(self, changes, cache, repeat):
        old = {}
        for name, value in changes.items():
            cell = self.cells.get(name)
            if cell is None:
                self.unseen[name] = value
                continue
            if cell[0] == value:
                continue
            cell[0] = value
            waiting = cell[1]
            # Remove all links immediately. A second changed field cannot
            # invalidate the same entry again. No scoring until this finishes.
            for key in waiting:
                for owner in self.links.pop(key):
                    if owner is not cell:
                        owner[1].remove(key)
                previous = cache.pop(key)
                if repeat:
                    old[key] = previous
            waiting.clear()
        return old

    def restrict(self, keep):
        # Rebuild on overflow so a large temporary frame leaves no large sets.
        for cell in self.cells.values():
            cell[1].clear()
        links = {}
        for key in keep:
            owners = self.links.get(key)
            if owners:
                links[key] = owners
                for cell in owners:
                    cell[1].add(key)
        self.links = links


def _select(values, k):
    if k is None:
        return values
    indices = range(len(values))
    if k == 1:
        return (max(indices, key=values.__getitem__),)
    return tuple(sorted(indices, key=values.__getitem__, reverse=True)[:k])


class _Engine:
    def __init__(self, score, post, initial, k, capacity):
        self.k = k
        self.capacity = capacity
        self.watch = None
        self.local_fields = None
        if initial is None:
            raw = score
        elif capacity:
            self.watch = _Watch(score, initial)
            raw = self.watch.evaluate
        else:
            # No dependency graph is needed for frame-local sharing.
            self.local_fields = initial.copy()
            read = self.local_fields.__getitem__

            def raw(key):
                return score(key, read)

        outputs = self.outputs = _Memo(post)
        self.cache = _Memo(lambda key: outputs[raw(key)])
        self.items = self.answer = self.members = self.tie_prefix = None
        self.all_present = True
        self.cut = None

    def _unchanged(self, old):
        if not old:
            return True
        members = self.members
        if members is None and not self.all_present:
            members = self.members = set(self.items)
        for key, before in old.items():
            if members is not None and key not in members:
                continue
            after = self.cache[key]  # Rebuild the trace even for equal outputs.
            if before == after:
                continue
            cut = self.cut
            if cut is None or before > cut or after > cut:
                return False
            if before == cut or after == cut:
                # At the boundary, the first occurrence decides whether
                # any copy of the changed key could take a winning position.
                if self.tie_prefix is None:
                    self.tie_prefix = set(self.items[:self.answer[-1] + 1])
                if key in self.tie_prefix:
                    return False
        return True

    def _trim_outputs(self):
        outputs = self.outputs
        if len(outputs) > self.capacity:
            # Make room for later misses without a full copy on each eviction.
            recent = list(islice(reversed(outputs.items()), (self.capacity + 1) // 2))
            outputs.clear()
            outputs.update(reversed(recent))

    def apply(self, items, changes):
        cache = self.cache
        cap = self.capacity
        if not cap:
            if self.local_fields is not None:
                self.local_fields.update(changes)
            values = tuple(map(cache.__getitem__, items))
            cache.clear()
            self.outputs.clear()
            return _select(values, self.k)

        repeat = self.items == items
        if changes:
            old = self.watch.invalidate(changes, cache, repeat)
            if repeat and self._unchanged(old):
                self._trim_outputs()
                return self.answer
        elif repeat:
            return self.answer

        if not repeat:
            # Filling an empty cache cannot leave any dormant keys behind.
            self.all_present = not cache
            self.members = None
        values = tuple(map(cache.__getitem__, items))
        answer = _select(values, self.k)
        if len(cache) > cap:
            # Every key in a retainable frame survives. For a larger frame
            # retain only distinct keys in its final capacity positions.
            keep = {key: cache[key] for key in items[-cap:]}
            cache.clear()
            cache.update(keep)
            self.all_present = True
            if self.watch is not None:
                self.watch.restrict(keep)
        self._trim_outputs()

        self.tie_prefix = None
        if len(items) <= cap:
            self.items = items
            self.answer = answer
            if self.k is not None:
                self.cut = values[answer[-1]]
        else:
            self.items = self.answer = self.cut = None
        return answer


def make(score, post, initial, k, capacity):
    """Build a private processor for one stream."""
    return _Engine(score, post, initial, k, capacity)
