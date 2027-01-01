"""How many carriers pass a checkpoint on an eight-place conveyor where each carrier needs an empty place ahead?"""


def initial(seed):
    code = 1 + seed % 254
    a = code % 2
    b = code // 2 % 2
    c = code // 4 % 2
    d = code // 8 % 2
    e = code // 16 % 2
    f = code // 32 % 2
    g = code // 64 % 2
    h = code // 128
    return a, b, c, d, e, f, g, h, 0


def step(a, b, c, d, e, f, g, h, passed):
    ab = a * (1 - b)
    bc = b * (1 - c)
    cd = c * (1 - d)
    de = d * (1 - e)
    ef = e * (1 - f)
    fg = f * (1 - g)
    gh = g * (1 - h)
    ha = h * (1 - a)
    a += ha - ab
    b += ab - bc
    c += bc - cd
    d += cd - de
    e += de - ef
    f += ef - fg
    g += fg - gh
    h += gh - ha
    passed += ha
    return a, b, c, d, e, f, g, h, passed


def control(state, ticks):
    mask = sum(item << i for i, item in enumerate(state[:8]))
    passed = state[8]
    seen = {}
    while ticks:
        if mask in seen:
            before, old = seen[mask]
            cycles, ticks = divmod(ticks, before - ticks)
            passed += cycles * (passed - old)
            if not ticks:
                break
            seen.clear()
        seen[mask] = ticks, passed
        blocked = (mask >> 1) | ((mask & 1) << 7)
        moving = mask & ~blocked
        passed += moving >> 7
        mask = (mask ^ moving) | ((moving << 1) & 255) | (moving >> 7)
        ticks -= 1
    return tuple((mask >> i) & 1 for i in range(8)) + (passed,)
