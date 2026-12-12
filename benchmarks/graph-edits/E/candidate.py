"""Exact incremental DAG evaluation with sparse and full topological levels."""

from operator import itemgetter


# A job holds (callback, first, second, targeted, adjacent, jumps, tail).
# The last three slots are populated as later consumers are discovered.
_ADJACENT, _JUMPS, _TAIL = 4, 5, 6


def _flush_prefix(order, cutoff, jobs, dest):
    """Deliver adjacent notices deferred up to the first unchanged result."""
    for i in order:
        if i == cutoff:
            break
        dest.update(jobs[i][_ADJACENT])


class _Graph:
    def __init__(self, initial, nodes, targets):
        m = len(initial)
        n = max(m, max(targets, default=-1) + 1)
        values = list(initial) + [None] * (n - m)
        wanted = bytearray(n)
        for t in targets:
            wanted[t] = 1

        # Backward reachability also tells us where a value has just one use.
        uses = [0] * n
        for i in range(n - 1, m - 1, -1):
            if uses[i] or wanted[i]:
                for p in nodes[i - m][1]:
                    uses[p] += 1

        # A negative level denotes a subgraph with no input dependency.
        level = [0] * m + [-1] * (n - m)
        jobs = [[None, None, None, wanted[i], [], None, None] for i in range(m)]
        jobs.extend([None] * (n - m))
        members = [[]]  # level zero contains only inputs
        ready = [set(), set()]  # includes an empty queue after the last level
        for i in range(m, n):
            if not (uses[i] or wanted[i]):
                continue
            fn, parents = nodes[i - m]
            if not parents:
                values[i] = fn()
                continue

            # Initialize and prepare the argument lookup without comparing
            # callbacks. Wide gathers preserve argument order and duplicates.
            if len(parents) == 1:
                a, b = parents[0], None
                h = level[a]
                values[i] = fn(values[a])
                if h > 0 and uses[a] == 1:
                    # The previous job can run this unary step directly.
                    level[i] = h
                    job = jobs[i] = jobs[a]
                    if job[_TAIL] is None:
                        job[_TAIL] = []
                    job[_TAIL].append((i, fn, wanted[i]))
                    continue
            elif len(parents) == 2:
                a, b = parents
                h = max(level[a], level[b])
                values[i] = fn(values[a], values[b])
            else:
                a, b = None, itemgetter(*parents)
                h = max(b(level))
                values[i] = fn(*b(values))

            if h < 0:
                continue
            depth = level[i] = h + 1
            if depth == len(members):
                members.append([])
                ready.append(set())
            members[depth].append(i)
            jobs[i] = [fn, a, b, wanted[i], [], None, None]
            for p in parents:
                origin = jobs[p]
                if origin is None:  # static parent
                    continue
                if level[p] == h:
                    # Repeated arguments need only one notification.
                    adjacent = origin[_ADJACENT]
                    if not adjacent or adjacent[-1] != i:
                        adjacent.append(i)
                elif origin[_JUMPS] is None:
                    origin[_JUMPS] = [(ready[depth], i)]
                elif origin[_JUMPS][-1][1] != i:
                    origin[_JUMPS].append((ready[depth], i))

        self._input_count = m
        self._first = ready[1]
        self._layers = list(zip(ready[1:], members[1:], ready[2:]))
        self._jobs = jobs
        self._values = values
        self._targets = targets
        self._pick = itemgetter(*targets) if len(targets) > 1 else None
        self._answer = tuple(values[t] for t in targets)

    def apply(self, edits):
        """Commit one frame, settle each affected job once and read the targets."""
        if not edits:
            return self._answer
        values = self._values
        jobs = self._jobs
        changed = jumped = False
        # A complete replacement can activate the first level directly.
        # An equal edit retracts that shortcut in dictionary iteration order.
        full = len(edits) == self._input_count
        for i, value in edits.items():
            old = values[i]
            if value is old or (type(value) is type(old) and value == old):
                if full:
                    _flush_prefix(edits, i, jobs, self._first)
                    full = False
                continue
            values[i] = value
            _, _, _, target, adjacent, jumps, _ = jobs[i]
            if target:
                changed = True
            if not full and adjacent:
                self._first.update(adjacent)
            if jumps:
                jumped = True
                for bucket, child in jumps:
                    bucket.add(child)

        for ready, members, following in self._layers:
            if not (full or ready):
                if not jumped:
                    break
                continue
            # Every job has a parent in the preceding level. If that entire
            # level changed, we need no per-edge notices for adjacent jobs.
            full = full or len(ready) == len(members)
            active = members if full else ready
            for i in active:
                fn, a, b, target, adjacent, jumps, tail = jobs[i]
                if b is None:
                    value = fn(values[a])
                elif a is None:
                    value = fn(*b(values))
                else:
                    value = fn(values[a], values[b])
                old = values[i]
                stable = value is old or (type(value) is type(old) and value == old)
                if not stable:
                    values[i] = value
                    if target:
                        changed = True
                    if tail:
                        for k, unary, output in tail:
                            value = unary(value)
                            old = values[k]
                            if value is old or (
                                type(value) is type(old) and value == old
                            ):
                                stable = True
                                break
                            values[k] = value
                            if output:
                                changed = True

                if stable:
                    if full:
                        # The first cutoff cancels the broadcast. Recover
                        # notices for the changed prefix without reevaluation.
                        _flush_prefix(members, i, jobs, following)
                        full = False
                    continue
                if not full and adjacent:
                    following.update(adjacent)
                if jumps:
                    jumped = True
                    for bucket, child in jumps:
                        bucket.add(child)
            ready.clear()

        if changed:
            if self._pick is None:
                self._answer = (values[self._targets[0]],)
            else:
                self._answer = self._pick(values)
        return self._answer


def make(initial, nodes, targets):
    """Initialize a fixed graph for successive input replacements."""
    return _Graph(initial, nodes, targets)
