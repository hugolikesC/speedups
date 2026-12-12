"""Validate graph structure and replay every callback against independent models."""
import random

from workload import cases


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def same(a, b):
    return type(a) is type(b) and a == b


def identical(xs, ys):
    return len(xs) == len(ys) and all(same(x, y) for x, y in zip(xs, ys))


def legal(value):
    if type(value) is int:
        return -(1 << 63) <= value < 1 << 63
    if type(value) is str:
        return len(value.encode("utf-8")) < 4096
    if type(value) is bytes:
        return len(value) < 4096
    return value is None


def profile_model(state):
    # Flat input layout: 6 defaults, 4 pool rows, 8 job rows, 32 local
    # rows, four pairs of limits, then job and pool labels.
    lines = []
    for j, job in enumerate(state[278:286]):
        for p, pool in enumerate(state[286:290]):
            sources = (78 + 6 * (4*j + p), 30 + 6*j, 6 + 6*p, 0)
            chosen = [next(state[s+i] for s in sources if state[s+i] is not None)
                      for i in range(6)]
            workers, prefetch, timeout, retries, pause, level = chosen
            cap, limit = state[270+2*p:272+2*p]
            if workers > cap:
                workers = cap
            if timeout > limit:
                timeout = limit
            budget = timeout + (timeout + pause) * retries
            lines.append((b"%s@%s workers=%d prefetch=%d timeout_ms=%d retries=%d "
                          b"delay_ms=%d level=%s slots=%d budget_ms=%d\n") %
                         (job.encode(), pool.encode(), workers, prefetch, timeout, retries,
                          pause, level.encode(), prefetch * workers, budget))
    return tuple(lines)


def multiply_model(state):
    require(all(type(bit) is int and bit in (0, 1) for bit in state), "non-bit input")
    left = int("".join(map(str, state[:16][::-1])), 2)
    right = int("".join(map(str, state[16:][::-1])), 2)
    return tuple(map(int, format(left * right, "032b")[::-1]))


def inspect(case):
    require(type(case) is tuple and len(case) == 4, "case type")
    initial, nodes, targets, frames = case
    require(all(type(x) is tuple for x in (initial, nodes, targets)), "tuple inputs")
    m, n = len(initial), len(nodes)
    require(10 <= m <= 600 and 200 <= n <= 3000 and 1 <= len(targets) <= 160, "graph size")
    require(type(frames) is list and 36 <= len(frames) <= 160 and frames[0] == {}, "frames")
    require(20000 <= n * len(frames) <= 120000, "replay budget")
    require(all(legal(x) for x in initial), "initial values")
    require(all(type(t) is int and 0 <= t < m+n for t in targets), "target")
    live = set(targets)
    for j in reversed(range(n)):
        row = nodes[j]
        require(type(row) is tuple and len(row) == 2, "node pair")
        fn, parents = row
        require(callable(fn) and type(parents) is tuple, "node fields")
        require(all(type(p) is int and 0 <= p < m+j for p in parents), "parent order")
        if m+j in live:
            live.update(parents)
    require(len(live) == m+n, "unreachable input or node")
    states = []
    current = list(initial)
    for edits in frames:
        require(type(edits) is dict, "edit type")
        for key, replacement in edits.items():
            require(type(key) is int and 0 <= key < m and legal(replacement), "edit")
            current[key] = replacement
        states.append(tuple(current))
    return states


def evaluate(nodes, state):
    values = list(state)
    for fn, parents in nodes:
        answer = fn(*(values[p] for p in parents))
        require(legal(answer), "callback value")
        values.append(answer)
    return values


def frozen(frames):
    return tuple(tuple((i, type(v), v) for i, v in row.items()) for row in frames)


def check(name, case, repeat, model):
    states = inspect(case)
    again = inspect(repeat)
    initial, nodes, targets, frames = case
    edits = frozen(frames)
    require(identical(initial, repeat[0]) and targets == repeat[2] and edits == frozen(repeat[3]),
            "seed replay")
    require(len({id(frame) for frame in frames + repeat[3]}) == 2 * len(frames), "shared edit")
    require([p for _, p in nodes] == [p for _, p in repeat[1]], "graph wiring")
    require(len(states) == len(again) and all(identical(x, y) for x, y in zip(states, again)),
            "edit replay")
    traces = []
    changes = same_output = 0
    for state in states:
        values = evaluate(nodes, state)
        if model is multiply_model:
            require(all(type(v) is int and v in (0, 1) for v in values), "non-bit gate")
        answer = tuple(values[t] for t in targets)
        require(identical(answer, model(state)), "independent model")
        if traces:
            changed = [not same(x, y) for x, y in zip(traces[-1], values)]
            changes += sum(changed[:len(initial)])
            same_output += not any(changed[t] for t in targets)
            for i, (_, parents) in enumerate(nodes, len(initial)):
                require(not changed[i] or any(changed[p] for p in parents), "unexplained change")
        traces.append(values)
    # A second build sees the same states in reverse order.
    for i in reversed(range(len(states))):
        require(identical(traces[i], evaluate(repeat[1], again[i])), "history dependence")
    require(frozen(frames) == edits == frozen(repeat[3]), "mutated frame")
    print(name, len(nodes)*len(frames), "full calls,", changes, "input changes,",
          same_output, "unchanged output transitions")


def profile_edges(case):
    initial, nodes, targets, _ = case
    state = list(initial)
    # Set all four levels of the first profile, then remove overrides in turn.
    state[3], state[9], state[33] = 3, 2, 1
    state[78:84] = [12, 2, 60000, 0, 100, "debug"]
    for retries, clear in enumerate((81, 33, 9, None)):
        values = evaluate(nodes, state)
        line = values[targets[0]]
        require(same(line, profile_model(state)[0]), "precedence")
        fields = dict(pair.split(b"=") for pair in line.split()[1:])
        require(int(fields[b"retries"]) == retries and int(fields[b"slots"]) == 6 and
                int(fields[b"budget_ms"]) == 8000 + 8100 * retries, "caps or zero override")
        if clear is not None:
            state[clear] = None


def bit_positions(case):
    # AND, OR and XOR act independently on bit positions. Check all 256
    # one-hot operand pairs in 16 groups, one right-hand bit per lane.
    _, nodes, targets, _ = case
    right = [1 << j for j in range(16)]
    for i in range(16):
        left = [0] * 16
        left[i] = 65535
        values = evaluate(nodes, left + right)
        require([values[t] for t in targets] == [0]*i + right + [0]*(16-i), "bit placement")


def main():
    models = {"r-worker-profiles": profile_model, "r-gate-multiplier": multiply_model}
    before = random.getstate()
    for seed in (1, 2):
        first, second = cases(seed), cases(seed)
        require(type(first) is type(second) is dict and list(first) == list(second) == list(models),
                "case names")
        print("Seed", seed)
        for name, model in models.items():
            check(name, first[name], second[name], model)
        profile_edges(first["r-worker-profiles"])
        bit_positions(first["r-gate-multiplier"])
    require(random.getstate() == before, "global random state")


if __name__ == "__main__":
    main()
