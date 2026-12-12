"""Check rejected observations and optionally replay every distinct set of requests."""
import argparse
from copy import deepcopy

import runner as r
from runner import m, require


def negative():
    record = r.read("apps-16-315-131047.json")
    r.verify(record)
    errors = [
        (("cases", 0, "rounds", 0, "order"), [], True),
        (("cases", 0, "rounds", 0, "ns", "flat"), True, True),
        (("cases", 0, "rounds", 1, "ns", "flat"), 9999, False),
        (("cases", 0, "work", "flat", 0), 1, True),
        (("cases", 0, "frames"), 9999, True),
        (("cases", 1, "answer_sha256"), "0"*64, True),
        (("methods", 0), "fake", True),
        (("sources", "runner.py"), "0"*64, True),
        (("build_ns", "flat"), False, True),
        (("stage",), "apps-32", True),
        (("stage",), "transfer-16", True),
        (("seed",), 0, True),
    ]
    for path, val, rehash in errors:
        data = deepcopy(record)
        target = data
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = val
        if rehash:
            data["sha256"] = m.signature(data)
        try:
            r.verify(data)
        except ValueError:
            continue
        raise AssertionError(f"accepted changed recording at {path}")
    print(f"Rejected {len(errors)} changed records.")


def replay(include_history):
    total = 0
    with r.compiled() as (_, methods, _):
        for stage in r.SPLITS:
            if stage == "source" and not include_history:
                continue
            for seed in m.SEEDS:
                for k in m.CAPS:
                    data = r.read(f"{stage}-{k}-315-{seed}.json")
                    r.verify(data)
                    for c, case in zip(data["cases"], r.cases(stage, seed), strict=True):
                        name, fn, batches = case
                        truth = m.check.expected(fn, batches)
                        require(c["name"] == name and len(batches) == c["frames"]
                                and sum(map(len, truth)) == c["outputs"]
                                and m.fingerprint(batches, truth) == c["answer_sha256"],
                                "different input or answer")
                        for key in data["methods"]:
                            kind = key if key in m.SIMPLE else "scratch"
                            work = m.check.inspect(kind, methods[key], fn, batches, k, truth)
                            require(work == c["work"][key], "different work")
                            total += 1
    print(f"Replayed {total} method and stream combinations, including all list boundaries.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true", help="requires C tools, no history")
    parser.add_argument("--history", action="store_true", help="replay with a full clone")
    args = parser.parse_args()
    negative()
    if args.replay or args.history:
        replay(args.history)
