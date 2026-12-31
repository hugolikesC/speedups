"""One-minute resource forecast errors for two services sharing a cloud node."""

from random import Random


def _api(rng, n):
    """Requests arrive in bursts. Cached memory decays after the CPU load."""
    base = rng.randint(250, 750)
    resident = rng.randint(700, 1300)
    cpu, memory = base, resident + 2 * base
    burst = 0
    for _ in range(n):
        if not burst and rng.randrange(18) == 0:
            burst = rng.randint(2, 7)
        target = base + rng.randint(-160, 160)
        if burst:
            target += rng.randint(700, 1450)
            burst -= 1
        next_cpu = (cpu + 2 * target) // 3
        working_set = resident + 2 * next_cpu + rng.randint(-60, 60)
        divisor = 2 if working_set > memory else 6
        next_memory = memory + (working_set - memory) // divisor
        yield cpu, memory, next_cpu, next_memory
        cpu, memory = next_cpu, next_memory


def _renderer(rng, n):
    """Independent render jobs reserve buffers until completion."""
    idle_memory = rng.randint(350, 650)
    cpu, memory = 35, idle_memory
    busy = False
    remaining = 0
    for _ in range(n):
        if remaining == 0:
            busy = not busy
            if busy:
                lanes = rng.randint(1, 3)
                remaining = rng.randint(3, 14)
                load = lanes * rng.randint(670, 930)
                buffers = lanes * rng.randint(1400, 3300)
            else:
                remaining = rng.randint(1, 8)
                load, buffers = 35, 0
        jitter = 100 if busy else 20
        next_cpu = load + rng.randint(-jitter, jitter)
        next_memory = idle_memory + buffers + rng.randint(-40, 40)
        yield cpu, memory, next_cpu, next_memory
        cpu, memory = next_cpu, next_memory
        remaining -= 1


def _squared_change(field, scale):
    before = ("+", ("col", 0, field), ("col", 1, field))
    after = ("+", ("col", 0, field + 2), ("col", 1, field + 2))
    change = ("*", scale, ("-", after, before))
    return "*", change, change


def generate(seed, n):
    """Return two independent traces and a scaled sum of squared errors."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 observations per service")
    seeds = Random(seed)
    api = tuple(_api(Random(seeds.getrandbits(64)), n))
    renderer = tuple(_renderer(Random(seeds.getrandbits(64)), n))

    # 4000 millicores and 16384 MiB both map to 2048000 scaled units.
    loss = ("+", _squared_change(0, 512), _squared_change(1, 125))
    return (api, renderer), loss
