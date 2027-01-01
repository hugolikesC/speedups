"""Glaze area from a centred box minus two opposite pairs of corners.

Use X=2*x-(width-1) and Y=2*y-(height-1). With m the shorter side,
both |pX-qY| and |qX+pY| are bounded by 0.46*(p+q)*m. Inverting gives
|X|,|Y| <= 0.46*(p+q)²*m/(p²+q²) <= 0.92*m. Even the unclipped
intersection therefore contains no integer cells outside the chart.

The generator's rounded inequalities preserve central symmetry.
A tile and its opposite have combined area (K+X*Y)/2, where K is
the product of the doubled tile dimensions at the centre. In the
bounding box the X*Y terms cancel. Only the missing corners need
their mixed moments, computed with at most six residue classes each.
"""


def _corner(r, p, q, u, v):
    """For p*i+q*j <= r, i,j >= 0, return twice the count and
    twelve times the sum of (u-2*i)*(v-2*j).
    """
    if r < 0:
        return 0, 0
    # At column i there are t=1+floor((r-p*i)/q) rows. Summing over
    # those rows gives (u-2*i)*t*(V-t) with V=v+1.
    V = v+1
    if q == 1:
        # One arithmetic progression. The sum of its endpoint heights
        # is twice the mean. Use the centred formula derived below.
        last, rem = divmod(r, p)
        h = r+rem+2
        x = u-last
        z = p*last*(last+2)
        moment = 3*x*h*(2*V-h) + z*(2*(V-h)-p*x)
        return (last+1)*h, (last+1)*moment

    blocks, rem = divmod(r, p*q)
    cut = rem//p + 1
    count = moment = 0
    if not blocks:
        for i in range(cut):  # cut <= q <= 6
            t = (rem-p*i)//q + 1
            count += t
            moment += (u-2*i)*t*(V-t)
        return 2*count, 12*moment

    # For i=s+q*k in one class, centre k using z=2*k-(n-1).
    # Then u-2*i = x-2*s-q*z and V-2*t = delta+p*z. The odd
    # moments of z vanish and its mean square is (n²-1)/3. Expanding
    # 4*t*(V-t) = V²-(delta+p*z)² leaves the expression below.
    # Classes before cut have one extra column. Share the large
    # products across all classes of the same length.
    for n, first, end in ((blocks+1, 0, cut), (blocks, cut, q)):
        if first == end:
            continue
        x = u-q*(n-1)
        offset = V-2-p*(2*blocks-n+1)
        z2 = p*(n*n-1)
        base = 3*V*V-p*z2
        delta_sum = part = 0
        for s in range(first, end):
            delta = offset-2*((rem-p*s)//q)
            delta_sum += delta
            part += (x-2*s)*(base-3*delta*delta)
        count += n*((end-first)*V-delta_sum)
        moment += n*(part+2*q*z2*delta_sum)
    return count, moment


def solve(width, height, rules, c, cubic, fourth):
    """Sum the tile areas using only the two projections and base sizes."""
    if not width or not height:
        return 0
    (p, _, a), (_, _, b), (q, _, h), (_, _, low) = rules
    # The projected intervals are [-b,a] and [-low,h]. Rounding can
    # empty an interval on a one-cell-wide chart.
    R, F = a+b+1, h+low+1
    if R <= 0 or F <= 0:
        return 0
    K = (2*c[2]+width-1)*(2*c[1]+height-1)
    if p == q:
        # Both are 1. A pair (x-y,x+y) comes from an integer cell
        # precisely when its two entries have the same parity. If S,T
        # are the centred, doubled projections, X*Y=(T²-S²)/4.
        # For n terms (2*i-n+1)² the sum is n*(n²-1)/3. The alternating
        # sum is n²-1 for odd n and zero otherwise. Applying the parity
        # indicator to both sums accounts for the correction below.
        pairs = R*F
        delta = 0
        if R & F & 1:
            delta = -1 if (b-low) & 1 else 1
        return (12*K*(pairs+delta) + (pairs+3*delta)*(F*F-R*R))//96

    norm = p*p+q*q
    right = (p*a+q*h)//norm
    top = (p*h+q*b)//norm
    left = width-1-right
    # The centred coordinates at the upper right corner of the box.
    X, Y = right-left, 2*top-height+1
    if X < 0 or Y < 0:
        return 0
    box = (X+1)*(Y+1)

    # Within this box no point can violate two adjacent edges. Combining
    # two such strict violations would put x or y beyond a real extremum.
    # The upper left corner uses distances i from left and j from top.
    # The upper right uses i from top and j from right. Neither triangle
    # can extend beyond the opposite box sides, by the same extrema.
    r = q*top-p*left-b-1
    s = q*right+p*top-h-1
    if r < 0 and s < 0:
        return K*box//4
    if r == s and X == Y:
        # Four congruent corners cancel their mixed moments. In a full
        # block, (rem-p*i) mod q visits each residue once since gcd(p,q)=1.
        n, rem = divmod(r, p*q)
        twice = n*(n*p*q+2*rem+p+q+1)
        for i in range(rem//p + 1):
            twice += 2*((rem-p*i)//q+1)
        return K*(box-2*twice)//4

    # In the left pair X*Y has the negative of the local product.
    # In the right pair it has the same sign, with axes interchanged.
    left_count, left_xy = _corner(r, p, q, X, Y)
    right_count, right_xy = _corner(s, p, q, Y, X)
    return (6*K*(box-left_count-right_count) + left_xy-right_xy)//24
