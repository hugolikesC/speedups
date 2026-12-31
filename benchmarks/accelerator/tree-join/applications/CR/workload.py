"""Synthetic game replay summaries grouped by arena."""

from random import Random


def _band(delta):
    return max(-2, min(2, delta))


def generate(seed, n):
    """Use n CPU summaries as the capture budget, ending mid-session if needed."""
    if not 1 <= n <= 8192:
        raise ValueError("n must be between 1 and 8192")
    rng = Random(seed)
    sessions, phases, cpu, gpu, pacing = [], [], [], [], []

    while len(cpu) < n:
        session = len(sessions) + 1
        start = len(cpu)
        build = rng.choice((-1, 1))
        preset = rng.randrange(3)
        arena = rng.randrange(12)
        target_fps = rng.choice((60, 120))
        pressure = rng.randint(-1, 1) + (1 if target_fps == 120 else 0)
        sessions.append((build, session, preset, arena))

        # Opening, active play and results have different load profiles.
        for stage, extra_load in enumerate((0, 1, -1)):
            if len(cpu) == n:
                break
            phase = len(phases) + 1
            importance = 2 if stage == 1 else 1
            phases.append((importance, stage, phase, session))
            load = pressure + extra_load
            # Arenas differ in CPU versus GPU demand. The trial build moves
            # some active-play work from the CPU to the GPU.
            balance = arena % 3 - 1
            if build == 1 and stage == 1:
                balance -= 1
            samples = min(n - len(cpu), rng.randint(3, 6))

            for _ in range(samples):
                worker = rng.randrange(3)
                delta = load + balance + rng.randint(-2, 2)
                cpu.append((_band(delta), phase, worker, target_fps))

            for _ in range(rng.randint(1, min(4, samples))):
                render_pass = rng.randrange(3)
                delta = load - balance + preset - 1 + rng.randint(-2, 2)
                gpu.append((_band(delta), render_pass, preset, phase))

        # On-time windows still contribute to the unweighted count.
        for window in range(rng.randint(1, min(4, len(cpu) - start))):
            missed = 1 if rng.randrange(10) < 2 + pressure + preset else 0
            pacing.append((missed, session, target_fps, window))

    tables = tuple(map(tuple, (sessions, phases, cpu, gpu, pacing)))
    edges = ((0, 1, 3), (1, 2, 1), (1, 2, 3), (0, 1, 1))
    return tables, edges, 3
