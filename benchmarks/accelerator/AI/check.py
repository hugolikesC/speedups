"""Direct WATCH replay, independent soccer arithmetic and contract checks."""

import re

from workload import cases, label, post, score, special


def integer(x):
    assert type(x) is int and -(2**63) < x < 2**63


def pairs(entries):
    assert type(entries) is tuple
    found = {}
    for entry in entries:
        assert type(entry) is tuple and len(entry) == 2
        name, value = entry
        assert type(name) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", name)
        assert name not in found
        integer(value)
        assert value >= 0 and (not name.endswith("_side") or value <= 2)
        found[name] = value
    return found


def records(state, team):
    prefix = chr(65 + team) + "_"
    home = [state[prefix + "h" + col] for col in "wdl"]
    away = [state[prefix + "a" + col] for col in "wdl"]
    side = state[prefix + "side"]
    if side:
        lead = state[prefix + "gf"] - state[prefix + "ga"]
        counts = (home, away)[side - 1]
        counts[0 if lead > 0 else 1 if lead == 0 else 2] += 1
    return tuple(map(sum, zip(home, away))), tuple(home), tuple(away)


def rates(record, col):
    w, d, loss = record
    game_count = w + d + loss
    if not game_count:
        return -1, 255
    numerator = (w, d, loss, w + d, 3 * w + d)[col]
    denominator = game_count * (3 if col == 4 else 1)
    whole, remainder = divmod(numerator * 100, denominator)
    basis = whole * 100 + remainder * 100 // denominator
    rounded = whole + int(2 * remainder >= denominator)
    return basis, rounded


def verify(payload, report=None):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert 1 <= len(initial) <= 128
    state = pairs(initial)
    teams = sorted({ord(name[0]) - 65 for name in state})
    assert all(0 <= t < 16 for t in teams)
    columns = ("hw", "hd", "hl", "aw", "ad", "al", "side", "gf", "ga")
    assert set(state) == {chr(65 + t) + "_" + key for t in teams for key in columns}
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    saved = repr(payload)
    assert saved.isascii() and len(saved) <= 1_048_576
    expected = []
    new_panels = set()
    requests = unique = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        writes = pairs(changes)
        assert writes.keys() <= state.keys()
        state.update(writes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        requests += len(items)
        unique += len(set(items))
        views = {team: records(state, team) for team in teams}
        for triple in views.values():
            new_panels.update(triple)
        if report:
            # Each home win must have an away loss, even during live play.
            home = tuple(map(sum, zip(*(v[1] for v in views.values()))))
            away = tuple(map(sum, zip(*(v[2] for v in views.values()))))
            assert home == away[::-1]
            if report[1] == "ordinary":
                assert items[:36] == items[46:82] == items[92:128]
                assert len(items) >= 138 and (len(items) - 138) % 10 == 0
            else:
                assert len(set(items)) == len(items) == 15 * len(teams)
                assert all(sum(v[0]) == 1 + len(expected) // 2 for v in views.values())
        answer = []
        for item in items:
            integer(item)
            team, col = divmod(item, 15)
            assert team in views
            split, metric = divmod(col, 5)
            raw = score(item, state.__getitem__)
            integer(raw)
            value = post(raw)
            integer(value)
            assert (raw, value) == rates(views[team][split], metric)
            answer.append(value)
        expected.append(tuple(answer))

    assert 1024 <= requests <= 24000
    if report:
        assert 3000 <= requests <= 8000
    expected = tuple(expected)
    result = special(payload)
    assert type(result) is tuple and len(result) == len(frames)
    for i, reply in enumerate(result):
        assert type(reply) is tuple and len(reply) == len(frames[i][1])
        for value in reply:
            integer(value)
        assert reply == expected[i], i
    text = repr(result)
    assert text.isascii() and len(text) <= 1_048_576
    assert repr(payload) == saved
    assert special((initial, frames[:8])) == expected[:8]
    reordered = tuple((writes[::-1], items[::-1]) for writes, items in frames)
    assert special((initial[::-1], reordered)) == tuple(reply[::-1] for reply in expected)
    assert special(payload) == expected and result == expected
    if report:
        print(report, "frames", len(frames), "requests", requests,
              "distinct per frame summed", unique, "distinct records", len(new_panels),
              "distinct replies", len(set(result)))
    return result, expected


def hand_case():
    # The only registered club is the last slot. Its old goals are idle.
    initial = (("P_ga", 2), ("P_side", 0), ("P_hd", 1), ("P_hw", 1),
               ("P_aw", 0), ("P_ad", 0), ("P_gf", 3), ("P_al", 0), ("P_hl", 0))
    queries = tuple(range(225, 240)) * 9
    changes = ((),
               (("P_ga", 1), ("P_gf", 0), ("P_side", 2)),
               (("P_gf", 1),), (("P_gf", 2),), (("P_gf", 3),),
               (("P_aw", 1), ("P_side", 0)),
               (("P_gf", 0), ("P_ga", 4)), (),
               (("P_side", 2), ("P_hw", 7), ("P_hd", 0), ("P_hl", 1)))
    result, _ = verify((initial, tuple((edit, queries) for edit in changes)))
    home = (50, 50, 0, 100, 67)
    idle = home + home + (255,) * 5
    behind = (33, 33, 33, 67, 44) + home + (0, 0, 100, 0, 0)
    tied = (33, 67, 0, 100, 56) + home + (0, 100, 0, 100, 33)
    ahead = (67, 33, 0, 100, 78) + home + (100, 0, 0, 100, 100)
    half = (80, 0, 20, 80, 80) + (88, 0, 13, 88, 88) + (50, 0, 50, 50, 50)
    panels = (idle, behind, tied) + (ahead,) * 5 + (half,)
    assert result == tuple(panel * 9 for panel in panels)

    # Exactly half a percent rounds up independently for each metric.
    state = dict(initial, P_hw=7, P_hd=0, P_hl=1, P_side=2)
    permitted = {key: state[key] for key in ("P_hw", "P_hd", "P_hl", "P_side")}
    assert tuple(post(score(i, permitted.__getitem__)) for i in range(230, 235)) == (
        88, 0, 13, 88, 88)


def main():
    title = label()
    assert type(title) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", title)
    previous = {}
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert cases(seed) == jobs
        for kind, payload in jobs.items():
            assert previous.get(kind) != payload
            previous[kind] = payload
            saved.append(verify(payload, (seed, kind)))
        assert cases(seed) == jobs
    hand_case()
    for actual, expected in saved:
        assert actual == expected
    print("passed")


if __name__ == "__main__":
    main()
