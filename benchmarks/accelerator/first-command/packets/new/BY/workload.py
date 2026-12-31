"""Cost, sample area, print alignment and cutting waste for a textile studio."""


SAMPLES = (
    "sum((panel[1]+bolt[1])*bolt[2]*panel[2] + bolt[3] + panel[3] "
    "for panel in designs for bolt in stock if bolt[0] >= panel[0])"
)
SWATCHES = (
    "sum((2*margin + (end-start+1)*pitch)*height "
    "for end in range(n) for start in range(end+1))"
)


def generate(seed, count):
    mask = (1 << 64) - 1
    state = (seed + 127) & mask

    def pick(size):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * size) >> 64

    result = []
    while len(result) < count:
        repeat = 8 + pick(33)
        # Width, length, quantity, finishing fee for each design.
        designs = tuple(
            (45 + pick(116), 60 + pick(181), 1 + pick(4), 100 + pick(401))
            for _ in range(1 + pick(18))
        )
        # Usable width, trim per piece, price per cm, bolt handling fee.
        stock = tuple(
            (85 + pick(101), pick(10), 2 + pick(12), 50 + pick(231))
            for _ in range(1 + pick(18))
        )
        samples = ("sum", SAMPLES, {"designs": designs, "stock": stock})
        sizes = {"n": pick(19), "margin": 1 + pick(4),
                 "pitch": repeat, "height": 12 + pick(29)}
        swatches = ("ranges", SWATCHES, sizes)

        # Registration error is carried into each new screen orientation.
        rotations = ((1, 0, 0, 1), (0, -1, 1, 0), (-1, 0, 0, -1), (0, 1, -1, 0))
        steps = []
        for _ in range(1 + pick(4)):
            a, b, c, d = rotations[pick(4)]
            dx, dy = pick(7) - 3, pick(7) - 3
            if a == 1 and dx == dy == 0:
                dx = 1
            steps.append(((a, b, 0, 0, dx), (c, d, 0, 0, dy),
                          (a, b, 1, 0, dx), (c, d, 0, 1, dy)))
        initial = (pick(15) - 7, pick(15) - 7, 0, 0)
        register = ("step", "", (initial, tuple(steps), pick(121)))

        # A seam cannot begin inside the featured band of a repeat.
        # Trim forward only as far as the first permitted position.
        length = designs[pick(len(designs))][1]
        band = 1 + pick(repeat // 3)
        left = pick(repeat - band + 1)
        right = left + band
        waste = tuple(right - i if left <= i < right else 0 for i in range(repeat))
        nxt = tuple((i + waste[i] + length) % repeat for i in range(repeat))
        requests = tuple((pick(repeat), pick(201)) for _ in range(1 + pick(16)))
        cutting = ("walk", "", (nxt, waste, requests))

        batch = [samples, swatches, register, cutting]
        while batch:
            result.append(batch.pop(pick(len(batch))))
    return tuple(result[:count])


def direct(kind, source, data):
    if kind == "sum":
        designs, stock = data["designs"], data["stock"]
        return sum((panel[1]+bolt[1])*bolt[2]*panel[2] + bolt[3] + panel[3]
                   for panel in designs for bolt in stock if bolt[0] >= panel[0])
    if kind == "ranges":
        n, margin = data["n"], data["margin"]
        pitch, height = data["pitch"], data["height"]
        return sum((2*margin + (end-start+1)*pitch)*height
                   for end in range(n) for start in range(end+1))
    if kind == "step":
        state, schedule, ticks = data
        for index in range(ticks):
            matrix = schedule[index % len(schedule)]
            updated = []
            for row in matrix:
                value = row[-1]
                for coefficient, old in zip(row, state):
                    value += coefficient * old
                updated.append(value)
            state = tuple(updated)
        return state
    nxt, waste, requests = data
    report = []
    for phase, count in requests:
        offcuts = 0
        for _ in range(count):
            offcuts += waste[phase]
            phase = nxt[phase]
        report.append((phase, offcuts))
    return tuple(report)
