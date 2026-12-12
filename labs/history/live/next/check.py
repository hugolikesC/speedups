"""Compare all four workers on small disposable fixtures, including non-linear order."""
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from inputs import CASES, answers, calculations, expected
import edge.generate as generator
from trials import PLANS, encoded, execute, require, schedule


def check():
    stream = run_path(str(Path(__file__).with_name("worker.py")))["stream"]
    for name in CASES:
        for job in ("lines", "structure"):
            schedule(name, job)
    with TemporaryDirectory() as temp:
        for name in CASES:
            root = Path(temp) / name
            with patch.multiple(generator, _NAMES=20, _NODES=9, _FILES=6, _FILE_BYTES=66000):
                ids = generator.create(root, name)
            ids = [ids[j] for j in (3, 6, 6, 2, 4, 0, 1, 7)]
            truth = calculations(expected(root, ids))
            for job in ("lines", "structure"):
                want = answers(root, ids, job)
                for plan in PLANS:
                    replies, stats, ticks = execute(root, ids, job, plan)
                    require(want == replies, (name, job, plan, "outputs"))
                    require(encoded(stats) == encoded(truth["memory" if plan == "memory" else "tree"]),
                            (name, job, plan, "stats"))
                    require(len(ticks) == 9 and min(ticks) > 0, "pending clocks")
            for plan in ("stream", "fused"):
                require(not list(stream(root, "lines", plan, [])), "empty input")
                try:
                    list(stream(root, "lines", plan, [b"HEAD"]))
                except ValueError:
                    pass
                else:
                    raise ValueError("abbreviated input")
    print("Full replies, work and one-at-a-time framing match on 24 non-linear sessions.")


if __name__ == "__main__":
    check()
