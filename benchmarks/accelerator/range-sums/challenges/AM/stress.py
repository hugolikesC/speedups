"""Eight exact cases at the combined polynomial degree and loop depth limit."""

from math import comb, factorial


def _product(*factors):
    result = factors[0]
    for factor in factors[1:]:
        result = ('*', result, factor)
    return result


def _power(term, exponent):
    return _product(*([term] * exponent))


def _scaled_rising(x):
    n = 10**15
    expr = _product(*(('+', x, j) for j in range(1, 10)))
    # Fourteen additional scalar leaves reach both structural limits.
    for j in range(14):
        expr = ('*', -1000000 if j == 0 else 1000000, expr)
    # The unscaled product is 9! times the number of nine-element subsets
    # of x+9 positions. The outer sum chooses one more final position.
    answer = -(1000000**14) * factorial(9) * comb(n + 9, 10)
    return 'scaled rising ninth', ((n,),), expr, answer


def _mirrored_strip(x, y):
    n = 10**12 + 39
    odd = _power(('-', y, ('*', 4, x)), 7)
    expr = ('-', ('*', ('+', ('*', 2, x), 1), odd), _power(x, 8))
    # Reflection y -> 8x-y cancels the odd part at fixed x. The residual
    # is -(8x+1)x^8. Use the factored eighth and ninth power sums below.
    u = n * (n - 1)
    p8 = u * (2*n - 1) * (5*u**3 - 10*u**2 + 9*u - 3) // 90
    p9 = u**2 * (2*u**3 - 5*u**2 + 6*u - 3) // 20
    return 'reflected strip', ((n,), (1, 8)), expr, -8*p9 - p8


def _ordered_gaps(x, y, z):
    n = 10**15 - 17
    lower = ('-', y, z)
    upper = ('-', x, y)
    expr = _product(z, ('-', z, 1), ('-', z, 2),
                    ('-', lower, 1), ('-', lower, 2),
                    ('-', upper, 1), ('-', upper, 2))
    # Choose ten ordered positions. The fourth, seventh and tenth are
    # z, y and x. Permute the other positions within their three gaps.
    answer = factorial(3) * factorial(2)**2 * comb(n, 10)
    return 'ordered gaps', ((n,), (0, 1), (0, 0, 1)), expr, answer


def _offset_sum(w):
    n = 10**13 + 5
    bounds = ((n,), (2, 0), (3, 0, 0), (0, 1, 8, 3))
    expr = _product(*(('+', w, j) for j in range(1, 7)))
    # Sum 6! C(w+6,6) first in w, then in the outer position. The
    # subtracted endpoint removes the offset preceding the outer range.
    answer = 0
    for a in (0, 8):
        for b in (0, 3, 6):
            answer += comb(n + a + b + 6, 8) - comb(a + b + 6, 8)
    return 'six offsets', bounds, expr, factorial(6) * answer


def _weak_chain(variables):
    n = 10**14 + 1
    bounds = ((n,), (1, 1), (1, 0, 1), (1, 0, 0, 1), (1, 0, 0, 0, 1))
    expr = _product(*(('+', v, 1) for v in variables))
    # The shifted weak chain visits each multiset of five numbers from
    # 1 through n once. Use the degree-five complete homogeneous symmetric
    # polynomial in terms of the positive power sums.
    u = n * (n + 1)
    p1 = u // 2
    p2 = u * (2*n + 1) // 6
    p3 = p1**2
    p4 = u * (2*n + 1) * (3*u - 1) // 30
    p5 = u**2 * (2*u - 1) // 12
    answer = (p1**5 + 10*p1**3*p2 + 15*p1*p2**2 + 20*p1**2*p3
              + 20*p2*p3 + 30*p1*p4 + 24*p5) // 120
    return 'weak chain product', bounds, expr, answer


def _independent_pairs(x, y, z, w):
    n = 10**12 + 7
    bounds = tuple((n,) + (0,)*i for i in range(4))
    expr = ('*', _power(('-', x, y), 2), _power(('-', z, w), 4))
    # Distance k > 0 occurs in 2(n-k) ordered pairs. The two independent
    # distance moments multiply because the pairs use disjoint coordinates.
    second = n**2 * (n**2 - 1) // 6
    fourth = n**2 * (n**2 - 1) * (2*n**2 - 3) // 30
    return 'independent distances', bounds, expr, second * fourth


def _open_endpoint(x, y, z, w, v):
    bounds = ((2,), (2, 0), (2, 0, 0), (2, 0, 0, 0), (0, 8, 8, 8, 8))
    weight = ('+', ('+', x, y), ('+', z, w))
    expr = _power(('-', v, ('*', 4, weight)), 5)
    # For s ones, the centered interval includes -4s and excludes 4s.
    # Opposite fifth powers cancel except for the unpaired left endpoint.
    answer = -sum(comb(4, s) * (4*s)**5 for s in range(5))
    return 'unpaired endpoint', bounds, expr, answer


def cases():
    variables = tuple(('var', i) for i in range(5))
    x, y, z, w, v = variables
    # The middle range opens only at x=1, and only for y=0. Every
    # reachable inner range is therefore empty even though its slope is 8.
    empty = ('empty after singleton', ((2,), (0, 1), (0, 0, 8)),
             _power(('-', 1000000, z), 7), 0)
    return (_scaled_rising(x), _mirrored_strip(x, y), _ordered_gaps(x, y, z),
            _offset_sum(w), _weak_chain(variables), _independent_pairs(x, y, z, w),
            _open_endpoint(x, y, z, w, v), empty)
