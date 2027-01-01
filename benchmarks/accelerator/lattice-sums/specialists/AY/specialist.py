"""Count the stage samples by summing two moving sets of columns together.

Write w=-y, m=-z. Both advance at the same rate, with w-m either 0 or 1.
Let V(x,k) be the base charge at width k and F(x,k) the finer charge.
As w reaches k, the cost rises by F(x,k)-V(x,k-1). As m reaches k,
it falls by F(x,k)-V(x,k). These increments telescope since V(x,0)=0.

Charge every frame at the final widths first. Each new level k requires
undoing its increment for the prefix before the crossing. Both families of
prefix lengths have slope divisor/speed and both increment polynomials
have the same cubic terms. A single sequence of Euclidean reductions
transports those terms for both families, with separate lower coefficients.
Every swap at least halves the divisor. Work takes O(log(speed+1))
integer operations and at most two records survive any step.
"""


def solve(n, left, rel, right, yes, no, total):
    if not n:
        return 0
    base = no[8]
    height = -no[4] // base
    depth = no[5] // base - height
    fine, edge = yes[8], yes[1] // height
    speed, b, divisor = left
    speed = -speed
    # -floor(v/divisor) = (divisor-1-v)//divisor even on a grid line.
    start, frac = divmod(divisor-1-b, divisor)
    lead = right[1]-b
    if n <= 16:
        # The lead spans less than one cell, as does a single step.
        ans = 0
        for x in range(n):
            rate = fine*start+edge if frac < lead else base*start
            ans += rate*(height+start)*(depth+x+start)
            frac += speed
            if frac >= divisor:
                start += 1
                frac -= divisor
        return ans

    steps, last = divmod((n-1)*speed+frac, divisor)
    w = start + steps
    m = w - (last < lead)
    ref = start
    phase = frac-lead
    if phase < 0:
        ref -= 1
        phase += divisor
    rate = fine*w+edge if w > m else base*w
    ans = 6*n*(2*(depth+w)+n-1)*(height+w)*rate  # scaled by 12

    # For k = first + x the increment at original frame j is
    # R(x,j) = A+Bx+Cx²+Kx³ + j*(D+Ex+Fx²) + j²*(G+Ix) + Jj³.
    # The first family includes the quadratic V(k)-V(k-1). The first
    # frame reaching k satisfies speed*j + offset >= divisor*(x+1).
    # At least four levels are crossed because n >= 17 and each frame
    # advances the edge by at least a quarter cell.
    gain = fine-base
    K, F, I, J = gain, gain, 0, 0
    rows = []
    for length, first, offset, sign, add in (
            (w-start, start+1, frac, -1, base), (m-ref, ref+1, phase, 1, 0)):
        width = height+first
        spread = depth+first
        D = (edge+gain*first)*width + add*(width+first-1)
        E = edge + gain*(width+first) + 2*add
        A = D*spread + add*(first-1)*(width-1)
        B = D + E*spread + add*(width+first-2)
        C = E + gain*spread + add
        rows.append((length, divisor-offset+speed-1, sign, A, B, C, D, E, 0))

    # Each record sums R(x,j) for x in range(length), 0 <= j < (a*x+b)//d.
    # Choose the nearer integral slope u. The residual height increases
    # from zero to h, with its sign determined by the reflection.
    a, d = divisor, speed
    while rows:
        u, a = divmod(a, d)
        reverse = 2*a > d
        if reverse:
            u += 1
            a = d-a

        # Cubic terms after substituting j <- j+u*x. Translation by a
        # constant cannot change these terms. P and Q apply to the top sum.
        uj = u*J
        i = I+3*uj
        cross = I+i
        f = F+u*cross
        k = K+u*(F+u*(I+uj))
        P = 6*F+u*(3*I+i)
        Q = 12*K+u*P
        next_K, next_I = (-J, -f) if reverse else (J, f)
        following = []
        for length, b, sign, A, B, C, D, E, G in rows:
            v, b = divmod(b, d)
            if reverse:
                b = d-1-b
            h = (a*(length-1)+b)//d
            r = v-h if reverse else v+h
            # Charge the affine edge Y=u*x+r. Summing 12 R over j < Y
            # gives Y*(12 R0 + (Y-1)*(6 R1+(4Y-2) R2+3Y(Y-1) J)),
            # with R0,R1,R2 the coefficients of j^0,j^1,j^2. For Y < 0
            # this primitive is the negative sum from Y through -1.
            t = length*(length-1)//2
            s = t*(2*length-1)//3
            cubes = t*t
            ug = u*G
            z = 2*r-1
            prev = r-1
            g = 6*D + 2*z*G + (3*r*prev)*J
            e = 6*E + z*cross + 4*ug
            ans += sign*((12*A+prev*g)*(r*length+u*t)
                         + (12*B+u*g+prev*e)*(r*t+u*s)
                         + (12*C+u*e+prev*P)*(r*s+u*cubes)
                         + Q*(r*cubes+u*(s*(6*t-1)//5)))
            if not h:
                continue

            # At residual level z, correct j=u*x+v+z by subtraction,
            # or j=u*x+v-1-z by addition when reflected. Only the first
            # (d*z+d-b+a-1)//a columns need that correction. Swap axes.
            shift = v-1 if reverse else v
            c = C+u*(E+ug)
            e = E+2*ug
            p = B+u*D
            if shift:
                si, sj = shift*i, shift*J
                c += shift*f
                p += shift*(e+si)
                A += shift*(D+shift*(G+sj))
                D += shift*(2*G+3*sj)
                e += 2*si
                G += 3*sj
            offset = d-b+a-1
            if reverse:
                D, e = -D, -e
            else:
                sign = -sign
            if h <= 2:
                # The remaining rows have z=0 and possibly z=1.
                size = offset//a
                t = size*(size-1)//2
                tail = size*A+t*p+(t*(2*size-1)//3)*c+t*t*k
                if h == 2:
                    size = (offset+d)//a
                    t = size*(size-1)//2
                    tail += (size*(A+D+G+next_K) + t*(p+e+i) +
                             (t*(2*size-1)//3)*(c+next_I) + t*t*k)
                ans += 12*sign*tail
                continue
            following.append((h, offset, sign, A, D, G, p, e, c))
        rows = following
        K, F, I, J = next_K, i, next_I, k
        a, d = d, a  # Every live denominator is at most half the last one.
    return ans//12
