"""Recover stable IDs from complete snapshots of mutable plain JSON data."""
from json import JSONEncoder
from marshal import dumps
import sys

_JSON = JSONEncoder(ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode
_NATIVE = sys.implementation.name == "cpython"


def _container(value):
    if _NATIVE:
        # Format 2 expands repeated references and writes dict entries in order.
        try:
            return dumps(value, 2)
        except (OverflowError, ValueError):
            pass  # A field may exceed the binary format's size limit.
    # A tuple distinguishes this representation from a caller's string.
    return (_JSON(value),)


class Tracker:
    """Assign stream-local IDs using complete immutable comparison keys.

    Supply the plain built-in JSON domain described in the README.
    Consume the returned values before editing the input containers again.
    """

    def __init__(self):
        self._live = {}
        self._next = 0

    def prepare(self, snapshot: dict[str, object]) -> tuple[dict[str, int], dict[int, object]]:
        previous = self._live
        following = self._next
        table, values, live = {}, {}, {}
        for name, value in snapshot.items():
            kind = type(value)
            if kind is str or kind is int or value is None:
                key = value
            elif kind is bool:
                # Python equality otherwise identifies True with 1 and False with 0.
                key = (True,) if value else (False,)
            elif kind is list or kind is dict:
                key = _container(value)
            else:
                raise TypeError("expected plain JSON values")

            ident = live.get(key)
            if ident is None:
                ident = previous.get(key)
                if ident is None:
                    ident = following
                    following += 1
                live[key] = ident
                values[ident] = value
            table[name] = ident

        self._live, self._next = live, following
        return table, values
