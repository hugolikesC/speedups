"""Assign exact per-name versions to fixed-order tuples of immutable scalars."""


class _Adapter:
    __slots__ = ("_write", "_names", "_table", "_values", "_previous", "_next")

    def __init__(self, encoder_factory, names):
        self._write = encoder_factory().encode
        self._names = names
        self._next = len(names)
        # Pair before sorting. The first IDs are positions in the input tuple.
        self._table = dict(sorted(zip(names, range(self._next))))
        self._values = {}
        self._previous = None

    def encode(self, output_tuple):
        if len(output_tuple) != len(self._names):
            raise ValueError("expected one scalar per name")

        previous = self._previous
        if previous is None:
            self._values = dict(enumerate(output_tuple))
        elif previous is not output_tuple and previous != output_tuple:
            # Leave every previously submitted dictionary intact. Replacing a
            # value at an existing key preserves the table's sorted order.
            table = self._table.copy()
            values = self._values.copy()
            next_id = self._next
            for name, old, new in zip(self._names, previous, output_tuple):
                if old != new:
                    del values[table[name]]
                    table[name] = next_id
                    values[next_id] = new
                    next_id += 1
            self._table = table
            self._values = values
            self._next = next_id

        self._previous = output_tuple
        return self._write(self._table, self._values)


def make(encoder_factory, names):
    """Bind one fresh versioned encoder to a fixed tuple of distinct names."""
    return _Adapter(encoder_factory, names)
