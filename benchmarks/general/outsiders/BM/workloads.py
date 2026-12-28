"""Plan texture residency under a fixed memory pool and transient decode costs."""

from bisect import bisect_right
from math import gcd
from random import Random


def label():
    return (
        "Preview texture residency as a scene editor allocates buffers",
        "Plan the same texture set for workers with unrelated memory loads",
    )


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    # KiB. Texture pages share a pool with more finely allocated buffers.
    pool = 128 * 1024
    page = 128
    textures = []
    for _ in range(96):
        # RGBA dimensions are multiples of 64 pixels.
        pixels = (4 + draw(13)) * (4 + draw(13)) * 64 * 64
        raw = pixels * 4 // 1024
        resident = ((raw + page - 1) // page) * page
        temporary = (2 + draw(8) + (raw + 255) // 256) * page
        textures.append((resident, pool - temporary))

    # A fresh dry run uses the current load, without retaining the proposed set.
    load = pool // 3 + 4 * draw(4096)
    editor = []
    for _ in range(64):
        editor.append(load)
        chunks = 512 if draw(8) == 0 else 48
        load = min(pool, max(0, load + 4 * (draw(chunks) - draw(chunks))))

    workers = tuple(4 * draw(pool // 4 + 1) for _ in range(64))
    plan = tuple(textures)
    return {"ordinary": ("admit", plan, tuple(editor)),
            "adverse": ("admit", plan, workers)}


def special(payload):
    """Answer ordered admission queries using a prefix index and page units."""
    op, rows, loads = payload
    if op != "admit":
        raise ValueError(op)
    n = len(rows)
    if not n or not loads:
        return ((),) * len(loads)

    anchor = rows[0][1]
    unit = total = 0
    prefix = []
    required = []
    for i, (size, cap) in enumerate(rows):
        if unit != 1:
            unit = gcd(unit, size, cap - anchor)
        total += size
        prefix.append((i, total))
        need = total - cap
        required.append(max(need, required[-1]) if i else need)

    # No later texture can fit above this suffix's largest starting load.
    last_start = [0] * n
    best = rows[-1][1] - rows[-1][0]
    for i in range(n - 1, -1, -1):
        size, cap = rows[i]
        if cap - size > best:
            best = cap - size
        last_start[i] = best

    cache = {}
    results = []
    for load in loads:
        key = (anchor - load) // unit
        answer = cache.get(key)
        if answer is None:
            k = bisect_right(required, -load)
            selected = prefix[:k]
            added = selected[-1][1] if k else 0
            # k is the first rejected texture when the prefix is incomplete.
            for i in range(k + 1, n):
                if load + added > last_start[i]:
                    break
                size, cap = rows[i]
                if load + added + size <= cap:
                    added += size
                    selected.append((i, added))
            answer = tuple(selected)
            cache[key] = answer
        results.append(answer)
    return tuple(results)
