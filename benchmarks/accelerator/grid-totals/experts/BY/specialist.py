"""Second moment about the registration line of a twelve-facet print.

Use w=x-y as the outer coordinate. Two diagonal inequalities give its
range directly. Along each slice the ink is linear in y and its squared
distance factor w² is fixed. Integrate the two boundaries separately,
reflecting (x,y) to (-x,-y) for the lower one. The middle facet on
each side needs only a parity split. Removing an integer slope from
each of the other four leaves +/-q/(p+/-q). Opposite facets share
a Euclidean descent, with at most 20 reductions for this generator.
"""


def _shape(lo, hi, flat0, flat1, diag, steep0, steep1, p, q):
    """Split the upper boundary for a short side of at least 32.

    Why the ordering is fixed, including the generator's rounding
    ---------------------------------------------------------------
    Subtract the center and divide distances by the short side. Set
    R=radius/1000, t=q/p, h=sqrt(1+t²). Then .34 <= R <= .41,
    .238 < t < .296 and 1 < h < 1.043. Each diagonal bound D is in
    [1.414*(R-.006)-1/32, 1.415*(R+.006)]. A slanted bound F divided
    further by p differs from hR by less than .00626, since the last
    rounding costs less than 1/(32*p).

    The outer crossings differ from +/-hR by at most .00626/t < .027.
    The inner ones have magnitudes (2F-(1+t)D)/(1-t), between .04
    and R-.07 by these bounds. Each endpoint D exceeds hR+.027.
    At either endpoint the slice width is (F1+F2-(1+t)D)/(1-t)>0.
    Convexity then ensures real slices throughout. Subtracting the
    integer prefixes handles any empty integer slice automatically.
    """
    # In order, the y slopes are q/(p-q), -q/(p+q), -1/2,
    # -p/(p+q), -p/(p-q). Put integral ties on the left edge.
    small, large, prod = p-q, p+q, 2*p*q
    i = (small*flat1-large*flat0)//prod
    j = (large*diag-2*flat1)//small
    k = (2*steep0-large*diag)//small
    last = (large*steep1-small*steep0)//prod
    return ((lo,i,flat0), (i+1,j,flat1), (j+1,k,diag),
            (k+1,last,steep0), (last+1,hi,steep1))


def _straight(first, n, step, v, u, K, a, s):
    """960 times the sum of J = w² Y (K+2a*w+s*Y), 2Y=v+u*w."""
    # w=(x+step*z)/2 with z stepping by 2 from 1-n to n-1.
    # Mean z² = (n²-1)/3 and mean z⁴ = (n²-1)(3n²-7)/15.
    # m2,m3,m4 are 240 times the means of w²,w³,w⁴.
    x = 2*first+step*(n-1)
    xx, spread = x*x, step*step*(n*n-1)
    m2, m3 = 20*(3*xx+spread), 30*x*(xx+spread)
    r, t = 2*K+s*v, 4*a+s*u
    val = v*(r*m2+t*m3)
    if u:
        m4 = 15*xx*(xx+2*spread)+spread*(3*spread-4*step*step)
        val += u*(r*m3+t*m4)
    return n*val


def _piece(segment, bias, d, q, sign, m, K, a, s):
    # Write Y=m*w+v+sign*floor((q*i+phase)/d), where w=lo+i.
    # Sum the cap at the final residual height. Level j+1 is missing
    # over i < floor((d*j+d-phase+q-1)/q), giving the inverse problem.
    lo, hi, offset = segment
    n = hi-lo+1
    v, phase = divmod(sign*q*lo+offset, d)
    v += bias
    if sign < 0:
        phase = d-1-phase
    h = (q*(n-1)+phase)//d
    cap = _straight(lo, n, 1, 2*(v+sign*h), 2*m, K, a, s)
    # On each missing strip use J(w,t+1)-J(w,t) =
    # w²*(K+2a*w+s*(2t+1)), where t=m*w+v+sign*j-(sign<0).
    C = K+s*(2*v+sign)+2*(a+m*s)*lo
    return cap, h, d-phase+q-1, C, lo


def _edge(n, r, u, B, C, E, F, t, z, w, g, uu, lead):
    # For length Y=u*j+r, center i at (Y-1)/2. The doubled factors
    # there are T+t*j, Z+z*j. Writing these as L,M, the sum times 24
    # is Y*(3*L*M² + (Y²-1)*E*(L*E+2*B*M)) by symmetry.
    T, Z = 2*C+B*(r-1), 2*F+E*(r-1)
    P, Q = 3*Z*Z, 6*Z*z
    G, rr, ru = E*(E*T+2*B*Z), r*r-1, 2*r*u
    c0 = T*P+rr*G
    c1 = T*Q+t*P+rr*g+ru*G
    c2 = T*w+t*Q+ru*g+uu*G
    s1 = n*(n-1)//2
    s2, s3 = s1*(2*n-1)//3, s1*s1
    s4 = s2*(6*s1-1)//5
    return (c0*(r*n+u*s1)+c1*(r*s1+u*s2)
            +c2*(r*s2+u*s3)+lead*(r*s3+u*s4))


def _strips(a, d, A, B, upper, lower):
    """24 times the difference of the two inverse strip sums.

    Each unit difference of J factors as (A*j+B*i+C)*(D*j+E*i+F)².
    The coefficients of j and i agree in both problems. Only the
    constants, line offsets and lengths need separate updates.
    """
    _, n, b, C, F = upper
    _, m, c, H, I = lower
    if not (n or m):
        return 0
    D, E = 0, 1
    sign, total = 1, 0
    while n > 2 or m > 2:
        u, rem = divmod(a, d)
        flip = 2*rem > d
        if flip:
            u, rem = u+1, d-rem
        t, z = 2*A+B*u, 2*D+E*u
        w, g, uu = 3*z*z, E*(E*t+2*B*z), u*u
        lead = t*w+uu*g
        if n:
            v, b = divmod(b, d)
            if flip:
                b = d-1-b
            h = (rem*(n-1)+b)//d
            r = v-h if flip else v+h
            total += sign*_edge(n, r, u, B, C, E, F, t, z, w, g, uu, lead)
            n, b = h, d-b+rem-1
            C, F = C+(v-flip)*B, F+(v-flip)*E
        if m:
            v, c = divmod(c, d)
            if flip:
                c = d-1-c
            h = (rem*(m-1)+c)//d
            r = v-h if flip else v+h
            total -= sign*_edge(m, r, u, B, H, E, I, t, z, w, g, uu, lead)
            m, c = h, d-c+rem-1
            H, I = H+(v-flip)*B, I+(v-flip)*E
        if not (n or m):
            return total
        # Substitute i=u*j+v+level or i=u*j+v-1-level, then swap
        # axes. The new divisor is at most half the old. The new
        # inner slopes A+u*B and D+u*E are already in t-A and z-D.
        if flip:
            A, B, D, E = -B, t-A, -E, z-D
        else:
            sign = -sign
            A, B, D, E = B, t-A, E, z-D
        a, d = d, rem
    for length, off, K, L, mult in ((n,b,C,F,sign),(m,c,H,I,-sign)):
        for j in range(length):
            v = (a*j+off)//d
            T, Z = 2*(A*j+K)+B*(v-1), 2*(D*j+L)+E*(v-1)
            total += mult*v*(3*T*Z*Z+(v*v-1)*E*(T*E+2*B*Z))
    return total


def solve(width, height, rules, c, cubic, fourth):
    """Exploit the fixed arrangement and ink coefficients of the motif."""
    side = min(width, height)
    if not side:
        return 0
    ((_,_,ne), (_,_,nw), (_,_,se), (_,_,sw),
     (p,q,sne), (_,_,snw), (_,_,sse), (_,_,ssw),
     (_,_,fne), (_,_,fnw), (_,_,fse), (_,_,fsw)) = rules
    base, a, b = c[3], c[6], c[9]
    s, K = a+b, 2*base-a-b
    # Axis excursions are below .435*side. Even with the allowed
    # center shift of side/32 the canvas cannot clip a lattice point.
    if side < 32:
        total = 0
        # Before the facet ordering is guaranteed, project just the
        # steep pairs. There are at most 27 possible columns (even
        # on a very wide canvas). Sum each row range in centered powers.
        first, last = -((snw+ssw)//(2*p)), (sne+sse)//(2*p)
        for x in range(first, last+1):
            px, qx = p*x, q*x
            hi = min(ne-x,nw+x,min(sne-px,snw+px)//q,min(fne-qx,fnw+qx)//p)
            lo = -min(se-x,sw+x,min(sse-px,ssw+px)//q,min(fse-qx,fsw+qx)//p)
            if lo <= hi:
                length, z = hi-lo+1, hi+lo-2*x
                spread = length*length-1
                total += length*(2*(base+s*x)*(3*z*z+spread)+3*b*z*(z*z+spread))
        return total//24

    # In (w,y) the ink is base+a*w+s*y. Twice its weighted sum for
    # 0 <= y < Y is J(w,Y)=w²*Y*(K+2a*w+s*Y), K=2*base-s.
    # At the upper edge Y=floor(top)+1. At the lower edge take
    # -J(w,-floor(bottom)) = -J(-w,floor(bottom)) with K negated.
    # The identity is polynomial, so signed endpoints are allowed.
    top = _shape(-nw, se, fnw, fne, ne, sne, sse, p, q)
    bottom = _shape(-se, nw, fse, fsw, sw, ssw, snw, p, q)
    total = 0
    for chain, bias, sig in ((top,1,1),(bottom,0,-1)):
        lo, hi, t = chain[2]
        for first in (lo,lo+1):
            v = t+2*bias-((t-first)&1)
            total += sig*_straight(first, (hi-first)//2+1, 2, v, -1, sig*K, a, s)

    for index, sign, m, d in ((0,1,0,p-q),(1,-1,0,p+q),(3,1,-1,p+q),(4,-1,-1,p-q)):
        upper = _piece(top[index], 1, d, q, sign, m, K, a, s)
        lower = _piece(bottom[index], 0, d, q, sign, m, -K, a, s)
        part = _strips(d, q, 2*sign*s, 2*(a+m*s), upper, lower)
        total += upper[0]-lower[0]-40*sign*part
    # _straight scales J by 960 and _strips by 24. J itself is doubled.
    return total//1920
