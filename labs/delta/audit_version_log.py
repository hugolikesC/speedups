"""Measure pointer-level loop iterations on the skew-jump JSON log.

Only the small selected cases are traced. The exhaustive checks use ordinary
function calls. No third-party packages are required.
"""

import ast
import inspect
import sys
from dataclasses import replace
from pathlib import Path

if __package__:
    from . import version_log
else:
    import version_log


ROOT = version_log.ROOT


def marker(function, start):
    source, first = inspect.getsourcelines(function)
    matches = [i for i, line in enumerate(source, first) if line.strip().startswith(start)]
    if len(matches) != 1:
        raise AssertionError((function.__name__, start, matches))
    return function.__code__, matches[0]


def measure(entries, action):
    """Count loop bodies in the implementation with line tracing."""
    counts = [0] * len(entries)
    sites = {site: i for i, site in enumerate(entries)}
    codes = {code for code, _ in entries}

    def trace(frame, event, arg):
        if frame.f_code not in codes:
            return None
        if event == "line":
            i = sites.get((frame.f_code, frame.f_lineno))
            if i is not None:
                counts[i] += 1
        return trace

    previous = sys.gettrace()
    try:
        sys.settrace(trace)
        value = action()
    finally:
        sys.settrace(previous)
    return value, tuple(counts)


def exhaustive(depth=128):
    """All prefix endpoints and all equally deep fork points to depth 128."""
    trunk = [ROOT]
    for i in range(depth):
        trunk.append(trunk[-1].append({"n": i}))
    cases = 0
    for k, stem in enumerate(trunk):
        fork = stem
        for d in range(k, depth + 1):
            left = trunk[d]
            assert left.prefix(k) is stem
            assert fork.prefix(k) is stem
            assert version_log.shared(left, fork) == k
            assert version_log.common(left, fork) == d
            assert version_log.equal(left, fork)
            if d < depth:
                fork = fork.append({"n": d})
            cases += 1
    return cases


def measured(max_rank=12):
    sites = (
        marker(type(ROOT).prefix, "j = node._jump"),
        marker(version_log.shared, "if a._jump is b._jump"),
        marker(version_log.common, "if left._line != right._line"),
        marker(version_log.equal, "if a._line != b._line"),
    )
    left, copy = ROOT, ROOT
    for rank in range(2, max_rank + 1):
        n = 2 ** (rank + 1) - rank - 1
        while len(left) < n:
            left = left.append({})
            copy = copy.append({})
        root_child, ticks = measure(sites, lambda: left.prefix(1))
        assert len(root_child) == 1
        skips = ticks[0]
        k, ticks = measure(sites, lambda: version_log.shared(left, copy))
        assert k == 0
        paired = ticks[1]
        k, ticks = measure(sites, lambda: version_log.common(left, copy))
        assert k == n
        scanned = ticks[2]
        identical, ticks = measure(sites, lambda: version_log.equal(left, copy))
        assert identical
        compared = ticks[3]
        assert (skips, paired, scanned, compared) == (
            3 * rank - 2, 3 * rank - 1, n - 1, n)
        yield rank, n, skips, paired, scanned, compared


def check_split_roots():
    root = replace(ROOT)
    trunk = ROOT.extend({} for _ in range(43))
    other = root.extend({} for _ in range(50))
    for left in range(44):
        for right in range(51):
            a, b = trunk.prefix(left), other.prefix(right)
            assert version_log.shared(a, b) == 0
            assert version_log.common(a, b) == min(left, right)
            assert version_log.equal(a, b) == (left == right)
    return 44 * 51


def run():
    if not __debug__:
        raise RuntimeError("Enable assertions for the audit.")
    directory = Path(version_log.__file__).parent
    files = (directory / "version_log.py", Path(__file__),
             Path(__file__).with_name("test_version_log.py"))
    for path in files:
        ast.parse(path.read_text(encoding="utf-8"), filename=path.name,
                  feature_version=(3, 10))
    print("Python 3.10 grammar parsed. Execution interpreter", sys.version.split()[0])
    print("Equal-content fork cases", exhaustive())
    print("Distinct root cases", check_split_roots())
    print("rank depth prefix_hops shared_hops common_loop_lines equal_loop_lines")
    for row in measured():
        print(*row)


if __name__ == "__main__":
    run()
