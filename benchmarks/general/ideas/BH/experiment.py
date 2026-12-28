"""Reverse demand for ordered batches of simultaneous assignments."""

from dataclasses import dataclass, fields


@dataclass(slots=True)
class Work:
    scans: int = 0       # stages visited backwards
    tests: int = 0       # destination membership tests
    links: int = 0       # source indices visited backwards
    groups: int = 0      # (original position, selected assignments) records
    retained: int = 0    # assignment references in those records
    prefix: int = 0      # stages executed directly without planning
    cut: int = 0         # stages skipped without inspecting them
    stages: int = 0      # forward stage commits
    calls: int = 0       # also values staged and values stored
    reads: int = 0       # callback arguments gathered from slots


def _commit(state, index, stage, work):
    pending = []
    for dst, sources, compute in stage:
        args = tuple(state[j] for j in sources)
        pending.append((dst, compute(index, args)))
        work.reads += len(sources)
    for dst, value in pending:
        state[dst] = value
    work.stages += 1
    work.calls += len(stage)


def direct(initial, program):
    """Evaluate every expression, with no dependency analysis."""
    state = list(initial)
    work = Work(prefix=len(program))
    for index, stage in enumerate(program):
        _commit(state, index, stage, work)
    return tuple(state), work


def demand(initial, program, patience=8):
    """Plan only from the current input. None disables the dense suffix guard."""
    work = Work()
    live = (1 << len(initial)) - 1
    plan = []
    end = len(program)
    stalled = 0
    while end and live:
        end -= 1
        stage = program[end]
        work.scans += 1
        kept = []
        pending = live
        needed = 0
        for assignment in reversed(stage):
            work.tests += 1
            dst, sources, _ = assignment
            bit = 1 << dst
            if pending & bit:
                kept.append(assignment)
                pending ^= bit
                for j in sources:
                    needed |= 1 << j
                work.links += len(sources)
                if not pending:
                    break
        if kept:
            kept.reverse()
            plan.append((end, kept))
            work.retained += len(kept)

        # Reads cannot make an earlier assignment in this same stage live.
        before = pending | needed
        stalled = stalled + 1 if before == live and len(kept) == len(stage) else 0
        live = before
        if patience is not None and stalled >= patience:
            break

    work.groups = len(plan)
    state = list(initial)
    if live:
        work.prefix = end
        for index in range(end):
            _commit(state, index, program[index], work)
    else:
        work.cut = end
    for index, stage in reversed(plan):
        _commit(state, index, stage, work)
    return tuple(state), work


# Applications use immutable values. Input and descriptor construction are shared.
def tile_editor():
    def stroke(shade):
        def paint(index, args):
            ink = tuple((shade + index + x * y) % 256 for y in range(8) for x in range(8))
            if not args:
                return ink
            return tuple((3 * new + old) // 4 for new, old in zip(ink, args[0]))
        return paint

    initial = ((0,) * 64,) * 12
    program = []
    for i in range(96):
        stage = []
        for delta in range(4):
            tile = (5 * i + delta) % len(initial)
            sources = () if (i + delta) % 3 == 0 else (tile,)
            stage.append((tile, sources, stroke(7 * i + delta)))
        program.append(tuple(stage))
    return initial, program


def quote_sheet():
    def offer(percent):
        return lambda i, a: tuple(q * p * percent // 100 for q, p in zip(*a))

    def tax(i, a):
        return tuple((n * 7 + 50) // 100 for n in a[0])

    def freight(i, a):
        return tuple(0 if n >= 5000 else 200 + 15 * q for q, n in zip(*a))

    def lowest(i, a):
        return tuple(min(x, y) for x, y in zip(*a))

    qty = tuple(i % 11 + 1 for i in range(48))
    price = tuple(310 + 19 * i for i in range(48))
    gross = offer(100)(0, (qty, price))
    initial = (qty, price, gross, (0,) * 48, (0,) * 48, gross)
    # Each stage publishes a new offer and processes the preceding offer.
    program = [((2, (0, 1), offer(65 + (i * 7) % 36)), (3, (2,), tax),
                (4, (0, 2), freight), (5, (5, 2), lowest)) for i in range(64)]
    return initial, program


def document():
    def import_text(text):
        return lambda i, a: text

    def expand(i, a):
        return a[0].replace("{title}", a[1]).replace("{rev}", str(i))

    def trim(i, a):
        return "\n".join(line.strip() for line in a[0].splitlines() if line.strip())

    def append(i, a):
        return a[0] + "\n" + a[1]

    initial = ("Field guide", "", "", "", "")
    program = []
    for draft in range(24):
        page = 1 + draft % 3
        text = f"  {{title}}  \n\n  Draft {draft}, revision {{rev}}  \n"
        program.extend([((page, (), import_text(text)),), ((page, (page, 0), expand),),
                        ((page, (page,), trim),), ((4, (page, 0), append),)])
    return initial, program


def dense_chain(reset=False):
    def blend(i, a):
        return 3 * a[0] - a[1] + i

    stage = ((0, (0, 1), blend), (1, (1, 0), blend))
    program = [stage] * 96
    if reset:
        program[-9] = ((0, (), lambda i, a: 7), (1, (), lambda i, a: -3))
    return (2, 5), program


def revisions(program):
    # Edits are common inputs to both evaluators, made between completed calls.
    yield program
    program.insert(-2, program[-2])
    yield program
    del program[1:4]
    yield program
    program[-2], program[-1] = program[-1], program[-2]
    yield program


def compare(name, sample, edited=True, patience=8):
    initial, program = sample
    totals = (Work(), Work())
    outputs = []
    versions = revisions(program) if edited else [program]
    for current in versions:
        expected, base = direct(initial, current)
        actual, planned = demand(initial, current, patience)
        assert actual == expected
        outputs.append((actual, expected))
        for total, part in zip(totals, (base, planned)):
            for f in fields(Work):
                setattr(total, f.name, getattr(total, f.name) + getattr(part, f.name))
    assert all(a == b for a, b in outputs)
    print(name, len(outputs), "versions")
    print("  direct", totals[0])
    print("  demand", totals[1])


def main():
    compare("tiles", tile_editor())
    compare("quotes", quote_sheet())
    compare("document", document())
    compare("dense", dense_chain(), False)
    compare("hidden reset", dense_chain(True), False)
    compare("hidden reset without guard", dense_chain(True), False, None)


if __name__ == "__main__":
    main()
