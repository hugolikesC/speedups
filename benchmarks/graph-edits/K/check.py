"""Validate the DAGs and check every output against direct build recipes."""
from hashlib import sha256
from workload import cases


def _hash(first, *more):
    state = sha256(first)
    for part in more:
        state.update(part)
    return state.digest()


def _packages(rows):
    # Independent assembly, with the dependency list laid out by tier.
    deps = [()] * 8 + [(0, 1 + i % 7) for i in range(24)]
    deps += [(i, i + 1, i + 2) for i in range(8, 32, 3)]
    interfaces, links, tests = [], [], []
    for i, imports in enumerate(deps):
        schema, data, example = rows[3*i:3*i+3]
        declarations = dict(s.split("=") for s in schema.splitlines() if "=" in s)
        descriptor = "\n".join(f"{k}={declarations[k]}" for k in sorted(declarations))
        api = _hash(b"I", _hash(descriptor.encode()), *(interfaces[j] for j in imports))
        obj = _hash(b"O", api, _hash(data))
        link = _hash(b"L", obj, *(links[j] for j in imports))
        interfaces.append(api)
        links.append(link)
        tests.append(_hash(b"T", link, _hash(example)))
    return tuple(links[-8:] + tests)


def _reports(rows):
    records = [row.split("|") for row in rows]
    assert all(len(row) == 4 for row in records)
    packs, tests = [], []
    for start in range(0, len(rows), 4):
        files, screens = [], []
        for i in range(start, start + 4):
            title, button, help_text = [records[i][c] or records[i % 20][c] for c in range(3)]
            assert title and button and help_text
            files.append(_hash(f"{title}\0{button}\0{help_text}".encode()))
            screens.append(_hash(title.encode(), b"\n[", button.encode(), b"]"))
        packs.append(_hash(b"R", *files))
        tests.append(_hash(b"V", *screens))
    return (_hash(b"B", *packs), _hash(b"G", *tests), *packs, *tests)


def _value(x):
    if type(x) is str:
        assert len(x.encode()) < 4096
    elif type(x) is bytes:
        assert len(x) < 4096
    elif type(x) is int:
        assert -(2**63) <= x < 2**63
    else:
        assert x is None


def _equal(a, b):
    return type(a) is type(b) and a == b


def _fresh(x):
    if type(x) is bytes:
        return memoryview(x).tobytes()
    if type(x) is str:
        return x.encode().decode()
    return x


def _structure(case):
    assert type(case) is tuple and len(case) == 4
    initial, nodes, targets, frames = case
    m = len(initial)
    assert type(initial) is tuple and 10 <= m <= 600
    assert type(nodes) is tuple and 200 <= len(nodes) <= 3000
    assert type(targets) is tuple and 1 <= len(targets) <= 160
    assert type(frames) is list and 36 <= len(frames) <= 160 and frames[0] == {}
    assert 20000 <= len(frames) * len(nodes) <= 120000
    assert all(type(x) is int and 0 <= x < m + len(nodes) for x in targets)
    reachable = set(targets)
    for j in reversed(range(len(nodes))):
        node = nodes[j]
        assert type(node) is tuple and len(node) == 2
        fn, parents = node
        assert callable(fn) and type(parents) is tuple
        assert all(type(p) is int and 0 <= p < m + j for p in parents)
        assert m + j in reachable
        reachable.update(parents)
    assert len(reachable) == m + len(nodes)
    for x in initial:
        _value(x)
    for edit in frames:
        assert type(edit) is dict
        for i, x in edit.items():
            assert type(i) is int and 0 <= i < m
            _value(x)


def _edits(recipe, step, edit, inputs, changed, moved):
    if recipe is _packages:
        assert 1 <= len(edit) <= 2
        if step == 1:
            assert not moved  # Equivalent descriptors after reformatting.
        if step in (2, 3):
            assert changed == set(range(48)) - set(range(9, 16))
        if len(edit) == 1:
            i = next(iter(edit))
            if i % 3 == 2:
                assert changed == {8 + i // 3}
    else:
        phase = step % 6
        if phase == 1:
            assert len(edit) == 80 and not moved
        elif phase in (2, 3):
            # Only cards missing this translation inherit the new English field.
            col = 2 if phase == 2 else 0
            groups = {i // 4 for i, row in enumerate(inputs)
                      if i < 20 or not row.split("|")[col]}
            affected = {0} | {2 + g for g in groups}
            if col == 0:
                affected |= {1} | {22 + g for g in groups}
            assert changed == affected
        else:
            assert len(edit) == 20 and {0, 1} <= changed


def _replay(case, recipe):
    _structure(case)
    initial, nodes, targets, frames = case
    inputs = list(initial)
    stable = 0
    old = None
    for step, edit in enumerate(frames):
        for p, value in edit.items():
            inputs[p] = value
        values = inputs.copy()
        for fn, parents in nodes:
            value = fn(*(values[p] for p in parents))
            _value(value)
            values.append(value)
        out = tuple(values[t] for t in targets)
        assert all(type(x) is bytes and len(x) == 32 for x in out)
        assert out == recipe(inputs)
        if not step:
            first = values
        else:
            assert any(not _equal(old[p], inputs[p]) for p in edit)
            changed = {i for i, t in enumerate(targets) if not _equal(values[t], old[t])}
            moved = any(not _equal(values[p], old[p]) for p in range(len(inputs), len(values)))
            _edits(recipe, step, edit, inputs, changed, moved)
            stable += not changed
            if recipe is _packages and step == 3:
                assert all(_equal(first[t], values[t]) for t in targets)
        old = values
    assert 0 < stable < len(frames) - 1

    # Revisit the first and last calls out of order with equal, fresh arguments.
    for saved in (first, values, first):
        for j in reversed(range(len(nodes))):
            fn, parents = nodes[j]
            again = fn(*(_fresh(saved[p]) for p in parents))
            assert _equal(again, saved[len(inputs) + j])
    return stable


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions for these checks")
    for seed in (1, 2):
        graphs = cases(seed)
        assert type(graphs) is dict and list(graphs) == ["package-links", "report-resources"]
        for (name, graph), recipe in zip(graphs.items(), (_packages, _reports)):
            stable = _replay(graph, recipe)
            print(f"seed {seed}  {name}  {len(graph[1])} nodes  {len(graph[3])} frames"
                  f"  {stable} edits left all target signatures unchanged")


if __name__ == "__main__":
    main()
