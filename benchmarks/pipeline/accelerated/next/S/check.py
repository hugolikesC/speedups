"""Check the puzzles independently, then compare all wire bytes with json.dumps."""
import json
import random

from stream import cases


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def reference(names, values):
    rows = sorted(zip(names, values))
    text = json.dumps(rows, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    return (text + "\n").encode("ascii")


def stack(frames):
    goal = tuple(range(10, 70))
    require(59 <= len(frames) <= 118 and frames[-1] == goal, "stack endpoint")
    start = frames[0]
    require(sum(abs(a - b) == 1 for a, b in zip(start, start[1:])) <= 1, "starting adjacency")
    for pile in frames:
        require(all(type(x) is int for x in pile) and tuple(sorted(pile)) == goal, "diameters")
    for old, new in zip(frames, frames[1:]):
        # The new top uniquely identifies the end of the reversed prefix.
        length = old.index(new[0]) + 1
        require(length > 1 and old[:length][::-1] + old[length:] == new, "illegal flip")
        end = max(i for i in range(60) if old[i] != goal[i])
        require(length <= end + 1 and goal[end] in (new[0], new[end]), "lost sorted suffix")


def allowed(board, i, j):
    symbols = set("0123456789ABCDEF")
    symbols.difference_update(board[i])
    symbols.difference_update(row[j] for row in board)
    for row in board[i // 4 * 4:i // 4 * 4 + 4]:
        symbols.difference_update(row[j // 4 * 4:j // 4 * 4 + 4])
    return symbols


def grid(frames):
    symbols = set("0123456789ABCDEF")
    require(len(frames) == 97 and len(set(frames)) == 65, "board counts")
    for board in frames:
        require(len(board) == 16 and all(type(row) is str and len(row) == 16 and
                                        set(row) <= symbols | {"."} for row in board),
                "unsafe row or wrong size")
    initial, final = frames[0], frames[-1]
    groups = [*final, *zip(*final)]
    for r in range(0, 16, 4):
        for c in range(0, 16, 4):
            groups.append("".join(row[c:c + 4] for row in final[r:r + 4]))
    require(all(set(group) == symbols for group in groups), "invalid solved board")
    cells = [(i, j) for i in range(16) for j in range(16)]
    holes = {(i, j) for i, j in cells if initial[i][j] == "."}
    require(len(holes) == 64, "initial holes")
    for i, j in holes:
        require(allowed(initial, i, j) == {final[i][j]}, "ambiguous initial entry")

    fills = undos = polls = 0
    for t, board in enumerate(frames[1:], 1):
        old = frames[t - 1]
        changes = [(i, j) for i, j in cells if old[i][j] != board[i][j]]
        if not changes:
            polls += 1
            continue
        require(len(changes) == 1 and changes[0] in holes, "multiple edits or changed clue")
        i, j = changes[0]
        if board[i][j] == ".":
            require(1 < t < len(frames) - 1 and frames[t - 2] == board and frames[t + 1] == old,
                    "undo or redo")
            undos += 1
        else:
            require(old[i][j] == "." and allowed(old, i, j) == {board[i][j]}, "illegal entry")
            fills += 1
    require((fills, undos, polls) == (72, 8, 16), "edit counts")


def replies(names, frames, factory):
    writer = factory(names)
    held = []
    for values in frames:
        expected = reference(names, values)
        actual = writer.encode(values)
        require(type(actual) is bytes and actual == expected, "wire mismatch")
        held.append((actual, expected))
    require(all(a == b for a, b in held), "mutated previous response")
    return sum(len(a) for a, _ in held)


def verify(sample, model):
    require(type(sample) is tuple and len(sample) == 3, "case tuple")
    names, frames, factory = sample
    require(type(names) is tuple and 4 <= len(names) <= 800 and callable(factory), "layout")
    require(all(type(k) is str and len(k) <= 2048 for k in names)
            and len(set(names)) == len(names), "labels")
    require(type(frames) is list and 40 <= len(frames) <= 200, "frames")
    require(1000 <= len(names) * len(frames) <= 30000, "volume")
    require(all(type(f) is tuple and len(f) == len(names) for f in frames), "values")
    model(frames)
    snapshot = frames.copy()
    size = replies(names, frames, factory)
    reverse = [f[::-1] for f in reversed(frames)]
    require(replies(names[::-1], reverse, factory) == size, "reordered replay")
    require(frames == snapshot and size < 4 * 1024**2, "input mutation or byte budget")
    changes = [sum(a != b for a, b in zip(x, y)) for x, y in zip(frames, frames[1:])]
    return len(names), len(frames), sum(changes), changes.count(0), size


def edges(stack_factory, grid_factory):
    # The supplementary character and its surrogate spelling are distinct keys
    # even though their escaped labels have identical bytes.
    labels = ("Ω", "a\n", "", '"', "\\", "%d", "\x00", "😀", "\ud83d\ude00", "\udfff",
              "e\u0301", "é", "🔷" * 2048)
    keys = labels + tuple(f"{i:02d}" for i in range(51, 0, -1))
    for n in (1, 13, 60, 63, 64):
        names = keys[:n]
        low, high = (10,) * n, (99,) * n
        mixed = tuple(10 + i for i in range(n))
        replies(names, (low, high, mixed, low, high), stack_factory)
    for bad in (9, 100):
        try:
            stack_factory(("x",)).encode((bad,))
        except ValueError:
            continue
        raise AssertionError("accepted wrong digit width")
    # Cycle every permitted diameter through each pair of markers.
    short = tuple(chr(255 - i) + chr(i) for i in range(64))
    values = [tuple(10 + (i + j) % 90 for i in range(64)) for j in range(90)]
    replies(short, values, stack_factory)
    blank = ("." * 16,) * len(keys)
    rows = tuple(f"{i:016X}" for i in range(len(keys)))
    replies(keys, (blank, rows, tuple(list(rows)), rows[::-1], blank), grid_factory)
    alphabet = "0123456789ABCDEF."
    boards = [tuple("".join(alphabet[(r + c + j) % 17] for c in range(16)) for r in range(16))
              for j in range(17)]
    replies(short[:16], boards, grid_factory)


def main():
    before = random.getstate()
    checks = {"prefix-flip-stack": stack, "hex-grid-progress": grid}
    print("seed case labels frames changed_fields repeated_replies bytes")
    for seed in (1, 2):
        data = cases(seed)
        repeat = cases(seed)
        require(type(data) is dict and data.keys() == checks.keys(), "case names")
        for name, check in checks.items():
            sample = data[name]
            stats = verify(sample, check)
            require(sample[:2] == repeat[name][:2], "nondeterministic data")
            print(seed, name, *stats)
        if seed == 1:
            edges(data["prefix-flip-stack"][2], data["hex-grid-progress"][2])
    require(before == random.getstate(), "global RNG changed")


if __name__ == "__main__":
    main()
