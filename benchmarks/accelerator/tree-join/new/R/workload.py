"""Studio lighting cue reports for scheduled scenes, grouped by shooting day."""

from random import Random


def generate(seed, n):
    """Return scenes, plan pages, cue lines, patch and lamps as a join tree."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer scene count from 1 to 8192")
    rng = Random(seed)
    plan_count = max(1, n // 30)
    channel_count = max(1, n // 12)
    stages = max(1, plan_count // 4)

    # Each day stays on one stage. Consecutive scenes often keep the same look.
    scenes = []
    day = 0
    while len(scenes) < n:
        day += 1
        stage = rng.randrange(stages)
        plan = rng.randrange(stage, plan_count, stages)
        for _ in range(min(n - len(scenes), rng.randint(3, 8))):
            if rng.randrange(5) == 0:
                plan = rng.randrange(stage, plan_count, stages)
            passes = rng.choice((1, 1, 1, 2))
            scenes.append((passes, len(scenes), plan, day))

    # Multi-page plans on one stage share the closing fade sheet.
    pages, sheets = [], []
    page_cap = min(3, n // plan_count)
    for stage in range(stages):
        fade = None
        for plan in range(stage, plan_count, stages):
            length = rng.randint(1, page_cap)
            for page in range(length):
                closing = page > 0 and page == length - 1
                if closing and fade is not None:
                    sheet = fade
                else:
                    sheet = len(sheets)
                    sheets.append((stage, closing))
                    if closing:
                        fade = sheet
                pages.append((1, plan, sheet, page))

    # A line adjusts a single control channel by signed steps, or holds it.
    cues = []
    line_cap = min(10, n // len(sheets))
    for sheet, (stage, closing) in enumerate(sheets):
        changes = (-2, -1, -1) if closing else (-2, -1, 0, 1, 1, 2)
        for line in range(rng.randint(1, line_cap)):
            channel = rng.randrange(stage, channel_count, stages)
            cues.append((rng.choice(changes), sheet, line, channel))

    # A channel drives one or more fixtures. Each fixture has separate lamps.
    patch = []
    fixture_cap = min(4, n // channel_count)
    for channel in range(channel_count):
        width = min(fixture_cap, rng.choice((1, 1, 1, 2, 2, 3, 4)))
        for _ in range(width):
            patch.append((1, channel % stages, channel, len(patch)))

    lamps = []
    lamp_cap = min(3, n // len(patch))
    for fixture in range(len(patch)):
        width = min(lamp_cap, rng.choice((1, 1, 1, 2, 3)))
        for slot in range(width):
            lamps.append((rng.randint(1, 2), len(lamps), fixture, slot))

    tables = (tuple(scenes), tuple(pages), tuple(cues), tuple(patch), tuple(lamps))
    edges = ((0, 2, 1), (1, 2, 1), (2, 3, 2), (3, 3, 2))
    return tables, edges, 3
