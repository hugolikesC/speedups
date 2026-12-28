"""Finite-domain execution for pure functions and watched fields."""
from __future__ import annotations

from operator import itemgetter

from .accelerator import Program, _fresh, _stamp

_OCTETS = tuple(range(256))


def _translation(values):
    table = bytearray(256)
    delete = bytearray()
    for i, value in enumerate(values):
        if value is None:
            delete.append(i)
        elif type(value) is int:
            table[i] = value
        else:
            raise TypeError("a byte result must be a plain integer or None")
    return bytes(table), bytes(delete)


class _Gather:
    """Assemble and verify the actual reply inside Program's transaction."""

    __slots__ = ("items", "k", "binary", "verify", "keep", "last", "lookup", "drop")

    def __init__(self, engine, size, k, binary):
        self.k, self.binary, self.verify = k, binary, engine.verify
        self.keep = engine.strategy != "direct" and size <= engine.capacity
        self.items = None
        self.clear()

    def clear(self):
        self.last = self.lookup = self.drop = None

    def encode(self, values):
        items = self.items
        if self.binary:
            if self.last is values:
                table, drop = self.lookup, self.drop
            else:
                table, drop = _translation(values)
                if self.keep:
                    self.last, self.lookup, self.drop = values, table, drop
            result = items.translate(table, drop)
            if self.verify:
                expected = bytes(values[i] for i in items if values[i] is not None)
                if result != expected:
                    raise AssertionError("translation differs from direct byte selection")
            return result

        if self.k is not None and self.last is not values:
            for score in values:
                if type(score) is not int:
                    raise TypeError("top needs plain integer scores throughout the domain")
            if self.keep:
                self.last = values

        if len(items) > 1:
            selected = itemgetter(*items)(values)
        elif items:
            selected = (values[items[0]],)
        else:
            selected = ()
        result = _fresh(selected, self.k)
        if self.verify:
            if self.k is None:
                expected = tuple(values[i] for i in items)
            else:
                order = sorted(range(len(items)), key=lambda i: (-values[items[i]], i))
                expected = tuple(order[:self.k])
            if _stamp(expected) != _stamp(result):
                raise AssertionError("lookup differs from direct selection")
        return result


class Domain:
    """An independent terminal operating on a specified dense set of IDs."""

    __slots__ = ("_program", "_domain", "_output", "_count")

    def __init__(self, source, size, binary=False):
        if source._busy:
            raise RuntimeError("program is already in use")
        if source._output is not None:
            raise ValueError("emit is terminal")
        if binary and source._k is not None:
            raise ValueError("bytes cannot follow top")
        if type(size) is not int:
            raise TypeError("size must be a plain integer")
        if size < 1:
            raise ValueError("size must be positive")
        self._domain = _OCTETS if size == 256 else tuple(range(size))
        self._output = _Gather(source._engine, size, source._k, binary)
        self._program = Program(source._engine, (source._first, source._key),
                                source._fields, source._steps, output=self._output)
        self._count = 0

    @property
    def size(self):
        return len(self._domain)

    @property
    def fields(self):
        return self._program.fields

    @property
    def stats(self):
        """Requested positions and work done to maintain the full domain."""
        return self._program.stats._replace(inputs=self._count)

    def clear(self):
        self._program.clear()
        self._count = 0

    def reset(self):
        self._program.reset()
        self._count = 0

    def apply(self, items, changes=None):
        """Translate bytes or gather from a table, then commit changed fields."""
        if self._program._busy:
            raise RuntimeError("program is already in use")
        output = self._output
        if output.binary:
            if type(items) is not bytes:
                raise TypeError("expected plain bytes")
        else:
            if type(items) is not tuple:
                raise TypeError("expected a plain tuple of integer keys")
            if output.k is not None and len(items) < output.k:
                raise ValueError("fewer items than k")
            size = len(self._domain)
            for item in items:
                if type(item) is not int:
                    raise TypeError("keys must be plain integers")
                if item < 0 or item >= size:
                    raise ValueError("key outside the declared domain")
        output.items = items
        try:
            reply = self._program.apply(self._domain, changes)
            self._count = len(items)
            return reply
        finally:
            # A single large request must not become part of the retained table.
            output.items = None

    __call__ = apply
