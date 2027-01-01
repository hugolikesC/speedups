"""Benchmark control for trusted packets using the installed public methods."""
import json
import sys

from speedups.accelerator import Accelerator


def tree(value):
    return tuple(map(tree, value)) if type(value) is list else value


def result(engine, name, expr, raw):
    if name == "sum":
        data = {key: tuple(map(tuple, value)) for key, value in raw.items()}
        return engine.sum_query(expr, data)
    if name == "ranges":
        return engine.range_sum(expr, raw)
    if name == "walk":
        a, b, c = raw
        return engine.walk(tuple(a), tuple(b), tuple(map(tuple, c)))
    if name == "step":
        a, b, c = raw
        return engine.advance(tuple(a), tuple(tuple(map(tuple, m)) for m in b), c)
    if name == "curve":
        return engine.piecewise_sum(raw[0], tree(raw[1]))
    if name == "rounded":
        n, a, b, d, c = raw
        return engine.rounded_sum(n, a, b, d, tuple(c))
    raise ValueError(name)


if __name__ == "__main__":
    engine = Accelerator()
    with open(sys.argv[1], "rb") as f:
        values = [result(engine, *json.loads(line)) for line in f]
    sys.stdout.write("".join(json.dumps(v, separators=(",", ":"))+"\n" for v in values))
