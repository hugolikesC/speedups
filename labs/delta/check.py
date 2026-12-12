"""Run all deterministic tests without a network, files or third-party packages."""

from io import BytesIO
import json
from random import Random

if __package__:
    from . import bench, delta_files, test_byte_delta, test_log_controls, test_paged, test_version_log, test_workload
    from . import version_log as log
    from .workload import Config, generate
else:
    import bench
    import delta_files
    import test_byte_delta
    import test_log_controls
    import test_paged
    import test_version_log
    import test_workload
    import version_log as log
    from workload import Config, generate


def check_replication():
    """Deliver every patch to a separate replica and compare every byte."""
    versions = []
    replicas = []
    reference = []
    archive = log.Archive()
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
        assert log.equal(archive.apply(parent_patch), target)
        assert raw == active.dump() == target.dump() == restored.dump()
        versions.append(target)
        replicas.append(restored)
        reference.append(raw)
        sender = target
    return len(versions)


def check_archive():
    from dataclasses import replace

    trunk = log.ROOT.append({"series": "weather"})
    left, right = trunk.append({"mm": 4}), trunk.append({"mm": 6})
    a, b = log.diff(trunk, left), log.diff(trunk, right)
    receiver = log.Archive(log.load(trunk.dump()))
    x = receiver.apply(a)
    assert receiver.apply(a) is x
    assert receiver.add(left) is x
    assert log.equal(x, left)
    assert len(receiver) == 2
    for operation in (lambda: receiver.apply(b[:-1]), lambda: receiver.apply(b, 1),
                      lambda: receiver.add(replace(right, _digest=left._digest))):
        try:
            operation()
        except ValueError:
            continue
        raise AssertionError("An invalid state was committed")
    assert len(receiver) == 2
    receiver.discard(trunk)
    assert len(receiver) == 1
    try:
        receiver.apply(b)
    except ValueError:
        pass
    else:
        raise AssertionError("Missing parent should be reported")
    receiver.add(trunk)
    assert log.equal(receiver.apply(b), right)
    assert log.equal(receiver.apply(log.diff(right, log.ROOT)), log.ROOT)


def check_files():
    base = b'{"a":1}\n{"n":2}\n'
    after = b'{"a":1}\n{"n":3}\n'
    for options in ({}, {"log": True}, {"pages": True}):
        patch = delta_files.pack(base, after, **options)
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
    assert len(report["reports"]) == 6


def run():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    k = test_paged.run()
    n = test_version_log.run()
    m = test_byte_delta.run()
    stats = test_workload.run()
    versions = check_replication()
    check_archive()
    check_files()
    test_log_controls.run()
    check_baselines()
    print(f"Passed {k} page groups, {n} log groups, {m} byte groups and {stats['linear_cases']} workload cases.")
    print(f"Verified {versions} branched replicas, file operations and benchmark controls.")


if __name__ == "__main__":
    run()
