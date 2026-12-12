"""Grouped sums across two block periods, including partial final cycles.

See PERIODIC.md for the scalar Euclidean recurrence and its proof.
The public inputs are two positive block widths, a nonempty string pattern
and a nonempty integer pattern. Work is independent of the expanded length
when the number of pattern slots and both widths are fixed.
"""
from math import gcd
from itertools import accumulate


def ramps(n, a, m, c):
    """Sum max(a*i+c-m*j, 0) over 0 <= i < n and j >= 1.

    All four inputs are nonnegative integers, with m positive. At each
    iteration divide a and c by m, then transpose the residual staircase.
    """
    total = 0
    while n:
        q, r = divmod(a, m)
        t, z = divmod(c, m)
        if q or t:
            i1 = n*(n-1)//2
            i2 = i1*(2*n-1)//3
            # Twice the correction at i equals (q*i+t)*((a+r)*i+c+z-m).
            slope, shift = a+r, c+z-m
            total += (q*slope*i2 + (q*shift + t*slope)*i1 + t*shift*n)//2
        height, left = divmod(r*(n-1)+z, m)
        if not height:
            break
        # Reverse both axes, then exchange them. A positive height implies r>0.
        n, a, m, c = height, m, r, left+r
    return total


def _boundaries(n, width, labels, span, values):
    """Accumulate sums at every label boundary with Euclidean ramp sums."""
    period = width*len(labels)
    other = span*len(values)
    full, tail = divmod(n, period)
    partials = list(accumulate(values, initial=0))

    changes = [(other-j*span, values[j]-values[j-1])
               for j in range(1, len(values)) if values[j] != values[j-1]]

    def prefix(x):
        k, left = divmod(x, span)
        turns, j = divmod(k, len(values))
        return span*(turns*partials[-1]+partials[j]) + left*values[j]

    def at(boundary):
        # Sum metric prefixes at this boundary in each complete label cycle.
        # Initial value covers every position. Each later jump contributes
        # on the suffix of every metric period after that jump.
        total = values[0]*(full*boundary + period*(full*(full-1)//2))
        if changes:
            base = ramps(full, period, other, boundary)
            for shift, amount in changes:
                total += amount*(ramps(full, period, other, boundary+shift)-base)
        if tail:
            total += prefix(full*period+min(tail, boundary))
        return total

    out = {}
    first = last = at(0)
    for i, label in enumerate(labels):
        if i*width >= n:
            break
        if i+1 == len(labels) or (i+1)*width >= n:
            end = first+prefix(n)
        elif label == labels[i+1]:
            continue
        else:
            end = at((i+1)*width)
        out[label] = out.get(label, 0) + end-last
        last = end
    return out


def _sweep(n, width, labels, span, values):
    """Fold joint periods, then evaluate a metric prefix at each label change."""
    a, b = width*len(labels), span*len(values)
    g = gcd(a, b)
    whole, tail = divmod(n, a//g*b)
    partials = list(accumulate(values, initial=0))
    out = {}
    if whole and g == 1:
        # Every pair of residues occurs once in a joint cycle.
        subtotal = whole*width*span*partials[-1]
        for label in labels:
            out[label] = out.get(label, 0) + subtotal
        whole = 0
    for end, multiplier in ((a//g*b, whole), (tail, 1)):
        if not end or not multiplier:
            continue
        last = 0
        for i in range((end+width-1)//width):
            pos = min(end, (i+1)*width)
            k, left = divmod(pos, span)
            turns, j = divmod(k, len(values))
            total = span*(turns*partials[-1]+partials[j]) + left*values[j]
            label = labels[i % len(labels)]
            out[label] = out.get(label, 0) + multiplier*(total-last)
            last = total
    return out


def _validate(n, width, labels, span, values):
    if (type(n) is not int or n < 0 or type(width) is not int or width <= 0
            or type(span) is not int or span <= 0 or not labels or not values):
        raise ValueError('invalid lengths or empty pattern')
    if not all(type(label) is str for label in labels):
        raise TypeError('all labels must be strings')
    if not all(type(x) is int for x in values):
        raise TypeError('all measures must be integers')


def sweep(n, width, labels, span, values):
    """Reference using independent prefix sums and exact joint-cycle folding."""
    _validate(n, width, labels, span, values)
    return _sweep(n, width, labels, span, values)


def sum_periodic(n, width, labels, span, values):
    """Sum values[i//span % len(values)] grouped by labels[i//width % len(labels)].

    Return a dictionary in first-seen order, including labels summing to zero.
    The crossover affects runtime only. Both methods compute the same result.
    """
    _validate(n, width, labels, span, values)
    a, b = width*len(labels), span*len(values)
    g = gcd(a, b)
    joint = a//g*b
    whole, tail = divmod(n, joint)
    runs = (tail+width-1)//width
    if whole and g != 1:
        runs += joint//width
    scale = (len(labels)+1)*(len(values)+1)
    if runs <= 3*scale*(1+min(a, b).bit_length()):
        return _sweep(n, width, labels, span, values)
    return _boundaries(n, width, labels, span, values)
