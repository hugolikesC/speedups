"""Quote a community gym for one tournament booking, in cents."""

from random import Random


SOURCE = (
    "sum((courts + (extra if ha*x*x + hb*x + hc <= 0 else 0)) * "
    "((peak if pa*x*x + pb*x + pc >= 0 else base) - "
    "(step*x if da*x*x + db*x + dc < 0 else ceiling)) + "
    "(attendant if sa*x*x + sb*x + sc > 0 else 0) + "
    "(key_fee if ka*x*x + kb*x + kc == 0 else 0) for x in range(n))"
)


def generate(seed, n):
    """Build one venue tariff and a booking of n consecutive half-hours."""
    if seed is None:
        seed = 0
    rng = Random(2 * seed if seed >= 0 else -2 * seed - 1)
    last = max(0, n - 1)

    # The first and last slots of each window are both included.
    heats_start = last * rng.randint(12, 24) // 100
    heats_end = last * rng.randint(55, 69) // 100
    peak_start = last * rng.randint(42, 54) // 100
    peak_end = last * rng.randint(82, 96) // 100
    shift_start = last * rng.randint(3, 10) // 100
    shift_end = last * rng.randint(70, 84) // 100

    courts = rng.randint(1, 2)
    base = 50 * rng.randint(24, 42)
    step = 5 * rng.randint(3, 8)
    ceiling = 25 * rng.randint(6, 16)
    return {
        "n": n,
        "courts": courts,
        "extra": rng.randint(1, 4 - courts),
        "base": base,
        "peak": base + 50 * rng.randint(5, 14),
        "step": step,
        "ceiling": ceiling,
        "attendant": 50 * rng.randint(24, 45),
        "key_fee": 50 * rng.randint(10, 25),
        # The polynomial with roots u and v is x*x - (u+v)*x + u*v.
        "ha": 1, "hb": -(heats_start + heats_end), "hc": heats_start * heats_end,
        "pa": -1, "pb": peak_start + peak_end, "pc": -peak_start * peak_end,
        "da": 0, "db": step, "dc": -ceiling,
        "sa": 1, "sb": -(shift_start + shift_end), "sc": shift_start * shift_end,
        "ka": 1, "kb": -last, "kc": 0,
    }


def direct(params):
    """Price each slot literally. Use only for short bookings."""
    n = params["n"]
    courts, extra = params["courts"], params["extra"]
    base, peak = params["base"], params["peak"]
    step, ceiling = params["step"], params["ceiling"]
    attendant, key_fee = params["attendant"], params["key_fee"]
    ha, hb, hc = params["ha"], params["hb"], params["hc"]
    pa, pb, pc = params["pa"], params["pb"], params["pc"]
    da, db, dc = params["da"], params["db"], params["dc"]
    sa, sb, sc = params["sa"], params["sb"], params["sc"]
    ka, kb, kc = params["ka"], params["kb"], params["kc"]
    return sum(
        (courts + (extra if ha*x*x + hb*x + hc <= 0 else 0)) *
        ((peak if pa*x*x + pb*x + pc >= 0 else base) -
         (step*x if da*x*x + db*x + dc < 0 else ceiling)) +
        (attendant if sa*x*x + sb*x + sc > 0 else 0) +
        (key_fee if ka*x*x + kb*x + kc == 0 else 0)
        for x in range(n)
    )
