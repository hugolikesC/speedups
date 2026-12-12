"""Incremental evaluation of fixed, pure calculation graphs."""

from itertools import chain, compress
from operator import itemgetter

__all__ = ("Graph", "EditGraph")


class _Ref:
    """Identity alone names a slot. Only the issuing graph knows its role."""

    __slots__ = ()


def _scalar(value):
    kind = type(value)
    if kind is int:
        if not -(1 << 63) <= value < 1 << 63:
            raise ValueError("integer outside signed 64-bit range")
    elif value is not None and kind is not str and kind is not bytes:
        raise TypeError("expected a plain int, str, bytes or None")
    return value


def _reference(ref):
    if type(ref) is not _Ref:
        raise TypeError("expected a reference returned by input() or call()")


class Graph:
    """Declare a fixed computation using graph-local handles.

    Use plain signed 64-bit integers, str, bytes or None. Operations must
    be pure and total and return values in that same domain. Equal values
    of the same type must be interchangeable.
    """

    def __init__(self):
        self._inputs = {}
        self._nodes = {}

    def input(self, value):
        """Create a distinct replaceable source with this initial value."""
        ref = _Ref()
        self._inputs[ref] = _scalar(value)
        return ref

    def _check(self, refs):
        for ref in refs:
            _reference(ref)
            if ref not in self._inputs and ref not in self._nodes:
                raise ValueError("reference does not belong to this graph")

    def call(self, fn, *references):
        """Declare fn(*values) without evaluating it."""
        if not callable(fn):
            raise TypeError("expected a callable")
        self._check(references)
        ref = _Ref()
        self._nodes[ref] = fn, references
        return ref

    def plan(self, *targets):
        """Return immutable (initial, nodes, targets) with inputs numbered first."""
        self._check(targets)
        slots = {r: i for i, r in enumerate(chain(self._inputs, self._nodes))}
        nodes = tuple((fn, tuple(slots[r] for r in parents))
                      for fn, parents in self._nodes.values())
        return tuple(self._inputs.values()), nodes, tuple(slots[r] for r in targets)

    def compile(self, *targets):
        """Compute initial values and return a new independent runner.

        Pass a dictionary of input handles to replacements to runner.apply().
        It returns a tuple in target order. Use apply({}) for the initial answer.
        """
        initial, nodes, slots = self.plan(*targets)
        inputs = {r: i for i, r in enumerate(self._inputs)}
        return _Runner(EditGraph(initial, nodes, slots), inputs)


class _Runner:
    __slots__ = ("_graph", "_inputs")

    def __init__(self, graph, inputs):
        self._graph = graph
        self._inputs = inputs

    def apply(self, edits):
        """Validate a plain dictionary of input replacements before applying it."""
        if type(edits) is not dict:
            raise TypeError("expected a plain dictionary of input replacements")
        indexed = {}
        for ref, value in edits.items():
            _reference(ref)
            slot = self._inputs.get(ref)
            if slot is None:
                raise ValueError("edits require an input present at compilation")
            indexed[slot] = _scalar(value)
        return self._graph._dispatch(indexed)


class EditGraph:
    """Evaluate a trusted integer-indexed plan, such as Graph.plan().

    Input indices start at zero, then nodes follow in declaration order.
    Each node is (callable, tuple_of_earlier_indices). Keep the plan fixed.
    Construction trusts the topology, target indices and all scalar values.
    Operations must satisfy the Graph contract. Use one caller at a time.
    """

    __slots__ = ("_size", "_engine")

    def __init__(self, initial, nodes, targets):
        self._size = len(initial)
        self._engine = _Engine(initial, nodes, targets)

    def apply(self, edits):
        """Check input indices, trust replacement values and return all targets.

        Pass a plain dict of input indices to values. After a callback raises,
        discard this evaluator and start with a new one.
        """
        if type(edits) is not dict:
            raise TypeError("expected a plain dictionary of input replacements")
        size = self._size
        for index in edits:
            if type(index) is not int:
                raise TypeError("expected a plain integer input index")
            if not 0 <= index < size:
                raise IndexError("input index out of range")
        return self._dispatch(edits)

    def _dispatch(self, edits):
        engine = self._engine
        if engine is None:
            raise RuntimeError("graph is already running or a previous evaluation failed")
        # Restore access only after a complete update. A callback can fail
        # after a partial write, when the cached answers are no longer valid.
        self._engine = None
        result = engine.apply(edits)
        self._engine = engine
        return result


# Scheduling core from benchmarks/graph-edits/F/candidate.py.
_EVENTS, _SELECT, _FULL = 0, 1, 2


def _output(targets):
    if len(targets) > 1:
        return itemgetter(*targets)
    if targets:
        index = targets[0]
        return lambda values: (values[index],)
    return lambda values: ()


def _run(plan, values):
    for index, fn, a, b, _, _ in plan:
        if b is None:
            values[index] = fn(values[a])
        elif a is not None:
            values[index] = fn(values[a], values[b])
        else:
            values[index] = fn(*b(values))


def _descendants(plan, nodes, m):
    """One selector byte per instruction, packed in a single integer per input."""
    masks = [0] * (m + len(nodes))
    bit = 1
    for index, _, _, _, _, _ in reversed(plan):
        mask = masks[index] | bit
        masks[index] = 0
        for parent in nodes[index - m][1]:
            masks[parent] = masks[parent] | mask if masks[parent] else mask
        bit <<= 8
    return masks[:m]


class _Engine:
    def __init__(self, initial, nodes, targets):
        m = len(initial)
        self.values = values = list(initial) + [None] * len(nodes)
        self.collect = _output(targets)
        # Fall back to linear storage before large masks become impractical.
        wide = len(nodes) * len(values) > 2 ** 24
        emit = [0] * len(values)
        for index in targets:
            emit[index] = 1  # The low bit requests a fresh result tuple.

        # The biggest event bit is the earliest instruction. Index by
        # bit_length(), leaving slots 0 and 1 for empty and output-only masks.
        order = [None, None]
        bit = 2
        for i in range(len(values) - 1, m - 1, -1):
            children = emit[i]
            if not children:
                continue
            fn, parents = nodes[i - m]
            if not parents:
                values[i] = fn()
                continue
            for k in parents:
                emit[k] = emit[k] | bit if emit[k] else bit
            if len(parents) == 1:
                a, b = parents[0], None
            elif len(parents) == 2:
                a, b = parents
            else:
                a, b = None, itemgetter(*parents)
            order.append((i, fn, a, b, bit, children))
            # In the large-graph fallback only zero versus nonzero matters.
            if not wide:
                bit <<= 1

        self.inputs = emit[:m]
        self.live = sum(bool(mask) for mask in self.inputs)
        self.order = order
        self.plan = order[:1:-1]
        self.nodes = None if wide else nodes
        self.reach = None
        self.trigger = None
        self.last_mask = 0
        self.last_plan = None
        self.modes = None if wide else [_EVENTS] * (m.bit_length() + 1)
        _run(self.plan, values)
        self.result = self.collect(values)

    def _sweep(self, active, group):
        _run(active, self.values)
        result = self.collect(self.values)
        # With stable targets, intermediate equality may save work.
        # Try events again next time this group occurs.
        if self.modes is not None and all(
            a is b or (type(a) is type(b) and a == b)
            for a, b in zip(result, self.result)
        ):
            self.modes[group] = _EVENTS
        self.result = result
        return result

    def _select(self, keys):
        # Build the transitive index only if edits of a busy size vary.
        if self.reach is None:
            self.reach = _descendants(self.plan, self.nodes, len(self.inputs))
            self.nodes = None
            self.trigger = self.last_plan = None

        selected = 0
        for k in keys:
            selected |= self.reach[k]
        count = selected.bit_count()
        n = len(self.plan)
        if 12 * count <= n:
            return None  # Sparse exception. Use events after all.
        if 8 * count >= 7 * n:
            return self.plan
        if selected != self.last_mask:
            self.last_mask = selected
            self.last_plan = None
            return compress(self.plan, selected.to_bytes(n, "big"))
        if self.last_plan is None:
            self.last_plan = tuple(compress(self.plan, selected.to_bytes(n, "big")))
        return self.last_plan

    def apply(self, edits):
        """Apply one simultaneous input edit and return every target in order."""
        if not edits:
            return self.result
        values = self.values
        emit = self.inputs
        group = len(edits).bit_length()
        bulk = self.modes is None or self.modes[group] == _FULL
        keys = []
        items = iter(edits.items())
        for k, new in items:
            old = values[k]
            if old is new or (type(old) is type(new) and old == new):
                continue
            values[k] = new
            if emit[k]:
                keys.append(k)
                # A learned full pass can copy the remaining edits directly.
                if bulk and len(keys) == 8:
                    for j, x in items:
                        values[j] = x
                    return self._sweep(self.plan, group)
        if not keys:
            return self.result

        # Learn by the number of effective edits, grouped by powers of two.
        group = len(keys).bit_length()
        mode = _FULL if self.modes is None else self.modes[group]
        plan = self.plan
        if mode == _FULL:
            return self._sweep(plan, group)

        pending = 0
        if mode == _SELECT:
            if self.trigger is not None:
                for k in keys:
                    pending |= emit[k]
                if pending == self.trigger:
                    return self._sweep(self.last_plan, group)
            active = self._select(keys)
            if active is not None:
                return self._sweep(active, group)

        if not pending:
            for k in keys:
                pending |= emit[k]
        seed = pending
        order = self.order
        visited = []
        stopped = 0
        while pending > 1:
            op = order[pending.bit_length()]
            visited.append(op)
            i, fn, a, b, bit, children = op
            if b is None:
                new = fn(values[a])
            elif a is not None:
                new = fn(values[a], values[b])
            else:
                new = fn(*b(values))
            old = values[i]
            if old is new or (type(old) is type(new) and old == new):
                pending ^= bit
                stopped += 1
                continue
            values[i] = new
            pending = children if pending == bit else (pending ^ bit) | children

            # If a broad edit stays broad, finish directly from the earliest
            # pending instruction. No already executed node needs to run twice.
            if len(visited) == 16 and stopped < 3 and 5 * len(keys) >= 4 * self.live:
                self.modes[group] = _FULL
                if pending > 1:
                    _run(order[pending.bit_length():1:-1], values)
                self.result = self.collect(values)
                return self.result

        if pending:
            self.result = self.collect(values)
        ran = len(visited)
        if ran * 10 > len(plan) and 3 * stopped <= ran:
            dense = ran * 5 > len(plan) * 4 and len(keys) * 5 >= 4 * self.live
            self.modes[group] = _FULL if dense else _SELECT
            # No equality cut means we saw every possible descendant. This
            # topological plan is safe for the same initial set of events.
            if not dense and not stopped and self.reach is None:
                self.trigger = seed
                self.last_plan = visited
        return self.result
