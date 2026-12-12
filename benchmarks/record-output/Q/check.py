"""Standalone contract checks for the two document snapshot streams."""
import json

from workload import cases


def _require(ok, message):
    if not ok:
        raise AssertionError(message)


def _dump(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"),
                      allow_nan=False).encode("ascii")


def _payload(value, mutable, label, depth=0):
    kind = type(value)
    if value is None or kind in (str, bool):
        return
    if kind is int:
        _require(abs(value) <= 10**18, f"{label} integer outside payload range")
        return
    _require(kind in (list, dict) and depth < 32, f"{label} invalid payload or nesting")
    mutable.add(id(value))
    if kind is dict:
        _require(all(type(k) is str for k in value), f"{label} non-string payload key")
        value = value.values()
    for item in value:
        _payload(item, mutable, label, depth + 1)


def _stream(name, frames, claimed):
    _require(type(frames) is list and 12 <= len(frames) <= 36, f"{name} snapshot count")
    versions, previous, ever = {}, set(), set()
    returned = False
    inputs, outputs = [], []
    for i, frame in enumerate(frames):
        label = f"{name} snapshot {i}"
        _require(type(frame) is tuple and len(frame) == 2, f"{label} invalid pair")
        table, values = frame
        _require(type(table) is dict and type(values) is dict, f"{label} expected dicts")
        _require(30 <= len(table) <= 300, f"{label} name count")
        _require(all(type(k) is str for k in table), f"{label} non-string name")
        _require(all(type(v) is int and v >= 0 for v in (*table.values(), *values)),
                 f"{label} invalid version ID")
        active = set(table.values())
        _require(active == values.keys(), f"{label} expected exactly the live versions")
        returned |= bool((active - previous) & ever)
        ever.update(active)
        previous = active

        mutable = {id(table), id(values)}
        for version, value in values.items():
            _payload(value, mutable, label)
            data = _dump(value)
            _require(versions.setdefault(version, data) == data,
                     f"{label} conflicting bytes for version {version}")
        _require(claimed.isdisjoint(mutable), f"{label} shared mutable snapshot data")
        claimed.update(mutable)
        inputs.append((tuple(table.items()), tuple((v, versions[v]) for v in values)))

        names = sorted(table)
        wire = _dump([[k, values[table[k]]] for k in names]) + b"\n"
        rows = [b"[" + _dump(k) + b"," + versions[table[k]] + b"]" for k in names]
        _require(all(64 <= len(row) <= 320 for row in rows), f"{label} row size")
        _require(wire == b"[" + b",".join(rows) + b"]\n", f"{label} output mismatch")
        outputs.append(wire)
    _require(returned, f"{name} never reintroduced a dropped ID")
    _require(60 * 1024 <= sum(map(len, outputs)) <= 7 * 1024**2 // 5,
             f"{name} total output outside 60 KiB to 1.4 MiB")
    return inputs, outputs


def _editor(frames):
    tables, values = zip(*frames)
    _require(len(frames) == 20 and sum(map(len, tables)) == 1326, "editor row counts")
    for a, b in ((4, 5), (5, 7), (6, 8), (15, 17), (16, 18), (18, 19)):
        _require(tables[a] == tables[b], f"editor restore or autosave {a}, {b}")

    def text(i):
        blocks = (values[i][tables[i][name]] for name in sorted(tables[i]))
        return " ".join("".join(s["text"] for s in b["content"]) for b in blocks)

    _require(text(5) == text(6) and text(9) == text(10), "split or join changed prose")

    def citation(start, end):
        before, after = tables[start], tables[end]
        changed = [k for k in before if before[k] != after[k]]
        _require(len(changed) == 1, "plate reference must change a single block")
        name = changed[0]
        old = values[start][before[name]]["content"][-1]["text"]
        new = values[end][after[name]]["content"][-1]["text"]
        _require(new.startswith(old + " See plate "), "missing plate reference")
        return name, new[len(old):]

    first, reference = citation(0, 4)
    second, replacement = citation(11, 15)
    original = tables[0][first]
    _require(first != second and reference == replacement and tables[11][first] == original
             and all(original not in v for v in values[1:11]), "plate correction")


def _publisher(frames):
    tables, values = zip(*frames)
    _require(len(frames) == 19 and sum(map(len, tables)) == 1824, "publisher row counts")
    for a, b in ((0, 1), (8, 12), (11, 13), (14, 17), (15, 16), (17, 18)):
        _require(tables[a] == tables[b], f"publisher restore or poll {a}, {b}")
    _require(list(tables[0]) == list(reversed(tables[1])), "directory ordering")
    for i in range(2, 9):
        old, new = tables[i - 1], tables[i]
        removed = old.keys() - new.keys()
        added = new.keys() - old.keys()
        count, depth = (96, 1) if i == 2 else (16, 2)
        before = {k.split("/", depth)[-1]: old[k] for k in removed}
        after = {k.split("/", depth)[-1]: new[k] for k in added}
        _require(len(removed) == len(added) == len(before) == count and before == after
                 and all(old[k] == new[k] for k in old.keys() & new.keys()),
                 f"move {i} changed content")
    for review, published in ((9, 8), (10, 11)):
        live = {k: v for k, v in tables[review].items() if k.startswith("handbook/")}
        draft = {k.replace("review/", "handbook/", 1): v
                 for k, v in tables[review].items() if k.startswith("review/")}
        _require(len(draft) == 16 and live == tables[8] and (live | draft) == tables[published],
                 "publishing the draft changed the wrong pages")
    _require(len(values[10].keys() - values[9].keys()) == 3
             and sum(v != tables[8][k] for k, v in tables[11].items()) == 3, "review revisions")
    updates = [v for k, v in tables[14].items() if tables[13][k] != v]
    _require(len(updates) == 6 and len(set(updates)) == 1, "shared page revision")
    _require(len(tables[15]) == 80 and len(values[14].keys() - values[15].keys()) == 12,
             "chapter withdrawal")


def main():
    # Keep all snapshots live. Object identity checks aliasing only, never value stability.
    batches = [cases(seed) for seed in (1, 2, 1, 2)]
    claimed, checked = set(), []
    for batch in batches:
        _require(type(batch) is dict and set(batch) == {"manuscript-edits", "handbook-moves"},
                 "expected the two document cases")
        _editor(batch["manuscript-edits"])
        _publisher(batch["handbook-moves"])
        checked.append([(name, *_stream(name, frames, claimed)) for name, frames in batch.items()])
    _require(checked[:2] == checked[2:], "regeneration changed data or dictionary order")
    first, second = ({name: wire for name, _, wire in run} for run in checked[:2])
    for name in first:
        _require(first[name] != second[name], f"{name} seed did not change serialized output")
        for seed, run in enumerate((first, second), 1):
            print(f"{name} seed {seed} passed with {sum(map(len, run[name]))} bytes")


if __name__ == "__main__":
    main()
