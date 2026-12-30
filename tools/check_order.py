"""Check ranking in a trusted source tree or a clean wheel installation."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmarks" / "accelerator" / "ties"))
from oracle import qualify


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", action="store_true")
    parser.add_argument("--bundled", action="store_true")
    args = parser.parse_args()
    if not args.installed:
        sys.path.insert(0, str(ROOT))
    from speedups import order
    from speedups.accelerator import Accelerator
    origin = Path(order.__file__).resolve()
    if args.installed:
        assert origin.is_relative_to(Path(sys.prefix).resolve())
        assert origin.read_bytes() == (ROOT / "speedups" / "order.py").read_bytes()
    else:
        assert origin == ROOT / "speedups" / "order.py"
    assert (ROOT / "speedups" / "rankbuckets.c").read_bytes() == (
        ROOT / "benchmarks" / "accelerator" / "native-ties" / "buckets" / "rankbuckets.c"
    ).read_bytes()
    assert "speedups._rankbuckets" not in sys.modules
    funcs = [order.rank_once, Accelerator().rank_once]
    stats = [qualify(fn, strict=True) for fn in funcs]
    assert "speedups._rankbuckets" not in sys.modules
    if args.bundled:
        stats.append(qualify(order.rank_bundled, strict=True))
        assert "speedups._rankbuckets" in sys.modules and "speedups._fused" not in sys.modules
        stats.append(qualify(Accelerator.from_bundled().rank_once, strict=True))
        assert "speedups._fused" in sys.modules
    else:
        try:
            order.rank_bundled((), abs, abs)
        except ImportError as exc:
            assert "matching native" in str(exc)
        else:
            raise AssertionError("unexpected native engine")
    assert all(item == stats[0] for item in stats)
    print(sys.version.split()[0], len(stats), "rank routes checked", stats[0])


if __name__ == "__main__":
    main()
