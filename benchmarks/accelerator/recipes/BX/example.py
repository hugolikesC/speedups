"""Pick the heaviest remaining render jobs for a studio to split."""

from operator import itemgetter
from random import Random


def label():
    return "Animation studio render queue by remaining tile samples"


# Each pass gives its resolution divisor and samples per tile.
_PASSES = (
    ((1, 8), (2, 4)),
    ((1, 32), (1, 8), (2, 4)),
    ((1, 64), (2, 16), (4, 8)),
    ((1, 128), (1, 32), (2, 8), (4, 4)),
)


def _queue(rng, turnover):
    def profile():
        if turnover:
            # Export each layer with its own crop, aligned to eight pixels.
            width = rng.randrange(640, 3841, 8)
            height = rng.randrange(360, 2161, 8)
        else:
            width, height = rng.choice(((1920, 1080), (3840, 2160)))
        return width, height, rng.choice(_PASSES)

    def revision(slot, number):
        return slot, number, 12 * rng.randint(2, 16), profile()

    jobs = [revision(i, rng.randint(1, 8)) for i in range(144)]
    initial = tuple(jobs)
    frames = []
    for _ in range(18):
        count = rng.randint(84, 132) if turnover else rng.randint(20, 36)
        edits = []
        for slot in rng.sample(range(len(jobs)), count):
            _, number, left, settings = jobs[slot]
            if turnover or left == 0 or rng.randrange(8) == 0:
                job = revision(slot, number + 1)
            else:
                left = max(0, left - rng.randint(1, 12))
                job = slot, number, left, settings
            jobs[slot] = job
            edits.append(job)
        frames.append(tuple(edits))
    return (8, initial), tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _queue(rng, False), "turnover": _queue(rng, True)}


def _frame_samples(job):
    width, height, passes = job[3]
    total = 0
    for divisor, samples in passes:
        span = 64 * divisor
        columns = (width + span - 1) // span
        rows = (height + span - 1) // span
        total += columns * rows * samples
    return total


def _row(job, per_frame):
    slot, revision, remaining, _ = job
    return slot, revision, remaining * per_frame


def direct(payload):
    (k, initial), frames = payload
    rows = [_row(job, _frame_samples(job)) for job in initial]
    by_work = itemgetter(2)
    answers = []
    for edits in frames:
        for job in edits:
            rows[job[0]] = _row(job, _frame_samples(job))
        winners = sorted(rows, key=by_work, reverse=True)[:k]
        answers.append(tuple(winners))
    return tuple(answers)


def integrated(engine, payload):
    (k, initial), frames = payload
    project = engine.map(_frame_samples, key=itemgetter(3))
    rows = [_row(job, unit) for job, unit in zip(initial, project.apply(initial))]
    board = engine.rank(tuple(row[2] for row in rows), k)
    answers = []
    for edits in frames:
        replacements = []
        for job, unit in zip(edits, project.apply(edits)):
            row = _row(job, unit)
            rows[row[0]] = row
            replacements.append((row[0], row[2]))
        winners = board.apply(tuple(replacements))
        answers.append(tuple(rows[i] for i in winners))
    return tuple(answers)
