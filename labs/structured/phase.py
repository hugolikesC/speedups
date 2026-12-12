"""Independent run-sum baseline for signed periodic measures."""
from itertools import accumulate

if __package__:
    from .periodic import _validate
else:
    from periodic import _validate


def _stride(m, a, b, span):
    """Heuristically minimize runs over Euclidean convergents of a/b.

    A convergent p/h has residual d = h*a-p*b. The h arithmetic
    subsequences together have at most 2h + m*abs(d)/span runs. The
    objective below estimates h + m*abs(d)/span ignoring endpoint effects.
    Correctness is independent of the choice as long as 1 <= h <= m.
    """
    prev, rem = b, a % b
    older, h = 0, 1
    best = None
    while h <= m:
        cost = h*span + m*rem
        if best is None or cost < best:
            best, width = cost, h
        if not rem:
            break
        q, r = divmod(prev, rem)
        prev, rem = rem, r
        older, h = h, older+q*h
    delta = width*a % b
    if 2*delta > b:
        delta -= b
    return width, delta


def phase(n, width, labels, span, values):
    """Group by block labels using near-aligned cycle strides.

    Same input validation and dictionary order as periodic.sweep.
    """
    _validate(n, width, labels, span, values)
    if not n:
        return {}
    p, q = len(labels), len(values)
    a, b = p*width, q*span
    m, tail = divmod(n, a)
    part = [span*x for x in accumulate(values, initial=0)]
    total = part[-1]

    def prefix(pos):
        cycles, offset = divmod(pos, b)
        j, left = divmod(offset, span)
        return cycles*total + part[j] + left*values[j]

    # Use each label cycle j = r + h*t. If h*a = k*b + delta,
    # F(j*a+c) = t*k*F(b) + F(r*a+c+t*delta) for the metric prefix F.
    # The first term is independent of c and cancels in differences.
    runs = []
    step = 0
    if m:
        h, delta = _stride(m, a, b, span)
        step = abs(delta)
        for r in range(h):
            count = 1 + (m-1-r)//h
            # Reverse negative steps, which leaves the sum unchanged.
            start = r*a + (count-1)*delta if delta < 0 else r*a
            runs.append((start, count))

    # With at most one boundary crossing per subsequence, extend the
    # initial slope, then sum a triangular correction at the next slope.
    # Reducing start modulo b omits only a constant independent of c.
    short = []
    if runs and (runs[0][1]-1)*step <= span:
        short = [(start % b, count, step*(count-1), step*(count*(count-1)//2))
                 for start, count in runs]
        slopes = list(values)*2 + [values[0]]
        offsets = part[:-1] + [total+x for x in part[:-1]]

    def at(c):
        result = prefix(m*a+min(tail, c)) if tail else 0
        if short:
            turns, offset = divmod(c, b)
            result += turns*m*total
            for start, count, spread, increment in short:
                j, left = divmod(start+offset, span)
                val = slopes[j]
                result += count*offsets[j] + val*(count*left+increment)
                excess = left+spread-span
                if excess > 0:
                    length = (excess-1)//step + 1
                    result += (slopes[j+1]-val)*(length*excess-step*(length*(length-1)//2))
            return result
        for start, count in runs:
            x = start+c
            while count:
                # Until the next metric block, F has constant slope.
                cycles, offset = divmod(x, b)
                j, left = divmod(offset, span)
                take = count
                if step and left+(count-1)*step >= span:
                    take = 1 + (span-1-left)//step
                result += (take*(cycles*total+part[j]) +
                           values[j]*(take*left+step*(take*(take-1)//2)))
                count -= take
                x += take*step
        return result

    # Across all slots the consecutive differences sum to F(n).
    out = {}
    first = last = at(0)
    slots = min(p, (n+width-1)//width)
    for i in range(slots):
        end = first + prefix(n) if i+1 == slots else at((i+1)*width)
        label = labels[i]
        out[label] = out.get(label, 0) + end-last
        last = end
    return out
