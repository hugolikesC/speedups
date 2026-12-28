"""Order production renders by their latest permissible start."""

from operator import sub
from random import Random
import re


DIRECTIVE = (rb"\bRENDER ([BS][0-9]{3}) frames=([0-9]{1,4}) "
             rb"slots=([0-9]{1,2}) spf=([0-9]{1,3})"
             rb"(?: plate=(B[0-9]{3}) due=([0-9]{1,6}))?;")
STARTUP = 12


def label():
    return "Ordering render jobs for shots and shared backgrounds"


def _export(sequence, jobs):
    plate = b"B%03d" % sequence
    lines = [b"sequence %03d - full quality" % sequence]
    for i, row in enumerate(jobs):
        name = b"S%03d" % (6 * (sequence - 1) + i) if i else plate
        line = b"RENDER %s frames=%d slots=%d spf=%d" % (name, *row[:3])
        if i:
            line += b" plate=%s due=%d" % (plate, row[3])
        lines.append(line + b";")
    return b"\n".join(lines) + b"\n"


def inputs(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def session(turnover):
        sheets = []
        for _ in range(8):
            jobs = [[24 + pick(73), 2, 10 + pick(31)]]
            for _ in range(6):
                jobs.append([48 + pick(193), 2 << pick(3), 5 + pick(36),
                             60 * (10 + pick(51))])
            sheets.append(jobs)

        frames = []
        for step in range(24):
            if step and turnover:
                # Compare complete farm allocations and quality presets.
                quality = 5 + pick(8)
                for jobs in sheets:
                    for row in jobs:
                        row[1] = 2 << pick(4)
                        row[2] = quality * (1 + pick(5))
            elif step:
                jobs = sheets[pick(len(sheets))]
                row = jobs[pick(len(jobs))]
                field = pick(len(row))
                if field == 0:
                    row[0] += 1 if pick(2) else -1
                elif field == 1:
                    row[1] = 2 << pick(4)
                elif field == 2:
                    row[2] = 5 + pick(36)
                else:
                    row[3] = 60 * (10 + pick(51))
            frames.append(tuple(_export(i, jobs) for i, jobs in enumerate(sheets, 1)))
        return tuple(frames)

    return {"local": session(False), "turnover": session(True)}


def direct(payload):
    pattern = re.compile(DIRECTIVE)
    replies = []
    for documents in payload:
        plates, deadlines, queue = {}, {}, []
        for document in documents:
            for match in pattern.finditer(document):
                name, frames, slots, spf, plate, due = match.groups()
                workers = int(slots)
                duration = STARTUP + ((int(frames) + workers - 1) // workers) * int(spf)
                if plate is None:
                    plates[name] = duration
                else:
                    start = int(due) - duration
                    queue.append((start, name, duration))
                    if plate not in deadlines or start < deadlines[plate]:
                        deadlines[plate] = start
        for name, duration in plates.items():
            queue.append((deadlines[name] - duration, name, duration))
        queue.sort()
        replies.append(tuple(queue))
    return tuple(replies)


def _waves(frames, slots):
    return (frames + slots - 1) // slots


def _duration(waves, spf):
    return STARTUP + waves * spf


def _earliest(*starts):
    return min(starts)


def _compile(engine, records):
    graph = engine.graph()
    inputs_by_job, durations, starts, needs = {}, {}, {}, {}
    for name, fields in records.items():
        plate = fields[5]
        columns = (2, 3, 4) if plate is None else (2, 3, 4, 6)
        controls = {i: graph.input(int(fields[i])) for i in columns}
        inputs_by_job[name] = controls
        waves = graph.call(_waves, controls[2], controls[3])
        duration = graph.call(_duration, waves, controls[4])
        durations[name] = duration
        if plate is not None:
            start = graph.call(sub, controls[6], duration)
            starts[name] = start
            needs.setdefault(plate, []).append(start)
    for plate, constraints in needs.items():
        deadline = graph.call(_earliest, *constraints)
        starts[plate] = graph.call(sub, deadline, durations[plate])
    names = tuple(records)
    runner = graph.compile(*(starts[name] for name in names), *durations.values())
    return runner, names, inputs_by_job


def integrated(engine, payload):
    search = engine.search(DIRECTIVE)
    previous = last_values = None
    replies = []
    for documents in payload:
        records = {hit.values[1]: hit.values
                   for page in search.apply(documents) for hit in page}
        changes = {}
        if previous is None:
            runner, names, controls = _compile(engine, records)
        else:
            for name, fields in records.items():
                old = previous[name]
                if fields[0] != old[0]:
                    for i, handle in controls[name].items():
                        if fields[i] != old[i]:
                            changes[handle] = int(fields[i])
        values = runner.apply(changes)
        if values != last_values:
            n = len(names)
            queue = tuple(sorted(zip(values[:n], names, values[n:])))
            last_values = values
        replies.append(queue)
        previous = records
    return tuple(replies)
