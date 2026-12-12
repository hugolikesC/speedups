"""Exact agreement counts for aligned categorical columns, Python 3.10+.

Each input row occupies one bit in a packed mask, with row zero at the
least significant bit. Build once, then count intersections with any set
of masks. The input columns are no longer needed after construction.

    data = PackedScores(b"\x01\x02\x00", {"copy": b"\x01\x00\x00"})
    groups = {"all": data.all_mask, "first two": data.mask([1, 1, 0])}
    assert data.report(groups)["first two"]["copy"] == (1, 2)
    assert data.counts(data.agreement_mask("copy")) == {"copy": (2, 2)}

Every result is (agreements, selected rows), including (0, 0) for an
empty selection. Counts stay exact and leave any rounding to the caller.
"""
from collections.abc import Mapping
from operator import eq, index
from types import MappingProxyType


# Only the first two byte values produce binary digits. Every other byte
# maps to NUL, which the binary parser rejects even at a string boundary.
_FLAG_DIGITS = b'01' + bytes(254)


def _pack(flags):
    """Check flags and pack with the native base-two parser."""
    if not flags:
        return 0
    try:
        return int(flags[::-1].translate(_FLAG_DIGITS), 2)
    except ValueError:
        raise ValueError("flags must be 0 or 1") from None


def _alphabet(choices):
    if isinstance(choices, int):
        if isinstance(choices, bool) or choices < 1:
            raise ValueError("choices must be a positive integer or distinct labels")
        return choices, None
    lookup = {}
    for label in choices:
        if label in lookup or label != label:
            raise ValueError("category labels must be distinct and equal to themselves")
        lookup[label] = len(lookup)
    if not lookup:
        raise ValueError("at least one category is required")
    return len(lookup), lookup


def _encode(column, k, lookup, name):
    """Use byte lanes for small alphabets and integer codes otherwise."""
    try:
        if lookup is not None:
            values = map(lookup.__getitem__, column)
        elif k <= 256:
            if isinstance(column, (bytes, bytearray)):
                return column
            # Iterating avoids interpreting a plain integer as a byte count
            # or a multibyte array as a raw buffer.
            values = iter(column)
        else:
            values = map(index, column)
        return bytes(values) if k <= 256 else tuple(values)
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"invalid category in {name}") from exc


def _column_name(key):
    # An arbitrary mapping key can be hashable without a usable repr().
    return f"column {key!r}" if type(key) is str else "column"


def _check_length(actual, expected, name):
    if actual != expected:
        raise ValueError(f"{name} has {actual} rows, expected {expected}")


class PackedScores:
    """Precompute one immutable agreement mask per named column.

    The reference and each value in the mapping columns must have exactly
    the same length. With integer choices=k, use integer codes in [0, k).
    Alternatively supply a sequence of distinct hashable labels as choices.

    Binary operations on masks such as a & b, a | b and all_mask ^ a
    select intersections, unions and complements. Use agreement_mask(name)
    to condition a report on rows where that column agrees. Neither the
    original data nor previous reports are cached.
    """
    __slots__ = ('_n', '_all', '_agreements')

    def __init__(self, reference, columns, *, choices=4):
        if not isinstance(columns, Mapping):
            raise TypeError("columns must map names to aligned categorical columns")
        k, lookup = _alphabet(choices)
        ref = _encode(reference, k, lookup, 'reference')
        n = self._n = len(ref)
        self._all = (1 << n) - 1
        masks = {}
        if k <= 256:
            # Split into eight lanes. Within a lane, each byte holds one
            # category. Its low bit will become that row's disagreement bit.
            stride = min(n, 8)
            lane_bytes = (n+7)//8
            one = int.from_bytes(b'\x01'*lane_bytes, 'little')
            bad = table = None
            if lookup is None and k < 256:
                if k & (k-1):
                    table = bytes(k) + b'\x01' * (256-k)
                else:
                    # OR across lanes detects any out-of-range bit when k is
                    # a power of two. The remaining ranges use a lookup table.
                    bad = bytes([256-k])*lane_bytes
                    bad = int.from_bytes(bad, 'little')

            def lanes(raw, name):
                _check_length(len(raw), n, name)
                if table is not None and 1 in raw.translate(table):
                    raise ValueError(f"{name} must use codes in [0, {k})")
                parts = tuple(int.from_bytes(raw[i::8], 'little') for i in range(stride))
                if bad is not None:
                    combined = 0
                    for part in parts:
                        combined |= part
                    if combined & bad:
                        raise ValueError(f"{name} must use codes in [0, {k})")
                return parts

            target = lanes(ref, 'reference')
            for key, column in columns.items():
                name = _column_name(key)
                other = lanes(_encode(column, k, lookup, name), name)
                different = 0
                for i, (left, right) in enumerate(zip(target, other)):
                    diff = left ^ right
                    # OR the active bits down to the low bit in every byte.
                    # The largest combined shift is seven, so a neighbouring
                    # byte cannot reach that low bit. Interleave the lanes.
                    if k > 16:
                        diff |= diff >> 4
                    if k > 4:
                        diff |= diff >> 2
                    if k > 2:
                        diff = (diff | (diff >> 1)) & one
                    different |= diff << i
                masks[key] = self._all ^ different
        else:
            # Large alphabets avoid any allocation proportional to the
            # numeric code range. The packed result has the same layout.
            def check(raw, name):
                _check_length(len(raw), n, name)
                if lookup is None and any(x < 0 or x >= k for x in raw):
                    raise ValueError(f"{name} must use codes in [0, {k})")

            check(ref, 'reference')
            for key, column in columns.items():
                name = _column_name(key)
                other = _encode(column, k, lookup, name)
                check(other, name)
                masks[key] = _pack(bytes(map(eq, ref, other)))
        self._agreements = masks

    def __len__(self):
        return self._n

    @property
    def all_mask(self):
        """Select every row in this alignment."""
        return self._all

    @property
    def agreement_masks(self):
        """Read-only mapping from column names to packed agreement masks."""
        return MappingProxyType(self._agreements)

    def agreement_mask(self, name):
        return self._agreements[name]

    correct_mask = agreement_mask

    def mask(self, flags):
        """Pack an aligned iterable of boolean or 0/1 flags."""
        raw = _encode(flags, 2, None, 'flags')
        _check_length(len(raw), self._n, 'flags')
        return _pack(raw)

    def _selection(self, mask):
        if mask is None:
            return self._all
        bits = index(mask)
        if bits < 0 or bits.bit_length() > self._n:
            raise ValueError("selection contains rows outside this alignment")
        return bits

    def _counts(self, bits):
        total = bits.bit_count()
        return {key: ((bits & agreement).bit_count(), total)
                for key, agreement in self._agreements.items()}

    def counts(self, mask=None):
        """Return exact (agreements, total) for every column in a selection."""
        if mask is None:
            return {key: (m.bit_count(), self._n) for key, m in self._agreements.items()}
        return self._counts(self._selection(mask))

    def report(self, groups, *, where=None):
        """Count each named group, optionally intersecting a common mask.

        Groups may overlap. Each value is an integer mask or None for the
        entire alignment. Results preserve both input mapping orders.
        """
        if not isinstance(groups, Mapping):
            raise TypeError("groups must map names to packed masks")
        if where is None:
            return {name: self.counts(bits) for name, bits in groups.items()}
        selected = self._selection(where)
        return {name: self._counts(selected & self._selection(bits))
                for name, bits in groups.items()}



def agreement_counts(reference, columns, *, choices=4):
    """Count all rows once using the same inputs as PackedScores.

    Up to eight categories fit as one-hot codes in one byte. Intersecting
    two such bytes leaves exactly one set bit on agreement and zero bits
    on disagreement. For larger alphabets this uses the general packing
    path. For repeated selections, build a PackedScores instance instead.
    """
    if not isinstance(columns, Mapping):
        raise TypeError("columns must map names to aligned categorical columns")
    k, lookup = _alphabet(choices)
    if k > 8:
        alphabet = k if lookup is None else tuple(lookup)
        return PackedScores(reference, columns, choices=alphabet).counts()
    table = bytes(1 << i for i in range(k)) + bytes(256-k)

    def lanes(raw, name):
        encoded = raw.translate(table)
        if 0 in encoded:
            raise ValueError(f"{name} must use codes in [0, {k})")
        return int.from_bytes(encoded, 'little')

    ref = _encode(reference, k, lookup, 'reference')
    n = len(ref)
    target = lanes(ref, 'reference')
    result = {}
    for key, column in columns.items():
        name = _column_name(key)
        raw = _encode(column, k, lookup, name)
        _check_length(len(raw), n, name)
        result[key] = (target & lanes(raw, name)).bit_count(), n
    return result
