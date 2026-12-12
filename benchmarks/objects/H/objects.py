"""Checked, insertion-ordered UTF-8 JSON for flat dictionaries."""

from json import JSONEncoder
from json.encoder import encode_basestring


_full = JSONEncoder(ensure_ascii=False, check_circular=False, allow_nan=False,
                    separators=(",", ":")).encode


def _scalar(value):
    if type(value) is str:
        return encode_basestring(value).encode("utf-8")
    if type(value) is int:
        if not -(1 << 63) <= value < (1 << 63):
            raise ValueError("integer outside signed 64-bit range")
        return str(value).encode("ascii")
    if value is None:
        return b"null"
    if value is True:
        return b"true"
    if value is False:
        return b"false"
    raise TypeError("expected a plain string, integer, boolean or None")


def _direct(record):
    # Validate before letting the standard encoder see any objects. Its
    # ensure_ascii=False output goes through strict UTF-8 just like a fragment.
    for key, value in record.items():
        if type(key) is not str:
            raise TypeError("expected plain string keys")
        kind = type(value)
        if kind is str:
            continue
        if kind is int:
            if not -(1 << 63) <= value < (1 << 63):
                raise ValueError("integer outside signed 64-bit range")
        elif value is not None and kind is not bool:
            raise TypeError("expected a plain string, integer, boolean or None")
    return _full(record).encode()


class _Field:
    __slots__ = ("key", "value", "prefix", "wire", "slot")

    def __init__(self, key, value):
        self.key = key
        self.prefix = encode_basestring(key).encode("utf-8") + b":"
        self.replace(value)

    def replace(self, value):
        self.wire = self.prefix + _scalar(value)
        self.value = value


class _Writer:
    __slots__ = ("fields", "order", "parts", "blocks", "reply", "poor", "bypass")

    def __init__(self):
        self.clear()

    def clear(self):
        self.fields = {}
        self.order = ()
        self.parts = []
        self.blocks = None
        self.reply = b"{}"
        self.poor = False
        self.bypass = 0

    def _feedback(self, changes, reordered):
        n = len(self.order)
        # Full encoding has a fixed cost even for one or two stable labels.
        if n <= 2 and not reordered:
            self.poor = False
            return
        # A few large unchanged strings can make reuse worthwhile even
        # during reordering. The byte threshold is only a heuristic.
        poor = changes == n or (len(self.reply) <= 32 * n and (reordered or changes * 2 > n))
        if poor and self.poor:
            # On persistent churn, try the fragment path on two calls per 32.
            self.bypass = 30
            self.poor = False
        else:
            self.poor = poor

    def _layout(self, record, changes=0):
        old = self.fields
        fields = {}
        parts = [b"{"]
        for key, value in record.items():
            if type(key) is not str:
                raise TypeError("expected plain string keys")
            field = old.get(key)
            if field is None:
                field = _Field(key, value)
                changes += 1
            else:
                prev = field.value
                if value is not prev and (type(value) is not type(prev) or value != prev):
                    field.replace(value)
                    changes += 1
                field.key = key
            field.slot = len(parts)
            parts.append(field.wire)
            parts.append(b",")
            fields[key] = field
        parts[-1] = b"}"
        self.fields = fields
        self.order = tuple(fields.values())
        self.parts = parts
        self.blocks = None
        self.reply = b"".join(parts)
        if old:
            self._feedback(changes, True)
        return self.reply

    def _assemble(self, changed):
        parts = self.parts
        n = len(self.order)
        if n < 64 or len(changed) * 32 > n:
            self.blocks = None
            return b"".join(parts)

        # Each group covers 16 fields. Slots are visited in increasing order,
        # so each affected group needs a single join, even on multiple edits.
        blocks = self.blocks
        if blocks is None:
            blocks = [b"".join(parts[i:i + 32]) for i in range(0, len(parts), 32)]
            self.blocks = blocks
        else:
            last = -1
            for slot in changed:
                group = slot // 32
                if group != last:
                    start = group * 32
                    blocks[group] = b"".join(parts[start:start + 32])
                    last = group
        return b"".join(blocks)

    def encode(self, record):
        if type(record) is not dict:
            raise TypeError("expected a plain dict")
        if not record:
            self.clear()
            return self.reply
        if self.bypass:
            answer = _direct(record)
            self.bypass -= 1
            # A major size change makes the previous cost estimate less useful.
            if len(answer) > 2 * len(self.reply) or 2 * len(answer) < len(self.reply):
                self.bypass = 0
            return answer
        try:
            if len(record) != len(self.order):
                return self._layout(record)
            changed = []
            for (key, value), field in zip(record.items(), self.order):
                if key is not field.key and (type(key) is not str or key != field.key):
                    return self._layout(record, len(changed))
                prev = field.value
                if value is prev:
                    continue
                if type(value) is type(prev) and value == prev:
                    field.value = value
                    continue
                field.replace(value)
                self.parts[field.slot] = field.wire
                changed.append(field.slot)
            if changed:
                self.reply = self._assemble(changed)
                self._feedback(len(changed), False)
            else:
                self.poor = False
            return self.reply
        except BaseException:
            # Earlier fields may already have been patched. Discard the
            # whole working state so a later call cannot see a partial update.
            self.clear()
            raise


def make():
    """Return an independent writer with no assumptions about the next record."""
    return _Writer()
