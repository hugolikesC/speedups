"""Check input bounds, archive consistency and the number of reduction choices."""

from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def multiplicities(table, column, required, maximum):
    counts = Counter(row[column] for row in table)
    assert set(counts) == set(required)
    assert all(1 <= count <= maximum for count in counts.values())
    assert all(row[0] in (0, 1) for row in table)
    assert {row[column] for row in table if row[0]} == set(required)
    return counts


def check(seed, n):
    output = generate(seed, n)
    assert type(output) is tuple and len(output) == 3
    assert output == generate(seed, n)
    tables, edges, group = output
    assert type(tables) is tuple and len(tables) == 6
    assert type(group) is int and group == 3
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert edges == ((0, 2, 1), (1, 2, 3), (0, 1, 3), (2, 3, 2), (2, 1, 1))
    for edge in edges:
        assert type(edge) is tuple and all(type(x) is int for x in edge)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
            assert -2 <= row[0] <= 2

    targets, visits, setups, stars, flats, biases = tables
    field_of = {target: field for _, field, target, _ in targets}
    program_of = {target: program for _, _, target, program in targets}
    camera_of = {setup: camera for _, camera, _, setup in setups}
    band_of = {setup: band for _, _, band, setup in setups}
    assert len(field_of) == len(targets) and len(camera_of) == len(setups)
    assert len(set((camera, band) for _, camera, band, _ in setups)) == len(setups)
    assert all(camera_of[setup] == camera for _, _, setup, camera in flats)
    assert len(visits) == n
    reference = Counter()
    night_camera = {}
    target_band = {}
    for sign, target, setup, night in visits:
        assert target in field_of and setup in camera_of
        assert night_camera.setdefault(night, camera_of[setup]) == camera_of[setup]
        assert target_band.setdefault(target, band_of[setup]) == band_of[setup]
        assert sign in (-1, 0, 1)
        if sign == -1:
            reference[target] += 1
    assert reference == Counter(field_of.keys())

    star_count = multiplicities(stars, 3, field_of.values(), 4)
    flat_count = multiplicities(flats, 2, camera_of.keys(), 3)
    bias_count = multiplicities(biases, 1, camera_of.values(), 3)
    # Multiply small class counts once for each observed target and setup pair.
    pairs = Counter((target, setup) for _, target, setup, _ in visits)
    totals = Counter()
    for (target, setup), frequency in pairs.items():
        totals[program_of[target]] += (
            frequency * star_count[field_of[target]] * flat_count[setup]
            * bias_count[camera_of[setup]]
        )
    assert set(totals) == set(program_of.values())
    count = sum(totals.values())
    assert n <= count <= 36 * n < 4_000_000
    if n == 1024:
        assert 1000 <= count <= 500_000


def main():
    for n in (1, 2, 3, 4, 5, 25, 1024, 8192):
        for seed in (0, 1, 8, 57):
            check(seed, n)
    for bad in (0, 8193, True):
        try:
            generate(1, bad)
        except ValueError:
            continue
        raise AssertionError("Invalid size accepted")


if __name__ == "__main__":
    main()
