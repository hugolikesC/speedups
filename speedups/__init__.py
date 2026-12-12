"""Small, reusable, dependency-free performance tools."""

import sys as _sys

_exports = {
    "EditGraph": "graph", "Graph": "graph", "BytePair": "bytepair",
    "FixedRows": "fixed", "SnapshotEncoder": "snapshots",
    "TrackedMap": "tracked", "TrackedStats": "tracked",
    "AdaptiveMap": "adaptive", "MapStats": "adaptive",
    "AdaptiveQuery": "queries", "QueryCosts": "queries",
    "race": "race", "timed_race": "race", "RaceResult": "race",
    "TimedResult": "race", "WorkLimitExceeded": "race",
    "FlightStats": "flight", "SingleFlight": "flight",
    "RangeIndex": "ranges", "IntervalIndex": "intervals", "Utilization": "intervals",
}
__all__ = list(_exports)
_modules = frozenset(_exports.values())


def __getattr__(name):
    source = _exports.get(name)
    if source is None and name not in _modules:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    from importlib import import_module
    module = import_module("." + (source or name), __name__)
    value = getattr(module, name) if source else module
    return globals().setdefault(name, value)


def __dir__():
    helpers = {"_sys", "_exports", "_modules", "_BeforeRace", "__dir__", "__getattr__"}
    return sorted((globals().keys() | _exports.keys() | _modules) - helpers)


class _BeforeRace(type(_sys)):
    """Keep the function at speedups.race even when the submodule is imported first."""
    __slots__ = ()

    def __setattr__(self, name, value):
        # Another import can finish while this hook is in flight. Use the
        # base implementation directly even if our class has just changed.
        base = type(_sys)
        if name == "race" and value is not None and value is _sys.modules.get(__name__ + ".race"):
            # Import machinery is publishing the completed child module on its
            # parent. Preserve any explicit user override, then retire this hook.
            if name not in self.__dict__:
                base.__setattr__(self, name, value.race)
            base.__setattr__(self, "__class__", base)
        else:
            base.__setattr__(self, name, value)


if _sys.modules.get(__name__ + ".race") is None:
    _sys.modules[__name__].__class__ = _BeforeRace
else:
    from .race import race  # Reload after a previous use.
