"""Check which modules the first answer needs in an isolated Python process."""
import sys


def tariff(price, n):
    total = 0
    for i in range(n):
        total += price * i
    return total


def run(path, want_planner):
    if path != "-":
        sys.path.insert(0, path)
    assert not any(m == "speedups" or m.startswith("speedups.") for m in sys.modules)
    from speedups.accelerator import Accelerator
    price = 10**10
    engine = Accelerator()
    assert "speedups.loops" not in sys.modules and "speedups._loop_plan" not in sys.modules
    assert engine.run_loop(tariff, price, 8) == 280_000_000_000
    loaded = {k for k in sys.modules if k.startswith("speedups.")}
    assert ("speedups._loop_plan" in loaded) == want_planner
    assert "speedups.loops" in loaded
    if not want_planner:
        assert loaded == {"speedups.accelerator", "speedups.loops"}
    versions = sys.version_info[:2]
    print(versions, "modules after eight visits", sorted(loaded))
    n = 10**12 + 17
    # Check the selected route before attempting a job too large to run by hand.
    from speedups.loops import _plan
    plan = _plan(tariff, (price, n), {})
    assert plan is not None
    spec = plan.prepare(tariff, (price, n), {})
    assert spec is not None and spec[0] == "powers"
    assert engine.run_loop(tariff, price, n) == price * n * (n - 1) // 2
    assert "speedups._loop_plan" in sys.modules
    print(versions, "large job", spec[0], "exact")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("use assertions")
    if len(sys.argv) != 3 or sys.argv[2] not in ("0.43", "0.44"):
        raise SystemExit("supply the trusted release wheel or - for an installation, then 0.43 or 0.44")
    run(sys.argv[1], sys.argv[2] == "0.43")
