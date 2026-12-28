"""Write complete JSON rows for a fixed tuple of labels and immutable values."""
from itertools import compress
from json import JSONEncoder
from operator import ne

__all__ = ("FixedRows",)

_quote = JSONEncoder(ensure_ascii=True, allow_nan=False).encode


def _fragment(value):
    if type(value) is int:
        return str(value)
    if value is None:
        return "null"
    return _quote(value)


class FixedRows:
    """Emit complete name-sorted JSON rows while reusing unchanged fragments.

    Construct with a tuple of unique plain strings. Pass one tuple of plain
    integers from -10**18 to 10**18, strings or None per call, in the original
    label order. The result is an immutable ASCII byte string ending in LF.
    Use one instance per stream and one caller at a time.
    """

    __slots__ = ("_positions", "_parts", "_indices", "_previous", "_answer")

    def __init__(self, names: tuple[str, ...]):
        if type(names) is not tuple or any(type(k) is not str for k in names):
            raise TypeError("expected a tuple of plain string labels")
        n = len(names)
        if len(set(names)) != n:
            raise ValueError("expected distinct labels")

        # Map original input slots to value positions in a sorted document.
        # Precompute punctuation and escaped keys. A later edit can change a
        # single position without reordering all the values or labels.
        slots = [0] * n
        parts = [""] * (2 * n + 1)
        for offset, index in enumerate(sorted(range(n), key=names.__getitem__)):
            slots[index] = 2 * offset + 1
            start = "],[" if offset else "[["
            parts[2 * offset] = start + _quote(names[index]) + ","
        parts[-1] = "]]\n" if n else "[]\n"
        self._positions = tuple(slots)
        self._parts = parts
        self._indices = range(n)
        self._previous = self._answer = None

    def clear(self) -> None:
        """Release the last input, encoded values and reply. Keep the layout."""
        self._previous = self._answer = None
        for slot in self._positions:
            self._parts[slot] = ""

    def encode(self, values: tuple[int | str | None, ...]) -> bytes:
        """Validate the tuple and return the complete compact JSON response."""
        self._check_shape(values)
        if values is self._previous:
            return self._answer
        # Do this before comparing tuples. For instance, True compares equal
        # to 1 and therefore cannot be detected reliably by looking at edits.
        for value in values:
            kind = type(value)
            if kind is int:
                if not -10**18 <= value <= 10**18:
                    raise ValueError("integer magnitude must be at most 10**18")
            elif kind is not str and value is not None:
                raise TypeError("expected a plain int, str or None in each slot")
        return self._write(values)

    def encode_trusted(self, values: tuple[int | str | None, ...]) -> bytes:
        """Check tuple type and length only. The caller guarantees all scalars.

        In particular, booleans, floats and mutable containers must never reach
        this method. Invalid values may cause silent reuse of a previous answer.
        """
        self._check_shape(values)
        return self._write(values)

    def _check_shape(self, values):
        if type(values) is not tuple:
            raise TypeError("expected a plain tuple of values")
        if len(values) != len(self._positions):
            raise ValueError("supply exactly one value per label")

    def _write(self, values):
        previous = self._previous
        if values == previous:
            return self._answer
        parts = self._parts
        positions = self._positions
        try:
            if previous is None:
                for slot, value in zip(positions, values):
                    parts[slot] = _fragment(value)
            else:
                for i in compress(self._indices, map(ne, previous, values)):
                    parts[positions[i]] = _fragment(values[i])
            answer = "".join(parts).encode("ascii")
            self._previous = values
            self._answer = answer
        except BaseException:
            self.clear()
            raise
        return answer
