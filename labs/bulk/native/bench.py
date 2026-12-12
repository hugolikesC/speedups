"""Small reproducible comparisons. Input construction and verification are untimed."""
import argparse
import math
from random import Random
from statistics import median
from time import process_time_ns

if __package__:
    from .bitgroups import Panel
else:
    from bitgroups import Panel


def workloads():
    # label, rows, filters, variable weight bits, extra groups, density mode
    for label, n, k, width, ng, mode in (
        ("tiny", 64, 4, 0, 0, "broad"),
        ("unit", 4096, 192, 0, 0, "mixed"),
        ("wide_unit", 32768, 128, 0, 0, "broad"),
        ("dense", 8192, 128, 12, 2, "broad"),
        ("sparse", 8192, 192, 12, 2, "mixed"),
        ("tail", 32771, 96, 10, 2, "mixed"),
        ("rare", 32771, 96, 24, 2, "rare"),
    ):
        r = Random(8247 + n + k)
        columns = [r.getrandbits(n) for _ in range(32)]
        if mode == "broad":
            columns = [x | r.getrandbits(n) for x in columns]
        groups = [r.getrandbits(n) for _ in range(ng)]
        filters = []
        for _ in range(2*k):
            ids = r.sample(range(len(columns)), 11 if mode == "rare" else 5)
            filters.append((ids[:2], ()) if mode == "broad" else (ids[:3], ids[3:]))
        weights = [r.getrandbits(n) for _ in range(width)] if width else None
        yield label, Panel(n, columns, filters[:k], groups=groups, weight_planes=weights), filters[k:]


def timed(call, count):
    start = process_time_ns()
    for _ in range(count):
        result = call()
    return (process_time_ns() - start) / (1000 * count), result


def benchmark(path, trials):
    print("case\trows\tqueries\tgroups\tplanes\tbytes\tfirst_pack_us\tpack_us\t"
          "python_us\tnative_us\tspeedup\tfresh_py_us\tfresh_native_us\tfresh_speedup\tbreak_even_batches\tchecksum")
    for name, panel, fresh in workloads():
        setup = lambda: panel.native(path)
        first, ready = timed(setup, 1)
        expected = [panel.python(), panel.python(fresh)]
        if ready.run() != expected[0] or ready.run(fresh) != expected[1]:
            raise AssertionError(name)
        repeat = 64 if name == "tiny" else 3 if name == "unit" else 1
        packs, times = [], [[], [], [], []]
        methods = (panel.python, ready.run, lambda: panel.python(fresh), lambda: ready.run(fresh))
        for trial in range(trials):
            cost, other = timed(setup, 1)
            if other.run() != expected[0]:
                raise AssertionError(name)
            packs.append(cost)
            for j in range(4):
                index = (trial + j) % 4
                cost, observed = timed(methods[index], repeat)
                if observed != expected[index//2]:
                    raise AssertionError(name)
                times[index].append(cost)
        plain, native, fresh_py, fresh_native = map(median, times)
        pack = median(packs)
        batches = math.ceil(pack/(fresh_py-fresh_native)) if fresh_native < fresh_py else "-"
        print(name, panel.n, ready.count, ready.width//2, len(panel.variable),
              ready.buffer_bytes, f"{first:.3f}", f"{pack:.3f}", f"{plain:.3f}",
              f"{native:.3f}", f"{plain/native:.3f}",
              f"{fresh_py:.3f}", f"{fresh_native:.3f}", f"{fresh_py/fresh_native:.3f}", batches,
              sum(sum(row) for group in expected for row in group), sep="\t")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("library")
    args.add_argument("--trials", type=int, choices=range(1, 10, 2), default=5)
    options = args.parse_args()
    benchmark(options.library, options.trials)
