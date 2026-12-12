"""Exact counts over low-cardinality columns of a prevalidated snapshot."""


class BitCounts:
    """Store one bit per row per distinct value, with at most 64 values per field."""

    __slots__ = ("_size", "_masks")

    def __init__(self, rows, fields):
        self._size = len(rows)
        self._masks = {}
        width = (len(rows) + 7) // 8
        for field in dict.fromkeys(fields):
            buffers = {}
            for i, row in enumerate(rows):
                value = row[field]
                buf = buffers.get(value)
                if buf is None:
                    if len(buffers) == 64:
                        raise ValueError("Bit-count indexes support at most 64 distinct values per column")
                    buf = buffers[value] = bytearray(width)
                buf[i >> 3] |= 1 << (i & 7)
            self._masks[field] = {
                value: int.from_bytes(buf, "little") for value, buf in buffers.items()
            }

    def supports(self, where):
        return all(field in self._masks and op in ("eq", "ne") for field, op, _ in where)

    def count(self, where, start, stop):
        """Count matches in [start, stop), or return None for unsupported clauses."""
        included = None
        excluded = 0
        for field, op, value in where:
            masks = self._masks.get(field)
            if masks is None:
                return None
            bits = masks.get(value, 0)
            if op == "eq":
                included = bits if included is None else included & bits
            elif op == "ne":
                excluded = excluded | bits if excluded else bits
            else:
                return None

        # With only inequalities, count the excluded union and subtract
        # from the span. No all-rows mask is needed, even on an empty query.
        if start < 0:
            start = 0
        if stop > self._size:
            stop = self._size
        if start >= stop:
            return 0
        width = stop - start
        if included is None:
            bits = excluded
        else:
            bits = included & ~excluded if excluded else included
        if start:
            bits >>= start
        if stop < self._size and bits.bit_length() > width:
            bits &= (1 << width) - 1
        matches = bits.bit_count()
        return width - matches if included is None else matches
