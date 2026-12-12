"""Untimed checks of the fixed rollout graph, policy and exact JSON response."""
import json
import random
from collections import Counter
from itertools import product

from app import case, direct


def require(ok, what):
    if not ok:
        raise AssertionError(what)


def scalar(value):
    return value is None or type(value) is str or (type(value) is int and abs(value) <= 10**18)


def scope(index):
    if index < 4:
        return ("fleet",)
    cell, offset = divmod(index - 4, 50)
    if offset < 2:
        return ("cell", cell)
    return ("workspace", cell, (offset - 2) // 4)


def validate(data):
    require(type(data) is tuple and len(data) == 5, "case tuple")
    initial, nodes, targets, names, frames = data
    require(all(type(x) is tuple for x in data[:4]), "graph containers")
    m, n = len(initial), len(nodes)
    require(30 <= m <= 1200 and all(map(scalar, initial)), "initial slots")
    require(150 <= n <= 2600 and 20000 <= n * len(frames) <= 160000, "graph size")
    require(32 <= len(targets) == len(names) <= 180, "target count")
    require(all(type(k) is str for k in names) and len(set(names)) == len(names), "names")
    require(all(type(i) is int and 0 <= i < m + n for i in targets), "targets")
    for i, item in enumerate(nodes, m):
        require(type(item) is tuple and len(item) == 2, "node")
        fn, parents = item
        require(callable(fn) and type(parents) is tuple, "callback")
        require(all(type(p) is int and 0 <= p < i for p in parents), "topological order")
    live = set(targets)
    for j in range(n - 1, -1, -1):
        if m + j in live:
            live.update(nodes[j][1])
    require(len(live) == m + n, "unused input or node")
    require(type(frames) is list and 70 <= len(frames) <= 160 and frames[0] == {}, "frames")
    scopes = Counter()
    for edits in frames:
        require(type(edits) is dict and all(type(k) is int and 0 <= k < m and scalar(v)
                                            for k, v in edits.items()), "edit")
        groups = {scope(k) for k in edits}
        require(len(groups) <= 1, "one event touched unrelated records")
        scopes[groups.pop()[0] if groups else "empty"] += 1
    require(scopes == {"fleet": 9, "cell": 3, "workspace": 95, "empty": 5}, "edit mix")


def traverse(state, nodes, targets):
    values = list(state)
    for fn, parents in nodes:
        value = fn(*(values[p] for p in parents))
        require(scalar(value), "callback returned an invalid scalar")
        values.append(value)
    return tuple(values[t] for t in targets)


def wire(names, outputs):
    rows = sorted(zip(names, outputs))
    text = json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return (text + "\n").encode("ascii")


def submit(service, edits, expected):
    sent = edits.copy()
    answer = service.apply(sent)
    require(sent == edits, "caller edits mutated")
    sent.clear()
    require(type(answer) is bytes and answer == expected, "direct response differs")
    return answer


def replay(data):
    initial, nodes, targets, names, frames = data
    service = direct(initial, names)
    state = list(initial)
    answers, observed = [], set()
    replacements = masked = 0
    for step, edits in enumerate(frames):
        changed = sum(state[k] != v for k, v in edits.items())
        replacements += changed
        for k, v in edits.items():
            state[k] = v
        outputs = traverse(state, nodes, targets)
        observed.update(outputs[:120])
        counts = tuple(outputs[i:i + 12].count("active") for i in range(0, 120, 12))
        require(outputs[120:] == counts + (sum(counts),), "incorrect active counts")
        if step == 31:
            require(outputs[36:48] == ("offline",) * 12, "cell outage")
        if step == 61:
            require(outputs[:120] == ("paused",) * 120, "fleet pause")
        answer = submit(service, edits, wire(names, outputs))
        if changed and answers and answer == answers[-1]:
            masked += 1
        answers.append(answer)
    require(observed == {"active", "waiting", "plan", "upgrade", "held", "offline", "paused"},
            "missing status")
    require(answers[30] == answers[32] and answers[60] == answers[62], "failed restoration")
    equal = sum(a == b for a, b in zip(answers, answers[1:]))
    return answers, (replacements, masked, equal, sum(map(len, answers)))


def boundaries(data):
    # Only the first cell is online. Seven varied workspaces and five manual holds.
    _, nodes, targets, names, _ = data
    names = ('Ω', 'a"b', 'z\n', '\\', '\ud800') + names[5:]
    record = (18, "starter", 99, "pilot",
              17, "starter", 24, "pilot",
              17, "starter", 24, "hold",
              18, "starter", 24, None,
              18, "team", 25, None,
              18, "team", 24, None,
              19, "team", 26, None) + (18, "team", 0, "hold") * 5
    initial = (1, 18, 25, 0, 1, 26) + record + ((0, 26) + record) * 9
    state = list(initial)
    service = direct(initial, names)

    def check(edits, first, count, others="offline"):
        for index, value in edits.items():
            state[index] = value
        out = first + (others,) * 108 + (count,) + (0,) * 9 + (count,)
        require(traverse(state, nodes, targets) == out, "policy precedence")
        return submit(service, edits, wire(names, out))

    holds = ("held",) * 5
    prefix = ("active", "upgrade", "held")
    start = prefix + ("plan", "waiting", "active", "waiting") + holds
    original = check({}, start, 2)
    check({2: 100}, prefix + ("plan", "active", "active", "waiting") + holds, 3)
    check({3: 1}, prefix + ("active", "active", "active", "waiting") + holds, 4)
    check({5: 27}, prefix + ("active",) * 4 + holds, 5)
    check({1: 19}, ("upgrade", "upgrade", "held") + ("upgrade",) * 3 + ("active",) + holds, 1)
    check({4: 0}, ("offline",) * 12, 0)
    check({0: 0}, ("paused",) * 12, 0, "paused")
    restored = check({0: 1, 4: 1, 1: 18, 3: 0, 2: 25, 5: 26}, start, 2)
    require(restored == original, "retained bytes changed")
    check({9: "hold"}, ("held",) + start[1:], 1)
    check({9: "hold"}, ("held",) + start[1:], 1)
    check({9: "pilot"}, start, 2)


def eligibility_grid(data):
    # Pack all 108 record variants into nine cells and repeat the first cell.
    _, nodes, targets, names, _ = data
    records = list(product((17, 18, 19), ("team", "starter"), (0, 1, 24, 25, 26, 99),
                           (None, "hold", "pilot")))
    flags, limits = (0, 1), (0, 25, 100)
    for enabled, online, starter, pct, cap in product(flags, flags, flags, limits, limits):
        state = [enabled, 18, pct, starter]
        eligible = []
        for i, (build, tier, bucket, pin) in enumerate(records + records[:12]):
            if i % 12 == 0:
                state.extend((online, cap))
            state.extend((build, tier, bucket, pin))
            standard = (tier == "team" or starter) and bucket < pct and bucket < cap
            eligible.append(bool(enabled and online and build >= 18 and pin != "hold"
                                 and (pin == "pilot" or standard)))
        outputs = traverse(state, nodes, targets)
        require([s == "active" for s in outputs[:120]] == eligible, "eligibility grid")
        counts = tuple(sum(eligible[i:i + 12]) for i in range(0, 120, 12))
        require(outputs[120:] == counts + (sum(eligible),), "grid counts")
        submit(direct(tuple(state), names), {}, wire(names, outputs))


def main():
    before = random.getstate()
    print("seed inputs nodes targets frames evaluations replacements masked equal bytes")
    for seed in (1, 2):
        data = case(seed)
        validate(data)
        initial, nodes, targets, names, frames = data
        answers, stats = replay(data)
        boundaries(data)
        eligibility_grid(data)
        repeat = case(seed)
        require(initial == repeat[0] and data[2:] == repeat[2:], "input generation changed")
        require([p for _, p in nodes] == [p for _, p in repeat[1]], "topology changed")
        require((answers, stats) == replay(repeat), "replay changed")
        print(seed, len(initial), len(nodes), len(targets), len(frames),
              len(nodes) * len(frames), *stats)
    require(before == random.getstate(), "global random state changed")


if __name__ == "__main__":
    main()
