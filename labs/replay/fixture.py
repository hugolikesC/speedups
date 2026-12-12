"""Deterministic telemetry archive pipeline for local replay experiments.

Each compact descriptor generates one synthetic shard of five-bit readings.
Only compression nodes are checkpoints. The report joins independent branches
for group metrics and validation. No archive files are retained.
"""

import hashlib
import zlib
from collections.abc import Callable

from replay import Node


CHANGES = ("one", "equivalent", "version", "config", "all")
_READINGS = bytes(i % 32 for i in range(256))


def make_workflow(count=16, change="base", *, size=65536) -> list[Node]:
    """Use size raw bytes per shard. All edits are relative to the base graph.

    The one and all cases replace data batches. Equivalent injects whitespace,
    version bumps the transform version with identical semantics, and config
    selects a different compression level.
    """
    if type(count) is not int or not 1 <= count <= 10000:
        raise ValueError("count must be an integer from 1 through 10000")
    if type(size) is not int or size < 1:
        raise ValueError("size must be a positive integer")
    if change not in ("base", *CHANGES):
        raise ValueError("unknown change")

    nodes = []
    version = "2" if change == "version" else "1"
    level = 1 if change == "config" else 6
    for i in range(count):
        revision = 2 if change == "all" else 0
        if change == "one" and i == 0:
            revision = 1
        descriptor = f"station-{i:05d} batch-{revision}"
        if change == "equivalent" and i == 0:
            descriptor = "  " + descriptor.replace(" ", "\t ") + "  "
        nodes.append(Node(f"normalize-{i}", "normalize", "1", {"text": descriptor}))
        settings = {"size": size, "level": level, "zlib": zlib.ZLIB_RUNTIME_VERSION}
        nodes.append(Node(f"compress-{i}", "compress", version, settings,
                          {"descriptor": f"normalize-{i}"}, checkpoint=True))

    report_deps = {}
    for group, start in enumerate(range(0, count, 4)):
        indices = range(start, min(start + 4, count))
        members = {f"station-{i:05d}": f"compress-{i}" for i in indices}
        for op in ("reduce", "check"):
            name = f"{op}-{group}"
            nodes.append(Node(name, op, "1", {}, members.copy()))
            report_deps[name] = name
    nodes.append(Node("report", "report", "1", {}, report_deps))
    return nodes


def _normalize(params, inputs):
    return " ".join(params["text"].split())


def _compress(params, inputs):
    descriptor = inputs["descriptor"]
    station, batch = descriptor.split()
    if params["zlib"] != zlib.ZLIB_RUNTIME_VERSION:
        raise ValueError("zlib version differs from workflow settings")
    raw = hashlib.shake_256(descriptor.encode("ascii")).digest(params["size"])
    raw = raw.translate(_READINGS)
    packed = zlib.compress(raw, params["level"])
    if zlib.decompress(packed) != raw:
        raise ValueError("archive round trip failed")
    return {
        "station": station, "batch": batch, "level": params["level"],
        "raw_bytes": len(raw), "packed_bytes": len(packed),
        "sha256": hashlib.sha256(packed).hexdigest(),
    }


def _reduce(params, inputs):
    return {
        "shards": len(inputs),
        "raw_bytes": sum(row["raw_bytes"] for row in inputs.values()),
        "packed_bytes": sum(row["packed_bytes"] for row in inputs.values()),
    }


def _check(params, inputs):
    if len({(r["level"], r["raw_bytes"]) for r in inputs.values()}) != 1:
        raise ValueError("inconsistent archive settings in group")
    manifest = []
    for station, row in sorted(inputs.items()):
        if row["station"] != station or row["packed_bytes"] <= 0:
            raise ValueError("invalid archive entry")
        manifest.append([station, row["batch"], row["level"], row["sha256"]])
    return manifest


def _report(params, inputs):
    groups = range(len(inputs) // 2)
    totals = {
        field: sum(inputs[f"reduce-{g}"][field] for g in groups)
        for field in ("shards", "raw_bytes", "packed_bytes")
    }
    totals["manifest"] = [row for g in groups for row in inputs[f"check-{g}"]]
    return totals


def make_handlers() -> dict[str, Callable]:
    return {"normalize": _normalize, "compress": _compress, "reduce": _reduce,
            "check": _check, "report": _report}
