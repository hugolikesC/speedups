"""Synthetic event snapshots from a document exporter's regression suite."""
from random import Random


_LANES = (1, 2, 3)
_FORMATS = ("html", "text", "xml", "rst")
_FIXTURES = (
    "guide/start.md",
    "latin/café.md",
    "decomposed/cafe\u0301.md",
    "日本語/見出し.md",
    'syntax/"quotes".md',
    "icons/🌐.md",
)


def _build(number, pick):
    # Each revision touches three of the four exporters.
    omitted = _FORMATS[(number - 1) % len(_FORMATS)]
    manifest = [
        f"{fmt}/{source}"
        for fmt in _FORMATS if fmt != omitted
        for source in _FIXTURES
    ]
    running, finished = {}, {}
    clock = 0

    def snapshot(step, message):
        # Active workers first, in lane order, then results in completion
        # order. The archive reassembles the same checks in manifest order.
        active = {running[lane][1]: lane for lane in _LANES if lane in running}
        passed = sum(row[0] is True for row in finished.values())
        failed = sum(row[0] is False for row in finished.values())
        done = step == "archive"
        record = {
            "build": number,
            "step": step,
            "elapsed_ms": clock,
            "planned": len(manifest),
            "running": len(active),
            "passed": passed,
            "failed": failed,
            "skipped": len(finished) - passed - failed,
            "done": done,
            "ok": (failed == 0) if done else None,
            "message": message,
        }
        paths = manifest if done else [*active, *finished]
        for path in paths:
            if path in active:
                record["result/" + path] = None
                record["worker/" + path] = active[path]
                continue
            result, duration, note, delta = finished[path]
            record["result/" + path] = result
            if duration is not None:
                record["ms/" + path] = duration
            if note is not None:
                record["detail/" + path] = note
            if delta is not None:
                record["line_delta/" + path] = delta
        return record

    yield snapshot("queue", "Waiting for a build slot")
    clock += pick(40, 300)
    yield snapshot("compile", "Compiling the selected exporters")
    clock += pick(500, 2400)

    pending = manifest.copy()
    if number % 2 == 0:
        skip = pending.pop(pick(0, len(pending) - 1))
        finished[skip] = (None, None, "Skipped pending fixture review", None)
    # Some builds have one or more deliberately changed reference outputs.
    candidates = pending.copy()
    failures = set()
    if number in (2, 3, 5):
        for _ in range(pick(1, 3)):
            failures.add(candidates.pop(pick(0, len(candidates) - 1)))
    queue = iter(pending)

    def dispatch(lane):
        path = next(queue, None)
        if path is not None:
            duration = pick(20, 260)
            running[lane] = (clock + duration, path, duration)

    for lane in _LANES:
        dispatch(lane)
    yield snapshot("test", "Compiled — starting snapshot checks")
    while running:
        lane = min(running, key=lambda i: (running[i][0], i))
        clock, path, duration = running.pop(lane)
        ok = path not in failures
        detail = delta = None
        if not ok:
            expected = pick(40, 450)
            delta = pick(1, 9) * (-1 if pick(0, 1) else 1)
            artifact = f"diff-{number:02d}-{len(finished) + 1:02d}.patch"
            detail = (
                f'Expected "{expected} lines"\n\tobserved "{expected + delta} lines"'
                f"\n\tsee artifacts\\{artifact}"
            )
        finished[path] = (ok, duration, detail, delta)
        dispatch(lane)
        yield snapshot("test", ("Passed " if ok else "Mismatch in ") + path)

    clock += pick(10, 75)
    yield snapshot("archive", "Published regression report")


def cases(seed: int) -> dict[str, list[dict]]:
    """Return independent, ordered snapshots of six synthetic builds."""
    rng = Random(seed)

    def pick(low, high):
        # Use the stable seeded random() sequence, including for integer picks.
        return low + int(rng.random() * (high - low + 1))

    return {"suite-progress": [row for build in range(1, 7) for row in _build(build, pick)]}
