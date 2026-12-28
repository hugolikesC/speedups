"""Boundary tests for the follow-up, with dummy data and no clocks."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reference_transfer as study


def fixtures():
    both = {}
    for v in ("3.13", "3.15"):
        jobs = {}
        both[v] = {"programs": {"BZ": {"jobs": jobs}}}
        for k in ("ordinary", "adverse"):
            for seed in (1, 2):
                values = dict(direct=70000, strong=60000, optimized=65000,
                              competitor=25000 if k == "ordinary" else 100000, special=50000)
                jobs[f"BZ/{k}/{seed}"] = {
                    "input": f"{k}{seed}", "output": "reply",
                    "status": {m: "ok" for m in values},
                    "ns": {m: [0] + [n]*10 for m, n in values.items()}}
    return both


def test():
    assert len(set(study.PICKS)) == 6
    runs = fixtures()
    def check():
        return study.result("BZ", runs, (1, 2))
    assert check() == (True, ["2.0000", "2.0000", "2.4000", "0.5000", "50.00", "—", "—"])
    job = runs["3.13"]["programs"]["BZ"]["jobs"]
    job["BZ/ordinary/2"]["ns"]["special"] = [49999]*11
    assert check()[1][-1] == "2×, duration"
    runs = fixtures()
    job = runs["3.15"]["programs"]["BZ"]["jobs"]
    job["BZ/adverse/1"]["ns"]["competitor"] = [100001]*11
    assert check()[1][-1] == "adverse"
    job["BZ/ordinary/2"]["output"] = "other"
    assert not check()[0] and "mismatch" in check()[1][-1]
    runs = fixtures()
    for version in runs.values():
        version["programs"]["BZ"]["jobs"]["BZ/ordinary/1"]["input"] = "ordinary2"
    assert check()[0] and check()[1][-2] == "ordinary"
    runs["3.13"]["programs"]["BZ"]["jobs"]["BZ/ordinary/2"]["status"]["special"] = "error"
    assert not check()[0] and "Incomplete" in check()[1][-1]
    print("Exact thresholds, repeated inputs, changed output and failed control checked")


if __name__ == "__main__":
    test()
