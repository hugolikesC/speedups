"""Local JSON command line for offline batch construction and timed dispatch."""
from __future__ import annotations

import argparse
import json
import sys

if __package__:
    from . import dispatch, packing, pairing, oracle
else:
    import dispatch, packing, pairing, oracle


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def _constant(text):
    raise ValueError(f"nonfinite JSON value {text!r}")


def load(stream):
    spec = json.load(stream, object_pairs_hook=_object, parse_constant=_constant)
    if (not isinstance(spec, dict) or set(spec) != {"jobs", "limits"}
            or not isinstance(spec["limits"], dict) or not isinstance(spec["jobs"], list)):
        raise ValueError("expected a limits object and a jobs array")
    if not all(isinstance(item, dict) for item in spec["jobs"]):
        raise ValueError("every job must be an object")
    return spec


def _bound(jobs, caps, quality):
    if quality == "strong":
        if __package__:
            from .matching_bound import lower_bound
        else:
            from matching_bound import lower_bound
        return lower_bound(jobs, caps)
    if quality != "basic":
        raise ValueError("unknown bound")
    result = 0
    for group in packing._group(jobs, caps).values():
        certified = pairing.solve(group, caps)
        if certified is not None:
            result += len(certified)
        else:
            weights = ((j.work, j.size) for j in group)
            result += oracle.lower_bound(weights, (caps.work, caps.size, caps.count))
    return result


def batches(spec, method="auto", bound="none"):
    """Construct and validate disjoint batches. Optional lower bounds cost extra."""
    caps = packing.Caps(**spec["limits"])
    items = [packing.Item(**row) for row in spec["jobs"]]
    result = packing.pack(items, caps, method=method)
    packing.validate(items, caps, result)
    output = {
        "method": method, "jobs": len(items), "batch_count": len(result),
        "batches": [{
            "lane": group[0].lane,
            "ids": [job.id for job in group],
            "work": sum(job.work for job in group),
            "size": sum(job.size for job in group),
        } for group in result],
    }
    if bound != "none":
        lower = _bound(items, caps, bound)
        if lower > len(result):
            raise RuntimeError("packing conflicts with its lower bound")
        output.update(lower_bound=lower, optimality_proved=(lower == len(result)))
    return output


def schedule(spec, policy="compare"):
    """Select a timed order, and check every admission and in-flight constraint."""
    limits = dispatch.Limits(**spec["limits"])
    jobs = [dispatch.Job(**job) for job in spec["jobs"]]
    candidates = ("fifo", "fit") if policy == "compare" else (policy,)
    options = {}
    for key in candidates:
        runs = dispatch.simulate(jobs, limits, key)
        dispatch.validate(jobs, limits, runs)
        options[key] = runs

    def rank(key):
        runs = options[key]
        end = max((r.end_ms for r in runs), default=0)
        waits = sorted(r.start_ms - r.job.arrival_ms for r in runs)
        tail = waits[(95*len(waits)-1)//100] if waits else 0
        cost = sum((r.start_ms - r.job.arrival_ms)*r.job.seats for r in runs)
        return end, tail, cost

    selected = min(options, key=rank)
    chosen = options[selected]
    summary = dispatch.metrics(chosen)
    lower = dispatch.lower_bound_ms(jobs, limits)
    if lower > summary["makespan_ms"]:
        raise RuntimeError("schedule conflicts with its lower bound")
    return {
        "policy": selected, "metrics": summary, "lower_bound_ms": lower,
        "optimal_makespan_proved": lower == summary["makespan_ms"],
        "runs": [{"id": r.job.id, "start_ms": r.start_ms, "end_ms": r.end_ms}
                 for r in chosen],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    batch = commands.add_parser("pack", help="make disjoint batches by work, size and count")
    batch.add_argument("--method", choices=packing.METHODS, default="auto")
    batch.add_argument("--bound", choices=("none", "basic", "strong"), default="none")
    timed = commands.add_parser("dispatch", help="order jobs by release, quotas and duration")
    timed.add_argument("--policy", choices=("compare", "fifo", "fit", "first", "heavy",
                                           "long", "short"), default="compare")
    for command in (batch, timed):
        command.add_argument("input", nargs="?", default="-", help="JSON file or - for stdin")
    args = parser.parse_args()
    try:
        if args.input == "-":
            data = load(sys.stdin)
        else:
            with open(args.input, encoding="utf-8") as stream:
                data = load(stream)
        if args.command == "pack":
            result = batches(data, args.method, args.bound)
        else:
            result = schedule(data, args.policy)
        print(json.dumps(result, allow_nan=False, indent=2))
    except (ValueError, TypeError, OSError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
