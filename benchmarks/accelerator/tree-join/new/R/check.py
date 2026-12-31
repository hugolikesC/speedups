"""Check generated records and bound the number of joined rows by grouping."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def validate(data, n):
    assert type(data) is tuple and len(data) == 3
    tables, edges, group = data
    assert type(tables) is tuple and len(tables) == 5
    assert type(edges) is tuple and edges == ((0, 2, 1), (1, 2, 1), (2, 3, 2), (3, 3, 2))
    for edge in edges:
        assert type(edge) is tuple and all(type(x) is int for x in edge)
    assert type(group) is int and group == 3
    assert len(tables[0]) == n
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
            assert -2 <= row[0] <= 2
    return tables


def register(stage_by_id, key, stage):
    previous = stage_by_id.setdefault(key, stage)
    assert previous == stage


def grouped_count(tables):
    scenes, pages, cues, patch, lamps = tables

    # Check local multiplicities even for options that no scene selected.
    for rows, key, limit in ((pages, 1, 3), (cues, 1, 10), (patch, 2, 4), (lamps, 2, 3)):
        assert max(Counter(row[key] for row in rows).values()) <= limit

    lamps_by_fixture = Counter(fixture for _, _, fixture, _ in lamps)
    assert len(lamps_by_fixture) == len(patch)
    assert set(lamps_by_fixture) == {row[3] for row in patch}
    lamps_by_channel = Counter()
    channel_stage = {}
    for _, stage, channel, fixture in patch:
        register(channel_stage, channel, stage)
        assert lamps_by_fixture[fixture] > 0
        lamps_by_channel[channel] += lamps_by_fixture[fixture]

    per_sheet = Counter()
    sheet_stage = {}
    for _, sheet, _, channel in cues:
        stage = channel_stage[channel]
        register(sheet_stage, sheet, stage)
        per_sheet[sheet] += lamps_by_channel[channel]

    per_plan = Counter()
    plan_stage = {}
    for _, plan, sheet, _ in pages:
        stage = sheet_stage[sheet]
        register(plan_stage, plan, stage)
        per_plan[plan] += per_sheet[sheet]

    per_day = Counter()
    day_stage = {}
    for _, _, plan, day in scenes:
        stage = plan_stage[plan]
        register(day_stage, day, stage)
        assert 1 <= per_plan[plan] <= 360
        per_day[day] += per_plan[plan]
    return sum(per_day.values())


def main():
    for invalid in (0, 8193):
        try:
            generate(1, invalid)
        except ValueError:
            continue
        raise AssertionError("Expected a size error")

    for n in (*range(1, 26), 29, 30, 31, 119, 120, 121, 1024, 8192):
        for seed in (0, 5, 19, 127):
            data = generate(seed, n)
            assert data == generate(seed, n)
            count = grouped_count(validate(data, n))
            assert n <= count <= 360 * n < 4_000_000
            if n == 1:
                assert count == 1
            if n == 1024:
                assert 1_000 <= count <= 500_000


if __name__ == "__main__":
    main()
