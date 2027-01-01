"""Compare coincident clocks with all six comparison operators.

Every pair represents the same rational line before rounding. One
pair uses identical text. The others change the unit of measurement
by multiplying the numerator and divisor by the same positive factor.
"""


def _batches(batch, count):
    # Weight each frame's one-based position by its squared batch index.
    # In batch j the positions sum to batch²*j + batch*(batch+1)/2.
    source = "sum((x + 1) * (x // batch)**2 for x in range(n) if x // batch == x // batch)"
    params = {"n": batch*count, "batch": batch}
    squares = (count-1)*count*(2*count-1)//6
    cubes = (count*(count-1)//2)**2
    want = batch*batch*cubes + batch*(batch+1)//2*squares
    return "Identical batch counters", source, params, want


def _reverse(span, count, tail):
    # Ticks before the start mark have negative block numbers. Block
    # j contributes -span*(j+1)³. The final block has only tail ticks.
    source = ("sum(((-x - 1) // span)**3 if (-x - 1) // span <= "
              "(-factor * x - factor) // wide else 7 for x in range(n))")
    factor = 10**6
    params = {"n": span*count + tail, "span": span,
              "factor": factor, "wide": factor*span}
    want = -span*(count*(count+1)//2)**2 - tail*(count+1)**3
    return "Backward clock with a partial block", source, params, want


def _lag(unit):
    # The clock reads floor(x-(x+1)/unit) = x-1 through the last
    # tick, where the quotient is exact. The cubed lag is always one.
    source = ("sum(0 if (step * x - 1) // unit > (twice * x - 2) // wide "
              "else (x - ((step * x - 1) // unit))**3 for x in range(n))")
    params = {"n": unit, "step": unit-1, "unit": unit,
              "twice": 2*(unit-1), "wide": 2*unit}
    return "One tick behind", source, params, unit


def _strict(n):
    # Doubling both parts of the quotient cannot put either clock
    # ahead. The positive penalty would expose any admitted tick.
    source = ("sum(((11 - 7*x) // 13)**2 + 1 for x in range(n) "
              "if (11 - 7*x) // 13 < (22 - 14*x) // 26)")
    return "No early ticks", source, {"n": n}, 0


def _phase(count):
    # The phase in thirds starts at -1 before reduction. Remainders
    # cycle through 2, 1, 0, scoring nine per cycle and eight at the end.
    source = ("sum((2*x - 1 - 3*((2*x - 1) // 3))**3 for x in range(n) "
              "if (2*x - 1) // 3 >= (rate*x - phase) // denom)")
    scale = 10**15 // 3
    params = {"n": 3*count + 1, "rate": 2*scale,
              "phase": scale, "denom": 3*scale}
    return "Phase in thirds", source, params, 9*count + 8


def _shift(unit):
    # Add the rounded offset to the frame index, then square it.
    # The offset is -2 until the last frame, when it becomes -1.
    source = ("sum(0 if (x - shift) // unit != (3*x - triple) // wide "
              "else (x + ((x - shift) // unit))**2 for x in range(n))")
    shift = 2*unit - 1
    params = {"n": unit, "shift": shift, "unit": unit,
              "triple": 3*shift, "wide": 3*unit}
    # Sum (x-2)² through x=k, then add k² for the final frame.
    k = unit-2
    want = k*(k+1)*(2*k+1)//6 - 2*k*(k+1) + 4*(k+1) + k*k
    return "Final frame offset change", source, params, want


def cases():
    return (_batches(10**6, 10**9), _reverse(999999937, 999999, 37),
            _lag(5*10**14), _strict(41), _phase(10**15//3), _shift(17))
