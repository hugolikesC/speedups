"""Measure retained allocations through the public TrackedMap interface."""

import argparse
from array import array
import csv
from functools import partial
import gc
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
import tracemalloc


LARGE = 512 * 1024
WIDTH = 8192


def target():
    default = (Path(__file__).resolve().parent / "../../../../speedups/tracked.py").resolve()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tracked", type=Path, default=default, help="path to tracked.py")
    args = parser.parse_args()
    spec = spec_from_file_location("tracked", args.tracked)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.TrackedMap


def constant(request, read):
    return True


def stock(request, read):
    return read("hold/" + request) is None


def linked(request, read):
    return read("inventory") is None and stock(request, read)


def answer(length, request, read):
    return b"*" * length


def from_state(request, read):
    return read("payload")


def scan(period, request, read):
    # All field names are generated during the trace, including equal copies.
    for i in range(1024):
        if read(f"bin-{i % period:04d}".ljust(WIDTH, ".")) is not None:
            return False
    return True


def shared(request, read):
    if request == "first":
        read("local")
    return read("x" * LARGE) is None


def visit(table, start, stop):
    for i in range(start, stop):
        table([f"rack-{i:06d}"])


def turnover(table):
    visit(table, 0, 512)
    yield "512"
    visit(table, 512, 8192)
    yield "8192"


def edit(table, start, stop, values):
    for i in range(start, stop):
        for value in values:
            table.update({f"spot-{i:06d}": value})


def cycle(table):
    edit(table, 0, 512, (1, None))
    yield "512"
    edit(table, 512, 8192, (1, None))
    yield "8192"


def burst(table):
    edit(table, 0, 8192, (1,))
    yield "filled"
    edit(table, 0, 8192, (None,))
    yield "deleted"


def fanout(table):
    visit(table, 0, 4096)
    yield "filled"
    table.update({"inventory": 1})
    table.update({"inventory": None})
    yield "invalidated"


def replace(table):
    visit(table, 0, 4)
    yield "four"
    visit(table, 4, 5)
    yield "fifth"


def stored(table):
    table.update({"payload": b"*" * LARGE})
    table(["label"])
    yield "observed"
    table.clear()
    yield "cache-only-clear"
    table.update({"payload": None})
    yield "deleted"


def retry(table):
    table(["sample"])
    yield "first"
    table(["sample"])
    yield "again"


def aliases(table):
    table(["first"])
    yield "one"
    table(["second"])
    yield "two"
    table.update({"local": 1})
    yield "one-survivor"


def long_requests(table):
    table(["r" * LARGE])
    yield "long"
    table(["r"])
    yield "short"


def fresh_frame(length):
    return {}, ["r" * length]


def paused(table):
    # map builds each input on demand without keeping the previous result.
    it = table.stream(map(fresh_frame, (LARGE, 1)))
    next(it)
    yield "long"
    table.clear()
    yield "paused-clear"
    next(it)
    yield "short"
    it.close()


def scenarios():
    # Each tuple contains a name, entry limit, link limit, callback and journal.
    yield "turnover", 32, 32, stock, turnover
    yield "entries-only", 32, 8192, stock, turnover
    yield "edges-only", 8192, 32, stock, turnover
    yield "all-fit", 8192, 8192, stock, turnover
    yield "cycle", 0, 0, constant, cycle
    yield "burst", 0, 0, constant, burst
    yield "fanout", 4096, 8192, linked, fanout
    yield "small", 4, 0, partial(answer, 64), replace
    yield "large", 4, 0, partial(answer, LARGE), replace
    yield "bypass", 0, 0, partial(answer, LARGE), replace
    yield "stored", 1, 1, from_state, stored
    for period in (1, 32, 33, 1024):
        yield f"missing-{period}", 2, 32, partial(scan, period), retry
    yield "aliases", 2, 3, shared, aliases
    yield "long-id", 1, 0, constant, long_requests
    yield "disabled", 0, 0, constant, long_requests
    yield "stream", 0, 0, constant, paused


def journal(table, phases):
    yield from phases
    table.clear()
    yield "cleared"


def measure(cls, entries, edges, callback, actions):
    def create():
        return cls(callback, {}, max_entries=entries, max_edges=edges)

    # Untraced replay collects public counters and warms the same code.
    warm = create()
    rows = [(stage, warm.stats, array("Q", [0, 0])) for stage in journal(warm, actions(warm))]
    del warm

    # Trace only new allocations after constructing an empty instance.
    table = create()
    script = journal(table, actions(table))
    steps = iter(rows)
    gc.collect()
    tracemalloc.start(1)
    try:
        for label, _, sample in steps:
            tracemalloc.reset_peak()
            if next(script) != label:
                raise AssertionError("stage order changed")
            sample[0] = tracemalloc.get_traced_memory()[1]
            gc.collect()
            sample[1] = tracemalloc.get_traced_memory()[0]
        if next(script, None) is not None:
            raise AssertionError("unexpected stage")
        del script, table
        gc.collect()
        released = tracemalloc.get_traced_memory()[0]
    finally:
        tracemalloc.stop()
    return rows, released


def main():
    cls = target()
    if tracemalloc.is_tracing():
        raise RuntimeError("Please start without an existing allocation trace")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    fields = cls(constant, {}).stats._fields
    writer.writerow(["case", "max_entries", "max_edges", "stage", *fields,
                     "peak_B", "retained_B", "after_drop_B"])
    for name, entries, edges, callback, actions in scenarios():
        rows, released = measure(cls, entries, edges, callback, actions)
        for stage, stats, sample in rows:
            writer.writerow([name, entries, edges, stage, *stats, *sample, released])


if __name__ == "__main__":
    main()
