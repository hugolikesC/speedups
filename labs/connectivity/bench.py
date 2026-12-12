"""Measure one-off, offline, and online threshold connectivity from raw inputs."""

import argparse
import hashlib
from itertools import chain
import json
import platform
from random import Random
from statistics import median
from time import perf_counter_ns as now

if __package__:
    from .thresholds import MergeHistory, Network, ThresholdIndex, Traversal, UnionSweep
    from .workloads import CASES, generate
else:
    from thresholds import MergeHistory, Network, ThresholdIndex, Traversal, UnionSweep
    from workloads import CASES, generate

METHODS = {
    "one_off": None,
    "traversal": Traversal,
    "sweep": UnionSweep,
    "history": MergeHistory,
    "sparse": ThresholdIndex,
}


class FixedSeven:
    """Specialized comparison only for the known, constant limit in ties."""

    def __init__(self, network):
        self.net = network
        self.labels = network.partition(7)

    def connected(self, u, v, threshold):
        return self.batch(self.net.queries([(u, v, threshold)]))[0]

    def batch(self, packet):
        if packet.lowest != 7 or packet.highest != 7:
            raise ValueError("FixedSeven expects every threshold to equal 7")
        labels = self.labels
        return [labels[u] == labels[v] for u, v, _ in packet.rows]


def require_same(got, expected, label):
    if got != expected:
        raise AssertionError(f"Differing answers from {label}")


def cold_query(backend, n, edges, query):
    start = now()
    net = Network(n, edges)
    engine = backend(net) if backend else net
    answer = engine.connected(*query) if backend else net.connected_once(*query)
    return now() - start, answer


def stream(backend, n, edges, packets):
    answers = []
    batch_ns = 0
    start = now()
    net = Network(n, edges)
    engine = backend(net) if backend else net
    run = engine.batch if backend else net.sweep_once
    built = now()
    for i, raw in enumerate(packets):
        checked = net.queries(raw)
        a = now()
        answers.append(run(checked))
        b = now()
        batch_ns += b - a
        if i == 0:
            first_ns = b - start
    return {
        "build_ns": built - start,
        "first_packet_ns": first_ns,
        "stream_ns": b - start,
        "checked_batch_ns": batch_ns,
    }, answers


def all_known(n, edges, packets):
    # A stronger offline baseline when every future query can be delayed.
    start = now()
    net = Network(n, edges)
    answers = net.sweep_once(chain.from_iterable(packets))
    return now() - start, answers


def benchmark(case, config):
    n, q, b = config["vertices"], config["queries"], config["batches"]
    edges, packets = generate(case, n, q, b, config["seed"])
    reference = UnionSweep(Network(n, edges))
    expected = [reference.batch(raw) for raw in packets]
    flat = list(chain.from_iterable(expected))
    del reference
    backends = METHODS.copy()
    if case == "ties":
        backends["fixed_cut"] = FixedSeven
    methods = list(backends)
    if config["skip_traversal"]:
        methods.remove("traversal")
    timings = {name: [] for name in methods}
    joint = []
    rng = Random(config["seed"] + 2)
    order = methods + ["all_known"]
    for _ in range(config["rounds"]):
        rng.shuffle(order)
        for name in order:
            if name == "all_known":
                elapsed, answers = all_known(n, edges, packets)
                require_same(answers, flat, name)
                joint.append(elapsed)
            else:
                backend = backends[name]
                elapsed, scalar = cold_query(backend, n, edges, packets[0][0])
                require_same(scalar, flat[0], name + " scalar")
                record, answers = stream(backend, n, edges, packets)
                require_same(answers, expected, name + " packets")
                record["single_query_ns"] = elapsed
                timings[name].append(record)
            del answers
    measurements = {}
    for name, rows in timings.items():
        metrics = {key: median(row[key] for row in rows) for key in rows[0]}
        metrics["checked_ns_per_query"] = metrics["checked_batch_ns"] / (q * b)
        metrics["rounds"] = rows
        measurements[name] = metrics
    return {
        "case": case,
        "input_edges": len(edges),
        "query_count": q * b,
        "true_count": sum(flat),
        "single_query": packets[0][0],
        "answers_sha256": hashlib.sha256(bytes(flat)).hexdigest(),
        "all_known_sweep_ns": median(joint),
        "all_known_rounds_ns": joint,
        "methods": measurements,
    }


def show(result):
    print()
    print(f"{result['case']}   {result['input_edges']} edges   "
          f"{result['true_count']}/{result['query_count']} true   "
          f"all known in advance {result['all_known_sweep_ns']/1e6:.3f} ms")
    print("method        build ms    one ms   first ms   stream ms   checked ns/q")
    for name, row in result["methods"].items():
        print(f"{name:12} {row['build_ns']/1e6:9.3f} "
              f"{row['single_query_ns']/1e6:9.3f} {row['first_packet_ns']/1e6:10.3f} "
              f"{row['stream_ns']/1e6:11.3f} {row['checked_ns_per_query']:14.1f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="Set smaller defaults")
    parser.add_argument("--json", action="store_true", help="Include individual timings")
    parser.add_argument("--vertices", type=int)
    parser.add_argument("--queries", type=int, help="Number of queries per packet")
    parser.add_argument("--batches", type=int, help="Number of packets per stream")
    parser.add_argument("--rounds", type=int)
    parser.add_argument("--seed", type=int, default=3049)
    parser.add_argument("--case", nargs="+", choices=CASES, default=CASES)
    parser.add_argument("--skip-traversal", action="store_true",
                        help="Skip bidirectional searches for larger runs")
    args = parser.parse_args()
    config = dict(seed=args.seed, skip_traversal=args.skip_traversal)
    for attr, base, quick in (("vertices", 576, 144), ("queries", 1024, 256),
                              ("batches", 3, 2), ("rounds", 3, 2)):
        value = getattr(args, attr)
        if value is None:
            value = quick if args.quick else base
        if value < (2 if attr == "vertices" else 1):
            parser.error("Use at least two vertices and positive sizes for all other inputs")
        config[attr] = value
    system = dict(runtime=platform.python_implementation(), python=platform.python_version(),
                  architecture=platform.machine(), os=platform.system())
    if not args.json:
        print(*system.values())
        print(f"{config['vertices']} vertices, {config['batches']} packets of "
              f"{config['queries']}, median of {config['rounds']} rounds, seed {config['seed']}")
        print("One, first and stream include all setup. Checked ns/q excludes setup and validation.")
    results = []
    for case in args.case:
        result = benchmark(case, config)
        if args.json:
            results.append(result)
        else:
            show(result)
    if args.json:
        print(json.dumps(dict(system=system, config=config, results=results), sort_keys=True))


if __name__ == "__main__":
    main()
