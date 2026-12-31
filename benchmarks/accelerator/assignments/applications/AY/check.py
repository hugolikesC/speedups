"""Compare the literal loop with line boundaries in synthetic byte streams."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import NAMES, SOURCE, direct, generate


def check_body():
    tree = ast.parse((HERE / "workload.py").read_text(encoding="ascii"))
    function, = (node for node in tree.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    unpack, loop, result = function.body
    assert isinstance(loop, ast.For)
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)", mode="eval").body)
    assert not loop.orelse
    assert tuple(node.id for node in unpack.targets[0].elts) == NAMES
    assert tuple(node.id for node in result.value.elts) == NAMES
    assert ast.dump(ast.Module(body=loop.body, type_ignores=[])) == ast.dump(ast.parse(SOURCE))
    assert type(NAMES) is tuple and len(set(NAMES)) == len(NAMES) == 5
    assert type(SOURCE) is str and SOURCE.isascii() and len(SOURCE) <= 1024


def check_stream(state):
    assert type(state) is tuple and len(state) == len(NAMES)
    assert all(type(x) is int and 0 <= x <= 1_000_000 for x in state)
    head, _, *widths = state
    # Build the actual text once. Find boundaries by reading LF bytes.
    block = b"".join(b"x" * width + b"\r\n" for width in widths)
    stream = block * 22
    starts = [0] + [i + 1 for i, byte in enumerate(stream) if byte == 10]
    lines = stream.splitlines()
    for ticks in (0, 1, 2, 3, 4, 8, 15, 16, 17, 30, 31, 47):
        expected = (head + starts[ticks], head + starts[ticks + 16],
                    *map(len, lines[ticks:ticks + 3]))
        got = direct(state, ticks)
        assert type(got) is tuple and all(type(x) is int for x in got)
        assert got == expected, (state, ticks, got, expected)


def main():
    check_body()
    phases = set()
    for seed in (*range(-12, 12), 2**80 + 17, -2**93):
        state = generate(seed)
        assert state == generate(seed)
        head, _, *widths = state
        divider, heading, detail = sorted(widths)
        assert 12 <= divider <= 20 and 22 <= heading <= 38 and 46 <= detail <= 74
        record = (heading, detail, divider)
        phase = record.index(widths[0])
        assert tuple(widths) == (record * 2)[phase:phase + 3]
        prior, offset = divmod(head, sum(record) + 6)
        assert 0 <= prior < 4096
        assert offset == (0, heading + 2, heading + detail + 4)[phase]
        phases.add(phase)
        check_stream(state)
    assert phases == {0, 1, 2}
    # Extreme record layouts with the queue starting at the first byte.
    check_stream((0, 5 * 86 + 24, 22, 46, 12))
    check_stream((0, 5 * 138 + 76, 74, 20, 38))
    print("Literal body and 336 queue snapshots verified")


if __name__ == "__main__":
    main()
