"""Checked summaries for finite-state byte streams, with optional native loading."""

from importlib import machinery, util
from pathlib import Path

__all__ = ("compile_scanner", "load")
_MAX_BYTES = 1 << 32
_MIN_COST = -(1 << 63)
_MAX_COST = (1 << 63) - 1


def _tuple(obj, length):
    if type(obj) is not tuple:
        raise TypeError("expected a plain tuple")
    if len(obj) != length:
        raise ValueError("wrong tuple length")


def _state(q, states):
    if type(q) is not int:
        raise TypeError("states must be plain integers")
    if not 0 <= q < states:
        raise ValueError("state outside the table")


def _cost(value, low, high):
    if type(value) is not int:
        raise TypeError("scores must be plain integers")
    if not low <= value <= high:
        raise OverflowError("score out of range")


def _check_data(data):
    if type(data) is not bytes:
        raise TypeError("data must be plain bytes")
    if len(data) > _MAX_BYTES:
        raise OverflowError("input exceeds 2**32 bytes")


def _check_summary(summary, states):
    _tuple(summary, states)
    for entry in summary:
        _tuple(entry, 2)
        _state(entry[0], states)
        _cost(entry[1], _MIN_COST, _MAX_COST)


def _walk(rows, data, q):
    total = 0
    for byte in data:
        q, step = rows[q][byte]
        total += step
    return q, total


def compile_scanner(transitions, costs):
    """Return (scan, merge, direct) for 1..16 states with signed 32-bit step scores."""
    if type(transitions) is not tuple:
        raise TypeError("expected a plain tuple")
    states = len(transitions)
    if not 1 <= states <= 16:
        raise ValueError("expected 1 to 16 states")
    _tuple(costs, states)
    for destinations, weights in zip(transitions, costs):
        _tuple(destinations, 256)
        _tuple(weights, 256)
        for state, value in zip(destinations, weights):
            _state(state, states)
            _cost(value, -(1 << 31), (1 << 31) - 1)
    rows = tuple(tuple(zip(q, w)) for q, w in zip(transitions, costs))

    def direct(data, initial_state=0):
        """Walk once from initial_state. Return (end_state, total_cost)."""
        _state(initial_state, states)
        _check_data(data)
        return _walk(rows, data, initial_state)

    def scan(data):
        """Return the result for every possible initial state in numerical order."""
        _check_data(data)
        if len(data) <= 16 or states == 1:
            return tuple(_walk(rows, data, q) for q in range(states))
        # Future increments agree once two paths have the same endpoint.
        active = tuple(_walk(rows, data[:8], q) for q in range(states))
        pos, span = 8, 64
        while pos < len(data):
            pending = {q for q, _ in active}
            if len(pending) == 1:
                end, extra = _walk(rows, memoryview(data)[pos:], active[0][0])
                return tuple((end, total + extra) for _, total in active)
            block = data[pos:pos + span]
            suffix = {q: _walk(rows, block, q) for q in pending}
            active = tuple((suffix[q][0], total + suffix[q][1]) for q, total in active)
            pos += span
            span = 512
        return active

    def merge(left, right):
        """Compose two checked summaries in left-to-right byte order."""
        _check_summary(left, states)
        _check_summary(right, states)
        result = []
        for q, total in left:
            end, extra = right[q]
            value = total + extra
            _cost(value, _MIN_COST, _MAX_COST)
            result.append((end, value))
        return tuple(result)

    return scan, merge, direct


def load(binary):
    """Load a trusted local CPython extension and return its compile_scanner."""
    path = Path(binary).resolve(strict=True)
    spec = util.spec_from_file_location("_bytewalk", path)
    if spec is None or not isinstance(spec.loader, machinery.ExtensionFileLoader):
        raise ImportError("expected a _bytewalk extension library")
    module = util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if Path(module.__file__).resolve() != path:
        raise ImportError("loaded a different extension")
    return module.compile_scanner
