"""Bill mismatched tray forecasts by the fill of the nominal last tray.

Write the nominal item count as start+x = c*h+t, 1 <= t <= c.
Every occurrence of fill t has the same cost P(t), regardless of h.
The adjusted count differs by sign*(A - drift*x/scale). The two ceilings
agree precisely when this change is in (-t, c-t]. Endpoints matter
because an exact fill still belongs to the current tray.
"""


def _prefix(t, u, v):
    # Sum P(i) = u*(i-1)*i*(i+1) + v*i*(i+1) from i=1 through t.
    return t*(t+1)*(t+2)*(3*u*(t-1) + 4*v) // 12


def _pair(t, u, v):
    # Prefix sums of P(i) and (i-1)*P(i). Factoring P into products
    # of consecutive integers makes both polynomial sums telescope.
    product = t*(t+1)*(t+2)
    return (product*(3*u*(t-1) + 4*v) // 12,
            product*(t-1)*((4*t-3)*u + 5*v) // 20)


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    _, bias, c = left
    rate, offset, divisor = right
    scale = divisor // c
    origin = bias + 1
    start = origin - c
    u = yes[6]
    v = yes[3] - 3*u*origin
    if n == 1:
        trays, remainder = divmod(bias, c)
        if trays == offset // divisor:
            return 0
        return (remainder+1)*(remainder+2)*(u*remainder + v)

    # Number the fills in the order they begin to disagree after the
    # adjustment reverses. Fill t = first + step*j has a late mismatch
    # when drift*x >= gate + scale*j, an early one when drift*x is
    # strictly below gate + scale*j - divisor.
    adjustment = offset + 1 - origin*scale
    if adjustment > 0:
        # Late shortage at drift*x >= (A+t)*scale.
        first, step = 1, 1
        early = adjustment // scale
        drift = scale - rate
        gate = adjustment + scale
    else:
        # Late excess at drift*x > (A+c-t)*scale.
        # An early shortage at t=A requires x=0 and c dividing start-A.
        # Here 1 <= start-A <= 9 < c, so that endpoint never occurs.
        first, step = c, -1
        early = (-adjustment) // scale - 1
        drift = rate - scale
        gate = 1 - adjustment

    # At most four fills can disagree early. For each, the first index
    # is (t-start) % c and all subsequent occurrences are c positions apart.
    last = n - 1
    elapsed = drift*last
    t = c + 1 - first
    cutoff = gate - scale - 1
    cost = 0
    for _ in range(early):
        end = last if elapsed <= cutoff else cutoff // drift
        count = (end + c - (t-start) % c) // c
        cost += count*t*(t+1)*(u*(t-1) + v)
        t -= step
        cutoff -= scale

    if elapsed < gate:
        return cost

    # Only a prefix of the fill ordering has reached its late threshold.
    reached = (elapsed - gate) // scale + 1
    block = drift*c
    if reached <= 3:
        # Count backwards from the last occurrence of each of these fills.
        t = first
        for _ in range(reached):
            end = last - (last+start-t) % c
            count = (drift*end - gate) // block + 1
            cost += count*t*(t+1)*(u*(t-1) + v)
            t += step
            gate += scale
        return cost
    if reached > c:
        reached = c

    # Write start+last = c*Q + r. The first late occurrence has
    # h = ceil((gate+scale*j + drift*(start-t))/block).
    # The count is Q-h plus one when t <= r. Since scale-step*drift
    # is rate, Q-h is a single floor line in j, even if it equals -1.
    r = (last + start) % c
    intercept = drift*(last - r + first) - gate
    # Accumulate the partial tray and both moments of the fill scores.
    # In descending order j = (c-1) - (t-1).
    if step > 0:
        weight, moment = _pair(reached, u, v)
        edge = weight
        cost += weight if r >= reached else _prefix(r, u, v)
    else:
        weight, moment = _pair(c, u, v)
        edge = 0
        if reached < c:
            edge, below = _pair(c-reached, u, v)
            weight -= edge
            moment -= below
        moment = (c-1)*weight - moment
        if r > c-reached:
            cost += _prefix(r, u, v) - edge

    # Remove the nearest integral slope from Q-h. Reflect any negative
    # remainder using -floor(s/d) = floor((d-1-s)/d).
    slope, rem = divmod(-rate, block)
    base, phase = divmod(intercept, block)
    direction = step
    if rem+rem > block:
        slope += 1
        rem = block - rem
        phase = block - 1 - phase
        direction = -step
    cost += base*weight + slope*moment
    height = (rem*(reached-1) + phase) // block
    if not height:
        return cost

    # Each residual level adds the suffix of fills from the first j
    # reaching it. For level i+1 that index is L=ceil(((i+1)*block-phase)/rem).
    # The suffix costs prefix(reached)-prefix(L) in ascending order and
    # prefix(c-L)-prefix(c-reached) in descending order.
    if step > 0:
        a, b = block, block - phase + rem - 1
    else:
        a, b = -block, c*rem - block + phase
    if height <= 3:
        excluded = _prefix(b//rem, u, v)
        if height >= 2:
            excluded += _prefix((b+a)//rem, u, v)
        if height == 3:
            excluded += _prefix((b+2*a)//rem, u, v)
    else:
        # Only here is a callback needed. Since 2*rem <= block,
        # its length is at most reached//2 <= c//2 <= 9.
        # Expand 12*prefix as a univariate quartic in L or c-L.
        coefficients = (0, 0, 8*v-6*u, 0, 0, 12*v-3*u, 0, 0, 0,
                        6*u+4*v, 0, 0, 0, 0, 3*u)
        excluded = fourth(height, a, b, rem, coefficients, cubic) // 12
    return cost + direction*(height*edge - excluded)
