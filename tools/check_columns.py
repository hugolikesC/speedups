"""Check the portable, explicit compiled and size-based ranking interfaces."""
import argparse
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "benchmarks" / "accelerator" / "frontier" / "engine"


def main():
    if not __debug__:
        raise SystemExit("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", action="store_true")
    parser.add_argument("--bundled", action="store_true")
    args = parser.parse_args()
    if not args.installed:
        sys.path.insert(0, str(ROOT))

    from speedups import columns
    from speedups.accelerator import Accelerator

    origin = Path(columns.__file__).resolve()
    src = ROOT / "speedups"
    if args.installed:
        assert origin.is_relative_to(Path(sys.prefix).resolve())
        for filename in ("columns.py", "order.py", "accelerator.py", "frontier.c", "rankbuckets.c"):
            assert (origin.parent / filename).read_bytes() == (src / filename).read_bytes()
    else:
        assert origin == src / "columns.py"
    assert (src / "frontier.c").read_bytes() == (ENGINE / "frontier.c").read_bytes()
    checks = runpy.run_path(str(ENGINE / "check.py"))
    count = 0
    for fn in (columns.rank_columns, Accelerator().rank_columns):
        checks["examples"](fn)
        count += checks["differential"](fn)
    modules = {"speedups._frontier", "speedups._fused", "speedups._rankbuckets"}
    assert not modules.intersection(sys.modules)
    if args.bundled:
        explicit = columns.rank_columns_bundled
        for check in ("invalid", "examples", "lifetime"):
            checks[check](explicit)
        count += checks["differential"](explicit)
        assert modules.intersection(sys.modules) == {"speedups._frontier"}
        automatic = Accelerator.from_bundled().rank_columns
        checks["examples"](automatic)
        count += checks["differential"](automatic)
        assert modules.issubset(sys.modules)
        verifying = Accelerator.from_bundled(verify=True)
        for n in (255, 256, 257, 1024):
            rows = tuple((i % 3, str(i % 19), i) for i in range(n))
            for k in (0, n // 4, n // 4 + 1, None, 10**100):
                verifying.rank_columns(rows, 0, 1, k)
                verifying.rank_columns(rows, 0, lambda r: r[1].casefold(), k)
        checks["invalid"](automatic)
    else:
        try:
            columns.rank_columns_bundled((), 0, 1)
        except ImportError as exc:
            assert "matching native" in str(exc)
        else:
            raise AssertionError("a native module was present in a portable test")
    print(count, "column ranking cases passed on", sys.version.split()[0])


if __name__ == "__main__":
    main()
