"""Checked compact UTF-8 JSON for flat dictionaries, in insertion order."""

from json import JSONEncoder


# Validated values are scalars, so there can be no circular references.
_dump = JSONEncoder(
    ensure_ascii=False, allow_nan=False, check_circular=False, separators=(",", ":")
).encode


def _check(fields):
    for name, value in fields:
        if type(name) is not str:
            raise TypeError("expected a plain string key")
        kind = type(value)
        if kind is int:
            if not -(1 << 63) <= value < (1 << 63):
                raise ValueError("integer outside signed 64-bit range")
        elif kind is not str and kind is not bool and value is not None:
            raise TypeError("expected a plain string, integer, boolean or None")


class _Writer:
    __slots__ = ("_last",)

    def __init__(self):
        self._last = None

    def clear(self) -> None:
        self._last = None

    def encode(self, record: dict) -> bytes:
        if type(record) is not dict:
            raise TypeError("expected a plain dictionary")
        if not record:
            self._last = None
            return b"{}"

        fields = iter(record.items())
        last = self._last
        if last is not None and len(record) == len(last[0]):
            # The previous pairs contain only validated immutable scalars.
            # Guard both types before equality, including the True == 1 case.
            for old_name, old_value in last[0]:
                name, value = next(fields)
                if name is old_name and value is old_value:
                    continue
                if (
                    type(name) is str and type(value) is type(old_value)
                    and name == old_name and value == old_value
                ):
                    continue
                _check(((name, value),))  # First mismatch is already consumed.
                break
            else:
                return last[1]

        _check(fields)
        # ensure_ascii=False leaves surrogates for strict UTF-8 to reject.
        reply = _dump(record).encode("utf-8")
        self._last = tuple(record.items()), reply
        return reply


def make() -> _Writer:
    """Return an independent writer with space for one ordered snapshot."""
    return _Writer()
