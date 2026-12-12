"""Reproduce the subclass boundary and check the separate post-study adapter."""
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path[:0] = [str(HERE / "I"), str(BASE / "K"), str(BASE)]

import candidate
import check as cycles
import measure
from normalize import _run, run


def regression(cls, n, index):
    original = cls(["a"] * n if n == 8 else ["a", "b"] * (n // 2))
    original[index] = original[index].upper()
    direct = list(map(ord, original))
    for step in (1, 5000):
        for key in (None, lambda x: x):
            trace = []

            def code(x):
                trace.append(x)
                return ord(x)

            with patch.object(candidate, "clock", cycles.clock(step)):
                output, calls = run(code, original, key)
            if output != direct or calls != len(trace) or original[index] not in trace:
                raise AssertionError("skipped member or changed count")
            for error in (ValueError("stop"), StopIteration("stop")):
                trace.clear()

                def stop(x):
                    trace.append(x)
                    if x.isupper():
                        raise error
                    return ord(x)

                with patch.object(candidate, "clock", cycles.clock(step)):
                    try:
                        run(stop, original, key)
                    except Exception as exc:
                        if exc is not error and not (isinstance(error, StopIteration)
                                                    and isinstance(exc, RuntimeError)):
                            raise
                    else:
                        raise AssertionError("skipped error")
                if not trace or trace[-1] is not original[index]:
                    raise AssertionError("wrong failure position")


if __name__ == "__main__":
    if candidate.run is not _run:
        raise AssertionError("unexpected adapter target")
    regression(cycles.FoldedLines, 8, 2)
    regression(cycles.SlicedLines, 128, 17)
    measure.load(measure.ORIGINAL / "S/check.py").audit(run)
    extra = measure.load(BASE / "Q/probe.py").audit(run)
    if not extra["ok"]:
        raise AssertionError(extra["failures"])
    print("Normalized inputs passed subtype values, counts, failure cutoffs and both audits.")
