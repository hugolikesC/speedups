"""Build an ordered calculation graph with local handles instead of slot numbers."""
from itertools import chain

__all__ = ("Graph",)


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
    """Declare inputs and pure operations in dependency order."""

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

    def compile(self, factory, *targets):
        """Bind the current graph and ordered targets to one new engine."""
        initial, nodes, slots = self.plan(*targets)
        inputs = {r: i for i, r in enumerate(self._inputs)}
        engine = factory(initial, nodes, slots)
        if not callable(getattr(engine, "apply", None)):
            raise TypeError("factory must return an engine with apply(edits)")
        return _Runner(engine, inputs, len(slots))


class _Runner:
    def __init__(self, engine, inputs, width):
        self._engine = engine
        self._inputs = inputs
        self._width = width

    def apply(self, edits):
        """Validate the entire batch, then send a new integer-keyed dictionary."""
        if not isinstance(edits, dict):
            raise TypeError("expected a dictionary of input replacements")
        indexed = {}
        for ref, value in edits.items():
            _reference(ref)
            slot = self._inputs.get(ref)
            if slot is None:
                raise ValueError("edits require an input present at compilation")
            indexed[slot] = _scalar(value)
        answer = self._engine.apply(indexed)
        if type(answer) is not tuple or len(answer) != self._width:
            raise TypeError("engine must return a tuple with one value per target")
        return answer
