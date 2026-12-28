"""Exercise the development protocol, editable controls and cross-block boundaries."""
from pathlib import Path
from random import Random
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "F")]
import controls as c
import development as d
from validate import validate, summary_bytes


def references():
    for seed in (526391, 917831):
        for name, sample in d.cases(seed).items():
            expected = list(map(summary_bytes, validate(sample)))
            doc, scan, merge, edits = sample
            for factory in (c.Whole, c.Mutable, c.Blocks):
                engine = factory(doc, scan, merge)
                replies = [engine.value()]
                for edit in edits:
                    reply = engine.replace(*edit)
                    if summary_bytes(engine.value()) != summary_bytes(reply):
                        raise AssertionError((name, "value changed"))
                    replies.append(reply)
                if list(map(summary_bytes, replies)) != expected:
                    raise AssertionError((name, seed, factory))


def stress():
    rng = Random(224489)
    count = 0
    for n in (0, 1, 4095, 4096, 4097, 8192, 12289):
        doc = rng.randbytes(n)
        engine = c.Blocks(doc, bytes, bytes.__add__)
        if engine.value() != doc:
            raise AssertionError("initial")
        for i in range(800):
            pos = rng.choice([0, len(doc), rng.randrange(len(doc)+1),
                              min(4096, len(doc)), min(8192, len(doc))])
            stop = rng.choice([pos, len(doc), rng.randrange(pos, len(doc)+1)])
            data = rng.randbytes(rng.choice((0, 1, 13, 4095, 4096, 4097, 8193)))
            doc = doc[:pos] + data + doc[stop:]
            if engine.replace(pos, stop, data) != doc or engine.value() != doc:
                raise AssertionError((n, i, "order"))
            if not all(0 < len(b) <= c.SIZE for b in engine.blocks):
                raise AssertionError("block length")
            count += 1
    return count


if __name__ == "__main__":
    references()
    print("Twelve development streams, three controls and", stress(), "exact splices verified.")
