"""Measure traced allocations of one trusted _fastrows build and two direct writers."""

import argparse
from array import array
import gc
import hashlib
from importlib.machinery import ExtensionFileLoader
from importlib.util import module_from_spec, spec_from_file_location
import io
import json
from pathlib import Path
import struct
import sys
import sysconfig
import tracemalloc


def reference(names, values):
    rows = sorted(zip(names, values, strict=True))
    text = json.dumps(rows, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    return (text + "\n").encode("ascii")


class SortedJSON:
    __slots__ = ("names",)

    def __init__(self, names):
        self.names = names

    def encode(self, values):
        return reference(self.names, values)

    def clear(self):
        pass


def quoted(text):
    return json.encoder.encode_basestring_ascii(text).encode("ascii")


class FixedBuffer:
    """Sort labels once and stream known-valid scalars into a fresh buffer."""

    __slots__ = ("order", "ends", "layout")

    def __init__(self, names):
        # Pack all prefixes into one object. The two tables hold the source
        # index and the exclusive end of each prefix in that byte string.
        self.order = array("I", sorted(range(len(names)), key=names.__getitem__))
        self.ends = array("I")
        layout = io.BytesIO()
        for i in self.order:
            layout.write(b"],[" if self.ends else b"[[")
            layout.write(quoted(names[i]))
            layout.write(b",")
            self.ends.append(layout.tell())
        self.layout = layout.getvalue()

    def encode(self, values):
        buffer = io.BytesIO()
        write = buffer.write
        start = 0
        for i, end in zip(self.order, self.ends):
            write(self.layout[start:end])
            start = end
            x = values[i]
            if x is None:
                write(b"null")
            elif type(x) is int:
                write(str(x).encode("ascii"))
            else:
                write(quoted(x))
        write(b"]]\n" if self.order else b"[]\n")
        return buffer.getvalue()

    def clear(self):
        pass


def row(width, serial):
    # All changes preserve escaped length. Both null and "ok" take four bytes.
    start = 10**12 + 10000 * serial
    marker = "ok" if serial % 2 else None
    cells = []
    for i in range(0, width, 4):
        cells.extend((start + i, -start - i, f"v{serial:04x}/{i:04x}°\n", marker))
    return tuple(cells)


def verify(got, expected):
    if type(got) is not bytes or got != expected:
        raise AssertionError("wrong scalar report")


def trace(make, names, steps, fresh=False):
    """Take one continuous trace. Integer steps are stream block endpoints."""
    if tracemalloc.is_tracing():
        raise RuntimeError("run with tracemalloc initially off")
    # Avoid retaining traced Python counters or building reports between samples.
    plan = tuple((key, data, expected, array("q", [0]) * 3)
                 for key, data, expected in steps)
    pending = iter(plan)
    width = len(names)
    writer = None
    enabled = gc.isenabled()
    gc.disable()
    try:
        gc.collect()
        tracemalloc.start(1)
        for key, data, expected, counts in pending:
            # Clear free-list entries left by the previous counter read.
            gc.collect()
            tracemalloc.reset_peak()
            if key == "make":
                writer = make(names)
            elif key == "clear":
                if writer.clear() is not None:
                    raise AssertionError("clear must return None")
            elif key == "drop":
                writer = None
            elif key == "one_shot":
                reply = make(names).encode(data)
            elif type(key) is int:
                # Generate inputs inside these blocks. After each call the only
                # possible owner of the tuple or its reply is the implementation.
                if writer is None and not fresh:
                    writer = make(names)
                for serial, wanted in data:
                    values = row(width, serial)
                    if fresh:
                        writer = make(names)
                    reply = writer.encode(values)
                    verify(reply, wanted)
                    del values, reply
                    if fresh:
                        writer = None
            else:
                reply = writer.encode(data)
            counts[0], counts[1] = tracemalloc.get_traced_memory()
            if expected is not None:
                verify(reply, expected)
                del reply
            gc.collect()
            counts[2] = tracemalloc.get_traced_memory()[0]
    finally:
        tracemalloc.stop()
        if enabled:
            gc.enable()

    before = 0
    result = {}
    for key, _, expected, (live, peak, held) in plan:
        stats = dict(peak=peak, extra_peak=peak - before, retained=held)
        if expected is not None:
            stats["with_reply"] = live
        result[str(key)] = stats
        before = held
    return result


def intervals(truth, checkpoints):
    return [(end, truth[start:end], None)
            for start, end in zip((0,) + checkpoints[:-1], checkpoints)]


def study(width, checkpoints, methods):
    names = tuple(f"field/{(109 * i + 7) % width:04x}" for i in range(width))
    first = row(width, 0)
    equal = row(width, 0)
    sparse = (first[0] + 1,) + first[1:]
    dense = row(width, 1)
    expanded = dense[:2] + ("\U0001f600" * 2048,) + dense[3:]
    # Nothing in this plan owns the stream input tuples.
    truth = tuple((i, reference(names, row(width, i))) for i in range(checkpoints[-1]))
    original = truth[0][1]
    changed = reference(names, sparse)
    long_reply = reference(names, expanded)
    if any(len(wire) != len(original) for _, wire in truth) or len(changed) != len(original):
        raise AssertionError("variable wire length")
    calls = [
        ("make", None, None),
        ("initial", first, original),
        ("same_tuple", first, original),
        ("equal_tuple", equal, original),
        ("sparse", sparse, changed),
        ("dense", dense, truth[1][1]),
        ("expand_text", expanded, long_reply),
        ("shrink_text", dense, truth[1][1]),
        ("clear", None, None),
        ("after_clear", first, original),
        ("drop", None, None),
        ("one_shot", first, original),
    ]
    blocks = intervals(truth, checkpoints)
    tail = [("clear", None, None), ("drop", None, None)]
    result = {}
    for name, make in methods:
        # Warm outside the traces and also check a snapshot across an update and clear.
        warm = make(names)
        snapshot = warm.encode(first)
        verify(snapshot, original)
        verify(warm.encode(dense), truth[1][1])
        warm.clear()
        del warm
        verify(snapshot, original)
        del snapshot
        single = trace(make, names, calls)
        reuse = trace(make, names, blocks + tail)
        fresh = trace(make, names, blocks, fresh=True)
        for series in (reuse, fresh):
            last = series[str(checkpoints[-1])]["retained"]
            series["retained_growth"] = last - series["1"]["retained"]
        result[name] = dict(calls=single, reused_stream=reuse, fresh_stream=fresh)
    return dict(width=width, reply_bytes=len(original), expanded_reply_bytes=len(long_reply),
                checkpoints=checkpoints, methods=result)


def load_extension(path):
    if (sys.implementation.name != "cpython" or sys.version_info < (3, 10)
            or sysconfig.get_config_var("Py_GIL_DISABLED") in (1, "1")):
        raise RuntimeError("requires a GIL-enabled CPython 3.10+ build")
    if ".cpython-" in path.name and not path.name.endswith(sysconfig.get_config_var("EXT_SUFFIX")):
        raise ValueError("extension tag does not match this interpreter")
    spec = spec_from_file_location("_fastrows", path)
    if spec is None or not isinstance(spec.loader, ExtensionFileLoader):
        raise ValueError("expected a built extension for this interpreter")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.make


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("extension", type=Path)
    parser.add_argument("--source", type=Path, help="optional rows.c used for this build")
    args = parser.parse_args()
    path = args.extension.resolve(strict=True)
    report = dict(
        probe_source_sha256=digest(Path(__file__)),
        extension_binary_sha256=digest(path),
        extension_source_sha256=digest(args.source) if args.source else None,
        python=sys.version.split()[0],
        implementation=sys.implementation.name,
        pointer_bits=struct.calcsize("P") * 8,
        units="bytes",
        tracer="tracemalloc",
    )
    make = load_extension(path)
    methods = (("native", make), ("sorted_json", SortedJSON), ("fixed_buffer", FixedBuffer))
    # Show process-level startup drift before the width comparisons. No input
    # fields or prior writers are kept alive between these constructions.
    empty = tuple((i, b"[]\n") for i in range(2048))
    control = intervals(empty, (1, 8, 32, 128, 512, 2048))
    report["native_empty_fresh"] = trace(make, (), control, fresh=True)
    sizes = ((16, (1, 8, 32, 128, 512)), (256, (1, 8, 32, 128)), (4096, (1, 8, 32)))
    report["results"] = [study(width, points, methods) for width, points in sizes]
    print(json.dumps(report, sort_keys=True, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
