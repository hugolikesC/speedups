"""Run all deterministic tests without a network, files or third-party packages."""

from io import BytesIO
import json
from random import Random

if __package__:
    from . import bench, delta_files, test_byte_delta, test_version_log, test_workload
    from . import version_log as log
    from .workload import Config, generate
else:
    import bench
    import delta_files
    import test_byte_delta
    import test_version_log
    import test_workload
    import version_log as log
    from workload import Config, generate


def check_replication():
    """Deliver every patch to a separate replica and compare every byte."""
    versions = []
    replicas = []
    reference = []
    active = log.ROOT
    sender = log.ROOT
    for v in generate(Config(seed=31, turns=72, document_bytes=384)):
        p = v["parent"]
        base = versions[p] if p >= 0 else log.ROOT
        target = base.extend(v["append"])
        parent_patch = log.diff(base, target)
        latest_patch = log.diff(sender, target)
        restored = log.restore(replicas[p] if p >= 0 else log.ROOT, parent_patch)
        active = log.restore(active, latest_patch)
        raw = reference[p] if p >= 0 else b""
        for entry in v["append"]:
            raw += (json.dumps(entry, ensure_ascii=False,
                               separators=(",", ":")) + "\n").encode("utf-8")
        assert log.equal(active, restored) and log.equal(restored, target)
        assert raw == active.dump() == target.dump() == restored.dump()
        versions.append(target)
        replicas.append(restored)
        reference.append(raw)
        sender = target
    return len(versions)


def check_files():
    base = b'{"a":1}\n{"n":2}\n'
    after = b'{"a":1}\n{"n":3}\n'
    for mode in (False, True):
        patch = delta_files.pack(base, after, log=mode)
        assert delta_files.apply(base, patch, len(after)) == after
        for before, p, limit in ((after, patch, 1000), (base, patch[:-1], 1000),
                                 (base, patch, len(after)-1), (base, b"other", 1000)):
            try:
                delta_files.apply(before, p, limit)
            except ValueError:
                continue
            raise AssertionError("Bad patch or size accepted")
    a = b"x" * (1 << 20)
    for b, c in ((a, a), (a, a+b"!"), (a+b"u", a+b"v"), (b"", b"")):
        assert delta_files.compare(BytesIO(b), BytesIO(c)) == (b == c)


def check_baselines():
    rng = Random(234)
    for n in (0, 1, 12, 31, 128, 1024):
        a = rng.randbytes(n)
        for b in (b"", a, a[:n//2], b"x"+a, a+b"x", a[:n//2]+b"x"+a[n//2:],
                  a[::-1], a[1:], rng.randbytes(n)):
            assert bench.span_restore(a, bench.span_pack(a, b)) == b
            assert bench.zdict_restore(a, bench.zdict_pack(a, b)) == b
    report = bench.benchmark(seed=5, versions=12, pairs=3, size=1024, rounds=1)
    assert len(report["reports"]) == 5


def run():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    n = test_version_log.run()
    m = test_byte_delta.run()
    stats = test_workload.run()
    versions = check_replication()
    check_files()
    check_baselines()
    print(f"Passed {n} log groups, {m} byte groups and {stats['linear_cases']} workload cases.")
    print(f"Verified {versions} branched replicas, file operations and benchmark controls.")


if __name__ == "__main__":
    run()
