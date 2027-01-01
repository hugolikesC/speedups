"""Clay ornaments, summed by the number y of large pieces.

For each y the admissible small counts x have a lower and an upper bound.
The active upper limits, in order, can only be assortment, available
stock of small pieces, time, then clay. The two resource slopes are
ordered because large/small >= 74/26 > 30/12 >= slow/quick. Each bound
therefore needs at most one sum, independently of the lower bounds.
"""


def _edge(lo, end, m, b, d, terms, fourth):
    """Sum the row prefix through x < floor((m*y+b)/d), lo <= y < end."""
    n = end - lo
    r, s, t, v, w, z, j = terms
    b += m*lo
    # Prefix as a polynomial in y and the exclusive endpoint k,
    # k*((r+s*y+t*y²)*y + k*(-j+v*y+w*y² + k*(z*y+j*k))).
    A = lo*(r + lo*(s + lo*t))
    E = lo*(v + lo*w) - j
    H = lo*z
    if n == 1:
        k = b//d
        return k*(A+k*(E+k*(H+k*j)))

    # Translate the row coordinate to zero once for this interval.
    B = r + lo*(2*s + 3*lo*t)
    C = s + 3*lo*t
    F = v + 2*lo*w
    if m % d:
        weights = (0, 0, A, 0, B, E, 0, C, F, H, 0, t, w, z, j)
        return fourth(n, m, b, d, weights)

    # For integral slopes substitute k = a*y+b and use ordinary moments.
    a, b = m//d, b//d
    s1 = n*(n-1)//2
    s2 = s1*(2*n-1)//3
    s3 = s1*s1
    if not a:
        return b*(n*(A+b*(E+b*(H+b*j))) + s1*(B+b*(F+b*z))
                  + s2*(C+b*w) + s3*t)
    s4 = s2*(6*s1-1)//5
    g, h = H+b*j, z+a*j
    e, f, k = E+b*g, F+b*h+a*g, w+a*h
    return ((n*b+a*s1)*(A+b*e) + (s1*b+a*s2)*(B+a*e+b*f)
            + (s2*b+a*s3)*(C+a*f+b*k) + (s3*b+a*s4)*(t+a*k))


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0
    stock, shift, order, lower, upper = rules
    small, large, grams = stock
    quick, slow, seconds = shift
    minimum = -order[2]
    low, high = lower[1], -upper[1]
    cap = width-1

    # Lower limits are minimum-y and (low*y-4)/4. Their larger ceiling
    # is always nonnegative since minimum >= 1 and low >= 2. Compare
    # both with each real upper bound to project onto the y axis.
    lo = max(minimum-cap, (4*minimum+high-1)//(high+4))
    last = min(height-1, 4*width//low,
               (seconds-quick*minimum)//(slow-quick),
               (grams-small*minimum)//(large-small),
               4*(seconds+quick)//(4*slow+low*quick),
               4*(grams+small)//(4*large+low*small))
    if last < lo:
        return 0
    end = last+1

    # Summing x(x+1)(2x+1) for x < k gives (k^4-k²)/2. The remaining
    # terms use sums of x, x² and 1. All divisions are exact because
    # both packing durations are multiples of six.
    j, big, w, e = c[1]//2, c[2], c[4]//2, c[7]//6
    terms = (big-w+e, 3*big-w, 2*big, w-3*e, w, 2*e, j)

    # Subtract the prefix before the first allowed x. A real interval
    # narrower than one can contain no integer, making the prefixes equal.
    split = 4*(minimum+1)//(4+low) + 1
    score = 0
    if lo < split:
        score -= _edge(lo, min(end, split), -1, minimum, 1, terms, fourth)
    if split < end:
        score -= _edge(max(lo, split), end, low, -1, 4, terms, fourth)

    # Add the prefix through the last allowed x. A segment ends just
    # after the final row where its line beats or ties every later line.
    stop = 1 + min(4*(cap-1)//high, 4*(seconds-quick)//(high*quick+4*slow),
                   4*(grams-small)//(high*small+4*large))
    if lo < stop:
        score += _edge(lo, min(stop, end), high, 8, 4, terms, fourth)
        if stop >= end:
            return score
        lo = stop

    stop = 1 + min((seconds-quick*cap)//slow, (grams-small*cap)//large)
    if lo < stop:
        score += _edge(lo, min(stop, end), 0, width, 1, terms, fourth)
        if stop >= end:
            return score
        lo = stop

    stop = (quick*grams-small*seconds)//(quick*large-small*slow) + 1
    if lo < stop:
        score += _edge(lo, min(stop, end), -slow, seconds+quick, quick, terms, fourth)
        if stop >= end:
            return score
        lo = stop
    return score + _edge(lo, end, -large, grams+small, small, terms, fourth)
