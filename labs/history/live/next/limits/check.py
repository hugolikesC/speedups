"""Compare every plan with full recomputation over out-of-order commits."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from experiment import METHODS, answers, counters, encoded, execute, observe, require
from inputs import calculations, expected
import edge.generate as generate
from study import fingerprints


def verify():
    with TemporaryDirectory() as temp:
        for name in generate.CASES:
            repo = Path(temp) / name
            with patch.multiple(generate, _NAMES=17, _NODES=4, _FILES=6, _FILE_BYTES=74753):
                ids = generate.create(repo, name)
            ids = [ids[j] for j in (7, 7, 1, 3, 0, 5, 5, 6)]
            work = calculations(expected(repo, ids))
            for job, methods in METHODS.items():
                oracle = answers(repo, ids, job)
                for plan in methods:
                    replies, stats, ticks = execute(repo, ids, job, plan)
                    require(replies == oracle and len(ticks) == 9, "responses")
                    require(encoded(stats) == encoded(counters(work, plan)), "counts")
                    if name == "transfer" and job == "lines":
                        report = observe(repo, ids, plan)
                        require(report["snapshots"] == fingerprints(oracle)
                                and encoded(report["work"]) == encoded(stats), "traced run")
    print("24 mixed-order sessions and four traces agree.")


if __name__ == "__main__":
    verify()
