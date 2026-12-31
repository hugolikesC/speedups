"""Check the static file update against independently indexed boundaries."""

import ast
import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import NAMES, SOURCE, direct, generate


def check_syntax():
    assert type(NAMES) is tuple and len(set(NAMES)) == len(NAMES) == 8
    assert SOURCE.isascii() and len(SOURCE) <= 1024
    assert 1 <= len(SOURCE.splitlines()) <= 12
    unpack, loop, result = ast.parse(inspect.getsource(direct)).body[0].body
    assert tuple(v.id for v in unpack.targets[0].elts) == NAMES
    assert tuple(v.id for v in result.value.elts) == NAMES
    assert isinstance(loop, ast.For) and not loop.orelse
    assert ast.dump(loop.iter) == ast.dump(ast.parse("range(ticks)", mode="eval").body)
    assert ast.dump(ast.Module(body=loop.body, type_ignores=[])) == ast.dump(ast.parse(SOURCE))


def from_origin(state, ticks):
    period, drift, _, offset, _, _, _, completed = state
    first_offset = offset - completed * drift
    count = completed + ticks
    length = period - drift
    start = max(count - 1, 0) * length - first_offset
    end = count * length - first_offset
    # The first and last signed adjustments determine their arithmetic sum.
    first_shift = -first_offset - drift
    last_shift = -first_offset - count * drift
    shift_sum = count * (first_shift + last_shift) // 2
    return period, drift, count * period, -last_shift, start, end, shift_sum, count


def from_checkpoint(state, ticks):
    # Apply just the extra elapsed intervals, with no dependence on file count.
    if ticks == 0:
        return state
    period, drift, raw, offset, _, end, shifts, count = state
    advance = ticks * (period - drift)
    shift_delta = -ticks * offset - (ticks * (ticks + 1) // 2) * drift
    return (period, drift, raw + ticks * period, offset + ticks * drift,
            end + advance - (period - drift), end + advance,
            shifts + shift_delta, count + ticks)


def main():
    check_syntax()
    initial = (60000, 2, 0, 15, -15, -15, 0, 0)
    assert direct(initial, 2) == (60000, 2, 120000, 19, 59983, 119981, -36, 2)
    signs = set()
    starts = set()
    for seed in range(-128, 128):
        state = generate(seed)
        assert state == generate(seed)
        assert type(state) is tuple and len(state) == len(NAMES)
        assert all(type(v) is int and abs(v) <= 1_000_000 for v in state)
        signs.add((state[1] > 0) - (state[1] < 0))
        starts.add(state[-1] == 0)
        for ticks in (0, 1, 2, 3 + seed % 53):
            answer = direct(state, ticks)
            assert type(answer) is tuple and all(type(v) is int for v in answer)
            assert answer == from_origin(state, ticks), (seed, ticks)
        for ticks in (10**15 - 1, 10**15):
            assert from_origin(state, ticks) == from_checkpoint(state, ticks)
            assert (ticks * (ticks + 1) // 2).bit_length() <= 99
    assert starts == {True, False} and signs == {-1, 0, 1}
    print("Matched the block, hand example, 1024 short runs and 512 analytical checks.")


if __name__ == "__main__":
    main()
