"""Two pairs of charges preserved by reversing the position order."""


def _short():
    # y < z exactly at x = 1 + 3j, j = 0..7. There y = j-4 and
    # (x-3y)^3 is always 13^3. The sum of y over all positions is -8
    # by pairing opposite numerators from -11 through 11. The selected
    # eight y values sum to -4, leaving -4 outside the selected set.
    cube = (0, 0, 0, 0, 0, 0, 1, -9, 27, -27)
    linear = (0, 0, 1, 0, 0, 0, 0, 0, 0, 0)
    answer = 8*13**3 - 4
    forward = ("Eight cube charges", 23, (1, -11, 3), "<", (1, -10, 3),
               cube, linear, answer)

    # Substitute 22-x in both lines and expand (22-x-3y)^3. Swapping
    # the branches compensates for complementing the comparison.
    k = 22
    moved = (k**3, -3*k*k, -9*k*k, 3*k, 18*k, 27*k, -1, -9, -27, -27)
    backward = ("Cubes in reverse", 23, (-1, 11, 3), ">=", (-1, 12, 3),
                linear, moved, answer)
    return forward, backward


def _long(h, d):
    # Assume 1 < h < d. Every y from -h through h-1 occurs d times,
    # giving a baseline of -h*d. Negative numerators cannot give y > z.
    # For y = k >= 0 the numerator is k*d+j with 0 <= j < d.
    # It falls short of k*(d+1) exactly for j < k. Those k positions
    # each add k^3, so the correction sums fourth powers through h-1.
    half = h*d
    n = 2*half
    correction = (h-1)*h*(2*h-1)*(3*h*(h-1)-1) // 30
    answer = correction - half
    yes = (0, 0, 1, 0, 0, 0, 0, 0, 0, 1)
    no = (0, 0, 1, 0, 0, 0, 0, 0, 0, 0)
    forward = ("Drifting positive hits", n, (1, -half, d), ">",
               (1, -half, d+1), yes, no, answer)

    # Reverse positions and negate both rounded values. At n-1-x
    # the numerator is half-1-x. Negating floor(t/m) gives exactly
    # floor((m-1-t)/m), including multiples of m. Hence the two new
    # offsets differ by one. Reverse the relation and both odd charges.
    backward = ("Reflected negative hits", n, (1, d-half, d), "<",
                (1, d+1-half, d+1), tuple(-v for v in yes),
                tuple(-v for v in no), answer)
    return forward, backward


def cases():
    return _short() + _long(5_000_000, 100_000_000)
