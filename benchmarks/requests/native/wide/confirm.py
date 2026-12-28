"""Use the unchanged wide query protocol with three additional generators."""
from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wide
from wide import t, study

FILES = ("sealed/one.py", "sealed/two.py", "sealed/three.py")
SEEDS = (137359, 752993)
original_inputs, original_evidence = wide.inputs, wide.evidence


def inputs(stage):
    if stage != "sealed":
        yield from original_inputs(stage)
        return
    wide.decision("sealed")
    validator = t.module(HERE, "F/validate.py")
    names = set()
    for file in FILES:
        source = t.module(HERE, file)
        for seed in SEEDS:
            cases = source.cases(seed)
            t.need(type(cases) is dict and len(cases) == 1, file)
            name, = cases
            t.need(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name), name)
            key = f"{Path(file).stem}/{name}/{seed}"
            names.add(name)
            sample = cases[name]
            before = study.signature(sample)
            expected = validator.validate(sample)
            initial, count, _, frames = sample
            info = dict(inputs=len(initial), questions=count, frames=len(frames),
                        requests=sum(len(r) for edits, r in frames),
                        writes=sum(len(edits) for edits, r in frames),
                        input_sha256=before, output_sha256=t.digest(ascii(expected).encode("ascii")))
            yield key, sample, source.special, expected, info
    t.need(len(names) == len(FILES), "distinct applications")


def evidence(stage):
    src = original_evidence(stage)
    if stage == "sealed":
        src["additional"] = {p: t.digest((HERE / p).read_bytes())
                             for p in ("confirm.py", "RESUMPTION.md", *FILES)}
        src["seeds"] = list(SEEDS)
    return src


@contextmanager
def extend():
    """Change only the sources and stage inventory, then restore the original driver."""
    t.need("sealed" not in wide.STAGES, "already active")
    wide.STAGES["sealed"] = len(FILES) * len(SEEDS)
    wide.inputs, wide.evidence = inputs, evidence
    try:
        yield
    finally:
        wide.inputs, wide.evidence = original_inputs, original_evidence
        del wide.STAGES["sealed"]


if __name__ == "__main__":
    with extend():
        wide.main()
