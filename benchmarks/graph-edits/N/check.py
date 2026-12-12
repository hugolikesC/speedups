"""Validate the graphs and compare every target to direct document renderers."""

import csv
from io import StringIO

import workload


def require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def reference_help(data):
    escapes = {38: "&amp;", 60: "&lt;", 62: "&gt;", 34: "&quot;", 39: "&#x27;"}

    def safe(text):
        return " ".join((text or "").split()).translate(escapes)

    articles = [data[i:i + 5] for i in range(12, 252, 5)]
    links = [f'<a href="/help/{i}">{safe(row[0])}</a>' for i, row in enumerate(articles, 1)]
    pages, totals = [], [0] * 12
    for i, (title, *body) in enumerate(articles):
        group, position = divmod(i, 4)
        head = f"<article><header>{safe(data[group])}</header><h1>{safe(title)}</h1>"
        parts = []
        for field, value in enumerate(body):
            if value and value.strip():
                tag = "aside" if field == 3 else "p"
                parts.append(f"<{tag}>{safe(value)}</{tag}>")
                totals[group] += len(value.split())
        sibling = links[4 * group + (position + 1) % 4]
        neighbour = links[4 * ((group + 1) % 12) + position]
        tail = f"<nav>{sibling} · {neighbour}</nav></article>"
        pages.append((head + "".join(parts) + tail).encode())
    for group, count in enumerate(totals):
        menu = " · ".join(links[4 * group:4 * group + 4])
        pages.extend((f"<h2>{safe(data[group])}</h2><nav>{menu}</nav>".encode(), count))
    return tuple(pages)


def reference_departures(data):
    def stamp(n):
        hour, minute = divmod(n, 60)
        return "%02d:%02d" % (hour, minute)

    now, fields = data[0], iter(data[1:])
    targets, all_waits = [], []
    for _ in range(10):
        code, destination = next(fields), next(fields)
        buffer = StringIO(newline="")
        writer = csv.writer(buffer)
        writer.writerow(["line", "destination", "platform", "scheduled", "expected", "status"])
        waits = []
        for _ in range(8):
            scheduled, delay, platform = next(fields), next(fields), next(fields)
            expected, status = "", "cancelled"
            if delay is not None:
                expected = stamp(scheduled + delay)
                minutes = scheduled + delay - now
                status = "departed"
                if minutes >= 0:
                    waits.append(minutes)
                    status = f"{minutes} min" if minutes else "due"
            text = [" ".join(cell.split()) for cell in (code, destination, platform)]
            writer.writerow(text + [stamp(scheduled), expected, status])
        all_waits.extend(waits)
        targets.extend((buffer.getvalue().encode(), len(waits), min(waits, default=None)))
    return tuple(targets + [now, len(all_waits), min(all_waits, default=None)])


def valid(value):
    if type(value) is int:
        return -(1 << 63) <= value < (1 << 63)
    if type(value) is str:
        return len(value.encode("utf-8")) < 4096
    if type(value) is bytes:
        return len(value) < 4096
    return value is None


def copy_value(value):
    if type(value) is str:
        return (" " + value)[1:]
    if type(value) is bytes:
        return memoryview(value).tobytes()
    return int(str(value)) if type(value) is int else None


def equal(a, b):
    return type(a) is type(b) and a == b


def validate(case):
    require(type(case) is tuple and len(case) == 4, "case structure")
    initial, nodes, targets, frames = case
    require(all(type(v) is tuple for v in case[:3]), "immutable graph layout")
    m, n = len(initial), len(nodes)
    require(10 <= m <= 600 and all(map(valid, initial)), "inputs")
    require(200 <= n <= 3000 and 1 <= len(targets) <= 160, "node or target count")
    require(type(frames) is list and 36 <= len(frames) <= 160 and frames[0] == {}, "frames")
    require(20000 <= n * len(frames) <= 120000, "graph size")
    for frame in frames:
        require(type(frame) is dict, "edit type")
        for i, value in frame.items():
            require(type(i) is int and 0 <= i < m and valid(value), "input edit")
    for index, node in enumerate(nodes, m):
        require(type(node) is tuple and len(node) == 2, "node layout")
        fn, parents = node
        require(callable(fn) and type(parents) is tuple, "callback or parents")
        require(all(type(i) is int and 0 <= i < index for i in parents), "parent order")
    require(all(type(i) is int and 0 <= i < m + n for i in targets), "target order")
    seen = set(targets)
    for i in range(n - 1, -1, -1):
        if m + i in seen:
            seen.update(nodes[i][1])
    require(len(seen) == m + n, "unreachable input or computation")


def replay(case, oracle):
    validate(case)
    initial, nodes, targets, frames = case
    state = list(initial)
    old = None
    for tick, frame in enumerate(frames):
        for key, value in frame.items():
            state[key] = value
        values = state.copy()
        for fn, parents in nodes:
            args = [values[p] for p in parents]
            answer = fn(*args)
            require(valid(answer), (tick, len(values), "payload"))
            require(equal(answer, fn(*map(copy_value, args))), (tick, len(values), "repeat"))
            values.append(answer)
        result = tuple(values[i] for i in targets)
        wanted = oracle(state)
        require(len(result) == len(wanted) and all(map(equal, result, wanted)), ("target", tick))
        if old is not None:
            changed = [j for j, (a, b) in enumerate(zip(result, old)) if not equal(a, b)]
            if oracle is reference_help:
                visit, edit = divmod(tick - 1, 8)
                counts = (2, 0, 4, 2, 2, 2, 5 if visit % 3 == 0 else 0, 0)
                require(len(changed) == counts[edit], ("article effects", tick))
            else:
                require(state[0] == 480 + tick, "clock")
                if tick > 70:
                    require(changed == [30] and result[-1] is None, "end of timetable")
        old = result


def main():
    for seed in (1, 2):
        inputs = workload.cases(seed)
        require(type(inputs) is dict and list(inputs) == ["n-help-preview", "n-departure-export"],
                "case names")
        replay(inputs["n-help-preview"], reference_help)
        replay(inputs["n-departure-export"], reference_departures)
        print("PASS", seed, "both graphs, all payloads and complete ordered targets")


if __name__ == "__main__":
    main()
