"""Validate the schema and bound complete calibration paths by wiring group."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def choices(units, profiles, wiring, model, width):
    presets = Counter(row[2] for row in profiles)
    assert all(1 <= count <= 3 for count in presets.values())
    devices = Counter(row[wiring] for row in units)
    assert all(1 <= count <= width for count in devices.values())
    options = Counter()
    for unit in units:
        assert unit[model] in presets
        options[unit[wiring]] += presets[unit[model]]
    return devices, options


def validate(seed, n):
    case = generate(seed, n)
    assert case == generate(seed, n)
    assert type(case) is tuple and len(case) == 3
    tables, edges, group = case
    assert type(tables) is tuple and 3 <= len(tables) <= 7
    assert type(group) is int and 1 <= group <= 3
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(v) is int for v in edge)
        p, a, b = edge
        assert 0 <= p < child and 1 <= a <= 3 and 1 <= b <= 3
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in row)
            assert -2 <= row[0] <= 2

    assert group == 2 and edges == ((0, 1, 3), (1, 1, 2), (0, 3, 1), (3, 2, 2))
    blocks, mics, mic_modes, speakers, speaker_modes = tables
    assert len(blocks) == len(mics) == len(speakers) == n
    assert len({row[2] for row in mics}) == len({row[3] for row in speakers}) == n
    banks, inputs = choices(mics, mic_modes, 3, 1, 5)
    buses, outputs = choices(speakers, speaker_modes, 1, 2, 6)
    assert banks == Counter(block[1] for block in blocks)
    assert buses == Counter(block[3] for block in blocks)
    # Neither type of circuit can join blocks across different halls.
    assert len({(r[1], r[2]) for r in blocks}) == len(banks)
    assert len({(r[3], r[2]) for r in blocks}) == len(buses)

    # Each block can use every input setting with every output setting.
    paths = sum(inputs[bank] * outputs[bus] for _, bank, _, bus in blocks)
    assert n <= paths <= 270 * n < 4_000_000
    if n == 1:
        assert paths == 1
    if n == 1024:
        assert 1_000 <= paths <= 500_000
    return paths


def check():
    for n in (1, 2, 12, 25, 1024, 8192):
        counts = tuple(validate(seed, n) for seed in (0, 19, 781))
        if n >= 25:
            assert len(set(counts)) > 1
    for invalid in (0, 8193):
        try:
            generate(0, invalid)
        except ValueError:
            continue
        raise AssertionError("Invalid block count accepted")
    print("Schema, determinism and grouped counts passed for all sizes and seeds.")


if __name__ == "__main__":
    check()
