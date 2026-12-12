"""Independent contract, graph and job-history checks for the two public seeds."""
import json
from graphlib import TopologicalSorter

if __package__:
    from .workload import cases
else:
    from workload import cases


def _wire(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def _claim(obj, live):
    # All frames are retained. Identity only detects mutable aliases, never equality.
    assert id(obj) not in live
    live.add(id(obj))


def _payload(value, live, depth=0):
    assert depth <= 32
    if value is None or type(value) in (str, bool):
        return
    if type(value) is int:
        assert abs(value) <= 10**18
        return
    assert type(value) in (list, dict)
    _claim(value, live)
    if type(value) is dict:
        assert all(type(key) is str for key in value)
        value = value.values()
    for item in value:
        _payload(item, live, depth + 1)


def _stream(frames, live):
    assert type(frames) is list and 12 <= len(frames) <= 36
    known, versions = {}, {}
    previous, revived = {}, set()
    changed = compared = shuffled = 0
    outputs = []
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        table, values = frame
        assert type(table) is type(values) is dict and 30 <= len(table) <= 300
        _claim(table, live)
        _claim(values, live)
        assert all(type(k) is str and type(v) is int and v >= 0 for k, v in table.items())
        assert set(table.values()) == values.keys()
        revived.update(values.keys() & (known.keys() - set(previous.values())))
        for version, value in values.items():
            assert type(version) is int
            _payload(value, live)
            text = _wire(value)
            assert known.setdefault(version, text) == text
            assert versions.setdefault(text, version) == version

        output = _wire([[k, values[table[k]]] for k in sorted(table)]) + b"\n"
        if previous:
            keys = previous.keys() | table.keys()
            changed += sum(previous.get(k) != table.get(k) for k in keys)
            compared += len(keys)
            if table == previous:
                assert output == outputs[-1]
                shuffled += list(table) != list(previous)
        previous = table
        outputs.append(output)
    total = sum(map(len, outputs))
    assert 60 * 1024 <= total <= 14 * 1024**2 // 10
    assert shuffled and revived
    return outputs, (total, changed, compared, len(revived))


def _graph(frames):
    tables = [table for table, _ in frames]
    assert len(tables) == 18
    rollout = list(range(13)) + [12, 10, 11, 12, 12]
    for i, (table, values) in enumerate(frames):
        rows = {key: values[version] for key, version in table.items()}
        graph = {key: row["deps"] for key, row in rows.items()}
        # The sorter includes any undeclared dependency in the order it returns.
        assert set(TopologicalSorter(graph).static_order()) == table.keys()
        assert table["//:default"] == table["//bin:editor"]
        assert ('//test/format:roundtrip["fr-CA"]' in table) == (4 <= i < 16)
        assert ("//test/unicode:smoke" in table) == (i < 7)
        assert ("//test/unicode:exemples-é" in table) == (i >= 7)
        libs = [r for r in rows.values() if r["rule"] == "library"]
        assert len(libs) == 12
        assert sum(r["compile"]["warnings_as_errors"] for r in libs) == rollout[i]
    assert tables[6]["//test/unicode:smoke"] == tables[7]["//test/unicode:exemples-é"]
    assert tables[10:12] == tables[14:16]
    assert tables[12] == tables[13] and tables[16] == tables[17]


def _job(label, reports):
    # Infer queue delay from the first active poll and durations from the last.
    # Each poll is then checked independently against that completed history.
    start = 30 - reports[1]["steps"][0]["seconds"]
    assert 1 <= start <= 20
    final = reports[-1]
    stages = final["steps"]
    assert [s["step"] for s in stages] == ["compile", "test", "package"]
    states = tuple(s["state"] for s in stages)
    success = ("passed", "passed", "passed")
    assert states in (success, ("failed", "skipped", "skipped"), ("passed", "failed", "skipped"))
    for stage, (low, high) in zip(stages, ((38, 71), (24, 58), (7, 21))):
        if stage["state"] == "skipped":
            assert stage["seconds"] is None
        else:
            assert low <= stage["seconds"] <= high
    artifact = final["artifact"]
    if states == success:
        assert artifact["path"] == f"dist/{label}.zip"
        assert 80_000 <= artifact["bytes"] <= 4_000_000
    else:
        assert artifact is None and not label.endswith("/cli")
    for poll, report in enumerate(reports):
        remaining = poll * 30 - start
        expected = []
        for stage in stages:
            state, seconds = stage["state"], stage["seconds"]
            if remaining < 0:
                state, seconds = ("blocked" if expected else "queued"), None
            elif seconds is not None and remaining < seconds:
                state, seconds = "running", remaining
            expected.append({"step": stage["step"], "state": state, "seconds": seconds})
            remaining -= stage["seconds"] or 0
        assert report["steps"] == expected
        assert report["artifact"] == (artifact if remaining >= 0 else None)
    return states.index("failed") if states != success else -1


def _matrix(frames):
    assert len(frames) == 24
    lanes = set(frames[0][0])
    assert len(lanes) == 36
    # First promotion, second promotion, rollback, then a new promotion.
    sources = [None] * 6 + [6] * 8 + [14] * 2 + [6] * 6 + [22] * 2
    for (table, _), source in zip(frames, sources):
        expected = {} if source is None else {
            f"release/{p}": frames[source][0][f"{p}/cli"]
            for p in ("linux-x64", "mac-arm64", "windows-x64")
        }
        assert lanes <= table.keys()
        assert {k: table[k] for k in table.keys() - lanes} == expected
    for cycle in range(3):
        run = frames[cycle * 8:cycle * 8 + 8]
        assert run[6][0] == run[7][0]
        assert len({run[0][0][k] for k in lanes}) == 1
        revisions, outcomes = set(), []
        for label in lanes:
            reports = [values[table[label]] for table, values in run]
            revisions.update(r["revision"] for r in reports)
            outcomes.append(_job(label, reports))
        assert len(revisions) == 1 and revisions.pop().startswith(f"r{cycle + 1}-")
        assert outcomes.count(0) == 1 and outcomes.count(1) == 2


def check():
    if not __debug__:
        raise RuntimeError("Run without -O so the assertions are active")
    checks = {"build-graph-edits": (_graph, 4), "build-matrix-results": (_matrix, 3)}
    previous_outputs = {}
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and data.keys() == checks.keys()
        before = _wire(data)
        replay = cases(seed)
        assert before == _wire(data) == _wire(replay)
        live = set()
        for name, (validate, revivals) in checks.items():
            outputs, stats = _stream(data[name], live)
            assert _stream(replay[name], live) == (outputs, stats)
            validate(data[name])
            assert previous_outputs.get(name) != outputs
            previous_outputs[name] = outputs
            size, changed, compared, restored = stats
            assert restored == revivals
            print(f"seed {seed}  {name}  {size} bytes  {changed}/{compared} changed  {restored} restored IDs")
        assert before == _wire(data)


if __name__ == "__main__":
    check()
