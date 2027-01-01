"""Call StepFast from Python. The native library is loaded on first use."""
import os
import sys

__all__ = ("StepFast",)


class StepFast:
    """Open a trusted local StepFast library. Each call gets a new engine."""

    __slots__ = ("_run", "_array")

    def __init__(self, library=None):
        from ctypes import CDLL, POINTER, c_char_p, c_int32, c_int64, c_size_t
        if library is None:
            name = {"darwin": "libstepfast.dylib", "win32": "stepfast.dll"}.get(
                sys.platform, "libstepfast.so")
            library = os.path.join(os.path.dirname(__file__), name)
        backend = CDLL(os.path.abspath(os.fspath(library)))
        run = backend.stepfast_v1
        run.argtypes = [c_char_p, c_size_t, c_int64, c_int64, POINTER(c_int64)]
        run.restype = c_int32
        self._run = run
        self._array = c_int64 * 21

    def _evaluate(self, source, seed, ticks):
        if type(seed) is not int or type(ticks) is not int:
            raise TypeError("seed and ticks must be plain integers")
        if not -(1 << 63) <= seed < (1 << 63):
            raise ValueError("seed must fit a signed 64-bit integer")
        if not 0 <= ticks <= 100_000_000:
            raise ValueError("ticks must be between zero and 100 million")
        if isinstance(source, str):
            source = source.encode("ascii")
        if type(source) is not bytes:
            raise TypeError("source must be ASCII text or bytes")
        if not 0 < len(source) <= 131072:
            raise ValueError("source must contain between 1 and 131072 bytes")
        buf = self._array()
        n = self._run(source, len(source), seed, ticks, buf)
        if n == -2:
            raise ValueError("invalid rule, arithmetic error or work limit exceeded")
        if not 1 <= n <= 16:
            raise RuntimeError("native command failed")
        return tuple(buf[:n]), buf

    def run(self, source, seed, ticks):
        """Return the endpoint as a tuple of ordinary Python integers."""
        return self._evaluate(source, seed, ticks)[0]

    def report(self, source, seed, ticks):
        """Return the endpoint and a disjoint accounting of the ticks."""
        state, buf = self._evaluate(source, seed, ticks)
        concrete, polynomial, cycle, native, proofs = buf[16:]
        if min(buf[16:]) < 0 or concrete + polynomial + cycle + native != ticks:
            raise RuntimeError("inconsistent native step accounting")
        return dict(state=state, concrete=concrete, polynomial=polynomial,
                    cycle=cycle, native=native, proofs=proofs)
