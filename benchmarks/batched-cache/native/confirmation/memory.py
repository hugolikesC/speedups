"""Trace peak and retained allocations or summarize three saved runs."""
from hashlib import sha256
import os
import platform
import sys

import drive as d
from drive import m, n, require, t

here = d.HERE
probe = d.module("O/probe")
labels = ("lru_k", "lru_p", "unlimited", "chain")


def inputs():
    paths = ["memory.py", "O/probe.py", "../chain/chain.py", "../chain/chain.c"]
    return {key: sha256((here / key).read_bytes()).hexdigest() for key in paths}


def measure():
    require(os.environ.get("PYTHONHASHSEED") == m.HASH_SEED and not sys.flags.ignore_environment,
            "use PYTHONHASHSEED=280173")
    with n.compiled() as (_, methods, _):
        data = probe.measure(methods["chain"])
    data.update(sources=inputs(), hash_seed=m.HASH_SEED, os=platform.system(),
                machine=platform.machine())
    data["sha256"] = m.signature(data)
    verify(data, platform.python_version())
    print(n.save(data))


def verify(data, version):
    require(data["sha256"] == m.signature(data) and data["sources"] == inputs(), "digest")
    require(data["python"] == list(map(int, version.split("."))) and
            data["hash_seed"] == m.HASH_SEED, "runtime")
    require(data["label_size_B"] == 1024 and data["checkpoints_zero_based"] == [11, 12, 24],
            "setup")
    cases = [(k, name) for k in m.CAPS for name in probe.CASES]
    for case, (k, name) in zip(data["cases"], cases, strict=True):
        batches = probe._batches(name)
        size, traces = d.expected_calls(batches, k)
        require((k, name, size) == (case["K"], case["name"], case["P"]), "case")
        counts = d.work(traces)
        require([case["requests"], case["unique"]] == counts["direct"], "workload")
        require(set(case["methods"]) == set(labels), "method list")
        for key, limit, calls in zip(labels, (k, size, None, k),
                                     ("lru", "larger", "unlimited", "chain"), strict=True):
            rec = case["methods"][key]
            require(rec["limit"] == limit and rec["calls"] == counts[calls][0], "calls")
            seen = set()
            retained = []
            for i, ids in enumerate(batches):
                seen.update(ids)
                if i in probe.CHECKPOINTS:
                    retained.append(len(seen) if limit is None else min(limit, len(seen)))
            require(retained == rec["modeled_entries"], "resident count")
            for kind in ("none", "bytes"):
                row = rec[kind]
                values = [row[key] for key in ("collect_peak_B", "outputs_live_B",
                                               "drop_peak_B", "released_B")]
                require(len(row["suspended_B"]) == 3 and
                        all(type(x) is int and x >= 0 for x in values + row["suspended_B"]),
                        "memory samples")
                require(row["drop_peak_B"] > 0 and row["collect_peak_B"] > 0, "peaks")


def report():
    print("""# Allocation peaks and retained answers

[Method and scope](O/README.md) · [Timed comparison](RESULTS.md)

Each row is one trace with caller-owned inputs and reference answers
already prepared. Collect retains the output lists through exhaustion.
Drop discards each output. The suspended columns give live traced bytes
after lists 12, 13 and 25 in the drop run. Wide cases put the unusual list
at position 13. All allocation sizes are **bytes**. Entry counts are the
modeled resident answers after list 13. Released samples follow exhaustion.
These are individual Python allocator observations on one machine. They
exclude memory outside the trace and do not measure process size or speed.

LRU K is the conventional limit. LRU P permanently allows as many entries
as the batch method may use temporarily. Unlimited holds all distinct IDs.
Chain trims to K after answering each list. Each method has two traces,
one for distinct 1,024-byte results and one returning the same None object.
""")
    for tag, version in t.VERSIONS.items():
        name = f"memory-{tag}.json"
        data = d.read(name)
        verify(data, version)
        for kind, desc in (("bytes", "1,024-byte labels"), ("none", "Shared None")):
            print(f"## Python {version} · {desc}\n\n[Raw samples]({name})\n")
            t.table("Stream", "K", "P", "Method", "Calls", "Entries", "Collect peak",
                    "Output live", "Drop peak", "After 12", "After 13", "After 25", "Released")
            for case in data["cases"]:
                for key in labels:
                    rec = case["methods"][key]
                    s = rec[kind]
                    t.row(case["name"], case["K"], case["P"], key, rec["calls"],
                          rec["modeled_entries"][1], s["collect_peak_B"], s["outputs_live_B"],
                          s["drop_peak_B"], *s["suspended_B"], s["released_B"])
            print()
    print("[Study guide](README.md)")


if __name__ == "__main__":
    if sys.argv[1:] == ["--measure"]:
        measure()
    else:
        require(len(sys.argv) == 1, "expected no arguments or --measure")
        report()
