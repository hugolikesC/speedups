"""Tests of the supplemental runner with generated smoke data only."""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path

from compare import HERE, measure, observations_hash, require, setup, verify
from scores import comparison, summarize


def reject(env, data, path, value, *, rehash=True, replay=False):
    invalid = deepcopy(data)
    node = invalid
    for name in path[:-1]:
        node = node[name]
    node[path[-1]] = value
    if rehash:
        invalid["observations_sha256"] = observations_hash(invalid)
    try:
        verify(env, invalid, replay=replay)
    except ValueError:
        return
    raise AssertionError(f"missed a defect at {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=HERE.parents[2])
    env = setup(parser.parse_args().repo.resolve())
    runs = []
    for repeat in (False, True):
        data = json.loads(json.dumps(measure(env, "smoke", repeat), allow_nan=False))
        verify(env, data, replay=True)
        branch, limits = data["cases"]
        require(branch["work"]["tracked"] == [13, 32], "branch counts")
        require(limits["work"]["tracked"] == [85, 853], "default counts")
        require(limits["work"]["bounded"] == [102, 1126], "tight counts")
        expect = dict(hits=64, evaluations=102, invalidations=1, evictions=33,
                      uncached=4, entries=64, edges=64)
        require(limits["stats"]["bounded"] == expect, "tight counter expectations")
        runs.append(data)
    total = summarize(runs)
    require(total["streams"] == 4 and total["outputs"] == 388, "pooling")
    require(total["methods"]["tracked"]["calls_saved"] == 192, "saved calls")
    require(total["methods"]["tracked"]["reads_saved"] == 718, "saved reads")
    score = comparison([11, 12, 10], [10, 10, 10], ["a", "b", "c"])
    require((score["wins"], score["wins_gt10"], score["ties"]) == (2, 1, 1), "strict wins")

    row = ["cases", 0]
    round0 = row + ["rounds", 0]
    reject(env, data, round0 + ["ns", "indexed"], 0)
    reject(env, data, round0 + ["ns", "tracked"], True)
    reject(env, data, round0 + ["ns", "tracked"], 999999999, rehash=False)
    reject(env, data, round0 + ["order"], [])
    reject(env, data, row + ["work", "bounded", 0], 0)
    reject(env, data, row + ["stats", "tracked", "entries"], 9)
    reject(env, data, row + ["answer_sha256"], "0"*64, replay=True)
    reject(env, data, ["summary", "outputs"], -1)
    reject(env, data, ["sources", "speedups/tracked.py"], "0"*64)
    print("OK. Synthetic cold runs, both seeds, package counters, replay and negative probes.")


if __name__ == "__main__":
    main()
