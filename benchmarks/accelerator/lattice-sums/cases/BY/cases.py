"""Integer slopes, cubic charges and exact comparisons near the input limits.

The large constructions also work at smaller even lengths n >= 8.
Write T(n) = n*(n+1)/2. The sum of cubes from 1 through n is T(n)^2.
"""


def _symmetric():
    # y runs from -8 steps through +8 steps. Both branches charge |y|^3,
    # and the nonnegative branch adds one even at the central zero.
    step = 10**14
    yes = (1, 0, 0, 0, 0, 0, 0, 0, 0, 1)
    no = (0, 0, 0, 0, 0, 0, 0, 0, 0, -1)
    answer = 2 * step**3 * (8*9//2)**2 + 9
    return ("Signed mirror", 17, (step, -8*step, 1), ">=", (0, 0, 1),
            yes, no, answer)


def _last(n):
    # y-z = n-1-x, so only the final sample ties. The cubic is
    # w*(x+y)^3 = w*n^3*(x+1)^3. On the tie replace it by one minus
    # itself. At the final sample y=n^2-n+1 and x+y=n^2.
    w = 333333
    yes = (0, 0, 0, 0, 0, 0, w, 3*w, 3*w, w)
    no = (1, 0, 0, 0, 0, 0, -w, -3*w, -3*w, -w)
    answer = w * n**3 * ((n*(n+1)//2)**2 - 2*n**3) + 1
    return ("Last position tie", n, (n-1, n, 1), "!=", (n, 1, 1),
            yes, no, answer)


def _cancel(n):
    # With h=n/2, y=-h*(2*x+1) and y-z=h-x. The first half uses
    # 15*y^3 and the rest uses -y^3, including x=h. Subtracting the
    # even cubes from T(2*k)^2 gives the first k odd cubes' sum
    # H(k)=k^2*(2*k^2-1). The total h^3*(H(n)-16*H(h)) loses its
    # entire leading term, leaving just 3*h^3*n^2.
    h = n // 2
    yes = (0, 0, 0, 0, 0, 0, 0, 0, 0, 15)
    no = (0, 0, 0, 0, 0, 0, 0, 0, 0, -1)
    return ("Opposing cubic totals", n, (-n, -h, 1), ">", (1-n, -n, 1),
            yes, no, 3*h**3*n**2)


def _pair(n):
    # z=h*(x-1) is integral. Subtracting it inside the left floor gives
    # y-z=floor((n-4-x)/2), zero precisely at x=n-5 and x=n-4.
    # The next numerator is -1 and its floor quotient is already -1.
    # Replace the two (x+1)^3 charges by a million times z^3.
    h = n // 2
    yes = (0, 0, 0, 0, 0, 0, 0, 0, 0, 10**6)
    no = (1, 3, 0, 3, 0, 0, 1, 0, 0, 0)
    answer = (n*(n+1)//2)**2 - (n-4)**3 - (n-3)**3
    answer += 10**6 * h**3 * ((n-6)**3 + (n-5)**3)
    return ("Two adjacent ties", n, (n-1, -4, 2), "==", (h, -h, 1),
            yes, no, answer)


def cases():
    return (_symmetric(), _last(10**15), _cancel(10**15-2), _pair(10**15-22))
