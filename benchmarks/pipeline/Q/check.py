"""Compare full graph recomputation with the application's direct JSON output."""
import json

from app import case as make_case, direct


def _require(ok, message):
    if not ok:
        raise AssertionError(message)


def _valid(value):
    return value is None or type(value) is str or (
        type(value) is int and -10**18 <= value <= 10**18)


def _indices(items, limit):
    return type(items) is tuple and all(type(i) is int and 0 <= i < limit for i in items)


def _validate(case):
    _require(type(case) is tuple and len(case) == 5, "expected a five-part case")
    initial, nodes, targets, names, frames = case
    _require(type(initial) is tuple and 30 <= len(initial) <= 1200 and
             all(map(_valid, initial)), "invalid inputs")
    _require(type(nodes) is tuple and 150 <= len(nodes) <= 2600, "node count")
    _require(type(frames) is list and 70 <= len(frames) <= 160, "frame count")
    _require(20_000 <= len(nodes) * len(frames) <= 160_000, "evaluation count")
    for i, node in enumerate(nodes, len(initial)):
        _require(type(node) is tuple and len(node) == 2 and callable(node[0])
                 and _indices(node[1], i), f"invalid node at slot {i}")
    _require(_indices(targets, len(initial) + len(nodes)) and 32 <= len(targets) <= 180,
             "invalid targets")
    _require(type(names) is tuple and all(type(k) is str for k in names)
             and len(set(names)) == len(names) == len(targets), "invalid output names")
    live = set(targets)
    for j in reversed(range(len(nodes))):
        if len(initial) + j in live:
            live.update(nodes[j][1])
    _require(len(live) == len(initial) + len(nodes), "unused input or computation")
    for t, edits in enumerate(frames):
        _require(type(edits) is dict and (t or not edits)
                 and _indices(tuple(edits), len(initial)) and all(map(_valid, edits.values())),
                 f"invalid edits at frame {t}")


def _snapshot(edits):
    # Type tags catch replacements such as 1 -> True and avoid mixed bytes/str comparisons.
    return tuple((type(k), k, type(v), v) for k, v in edits.items())


def _wire(names, result):
    rows = sorted(zip(names, result))
    return (json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
            + "\n").encode("ascii")


def replay(case):
    """Return every target tuple in graph order, checking direct bytes after each edit."""
    _validate(case)
    initial, nodes, targets, names, frames = case
    before = tuple(map(_snapshot, frames))
    inputs = list(initial)
    instance = direct(initial, names)
    outputs, retained = [], []
    for t, edits in enumerate(frames):
        for i, value in edits.items():
            inputs[i] = value
        values = inputs.copy()
        for fn, parents in nodes:
            value = fn(*(values[p] for p in parents))
            if not _valid(value):
                raise AssertionError(f"invalid value at frame {t}, slot {len(values)}")
            values.append(value)
        result = tuple(values[i] for i in targets)
        expected = _wire(names, result)
        actual = instance.apply(edits)
        _require(type(actual) is bytes and actual == expected, f"wrong JSON at frame {t}")
        _require(_snapshot(edits) == before[t], f"edits mutated at frame {t}")
        outputs.append(result)
        retained.append((actual, expected))
    _require(tuple(map(_snapshot, frames)) == before, "earlier edits changed")
    _require(all(actual == expected for actual, expected in retained), "retained output changed")
    return outputs


def _visibility(case, answers):
    """Predict visible changes from the actual records without rendering JSON."""
    _require(tuple(map(len, case)) == (609, 400, 96, 96, 95), "board dimensions")
    initial, _, _, names, frames = case
    data, previous, counts = list(initial), [], []
    unchanged_during_pause = 0
    for t, (edits, notices) in enumerate(zip(frames, answers)):
        edited = [i for i, v in edits.items() if data[i] != v]
        for i, v in edits.items():
            data[i] = v
        visible = []
        for j, notice in enumerate(notices):
            centre, local = divmod(j, 12)
            base = 1 + 76 * centre
            site, access, discount, pause = data[base:base + 4]
            start = base + 4 + 6 * local
            title, time, room, fee, capacity, booked = data[start:start + 6]
            _require(0 <= booked <= capacity, "invalid class roster")
            _require(names[j] == f"{site}/class-{local + 1:02d}", "notice path mismatch")
            offer = (max(0, fee - discount), capacity - booked) if pause is None else pause
            visible.append((title, time, room, offer, site, access, data[0]))
            _require(type(notice) is str, "missing notice")
            lines = notice.split("\n")
            ending = [" · ".join((site, access))]
            if data[0] is not None:
                ending.append(data[0])
            _require(lines[:2] == [title, " · ".join((time, room))] and lines[3:] == ending,
                     f"wrong listing details for {names[j]} at frame {t}")
            line = lines[2]
            if pause is not None:
                _require(line == "Bookings paused — " + pause, "pause lost precedence")
            else:
                cents, seats = offer
                price, places = line.split(" · ")
                expected = "Free" if not cents else "$%d.%02d" % divmod(cents, 100)
                _require(price == expected, "wrong fee")
                label = {0: "Waitlist open", 1: "1 seat left"}.get(seats, f"{seats} seats left")
                _require(places == label, "wrong seat count")
        if t:
            actual = {j for j in range(96) if notices[j] != answers[t - 1][j]}
            expected = {j for j in range(96) if visible[j] != previous[j]}
            _require(actual == expected, f"incorrect publication scope at frame {t}")
            counts.append(len(actual))
            if edited and not actual and all(
                    i > 0 and data[4 + 76 * ((i - 1) // 76)] is not None for i in edited):
                unchanged_during_pause += 1
        previous = visible
    _require(unchanged_during_pause == 6 and counts.count(96) == 2, "pause or bulletin coverage")
    return counts


def main():
    seen = {}
    for seed in (1, 2, 1, 2):
        case = make_case(seed)
        answers = replay(case)
        initial, nodes, targets, names, frames = case
        run = (initial, tuple(p for _, p in nodes), targets, names,
               tuple(map(_snapshot, frames)), answers)
        if seed not in seen:
            counts = _visibility(case, answers)
            size = sum(len(_wire(names, result)) for result in answers)
            print(f"Seed {seed} produced {size:,} bytes, {sum(counts)} changed notices "
                  f"and {counts.count(0)} unchanged updates.")
        _require(seen.setdefault(seed, run) == run, f"seed {seed} failed to reproduce")
    print("Full traversal and direct JSON agree for seeds 1 and 2.")


if __name__ == "__main__":
    main()
