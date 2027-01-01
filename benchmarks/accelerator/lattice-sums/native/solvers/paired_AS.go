package main

import "math/big"

// Try the nearest integer slope. If the residual numerator stays in
// [0,D) through x=n-1, the floor is affine for this whole request.
// Test for a carry by division to avoid a potentially huge product.
func reduceAS(l Line, n int64) Line {
	if l.D == 1 {
		return l
	}
	m, r := l.A/l.D, l.A%l.D
	b, u := l.B/l.D, l.B%l.D
	if u < 0 {
		b--
		u += l.D
	}
	if r > l.D/2 {
		m++
		r -= l.D
	} else if r < -l.D/2 {
		m--
		r += l.D
	}
	if r == 0 ||
		(r > 0 && n-1 <= (l.D-1-u)/r) ||
		(r < 0 && n-1 <= u/(-r)) {
		return Line{m, b, 1}
	}
	// For g dividing A and D, the remainder of B modulo g cannot
	// carry across a multiple of D. Reduction tightens the gap bounds.
	g := l.D
	for r != 0 {
		g, r = r, g%r
	}
	if g < 0 {
		g = -g
	}
	if g == 1 {
		return l
	}
	b = l.B / g
	if l.B%g < 0 {
		b--
	}
	return Line{l.A / g, b, l.D / g}
}

func floorAS(y *big.Int, l Line, x int64) {
	y.Mul(big.NewInt(l.A), big.NewInt(x))
	y.Add(y, big.NewInt(l.B))
	y.Div(y, big.NewInt(l.D))
}

// Compare z to y with one division. The right numerator relative to r*y
// is negative below y, in [0,r) for a tie and at least r above y.
func orderAS(y *big.Int, left, right Line, x int64) int {
	floorAS(y, left, x)
	var q, v big.Int
	r := big.NewInt(right.D)
	q.Mul(big.NewInt(right.A), big.NewInt(x))
	q.Add(&q, big.NewInt(right.B))
	q.Sub(&q, v.Mul(y, r))
	if q.Sign() < 0 {
		return -1
	}
	if q.Cmp(r) >= 0 {
		return 1
	}
	return 0
}

func pointAS(out *big.Int, x int64, y *big.Int, c [10]int64) {
	var sum, row big.Int
	for j := 3; j >= 0; j-- {
		row.SetInt64(c[6+j])
		for k := 2; k >= j; k-- {
			row.Mul(&row, big.NewInt(x))
			row.Add(&row, big.NewInt(c[k*(k+1)/2+j]))
		}
		sum.Mul(&sum, y)
		sum.Add(&sum, &row)
	}
	out.Add(out, &sum)
}

// Only used for at most three positions, for example around a steep crossing.
func directAS(out *big.Int, lo, hi int64, left, right Line, below, tie, above [10]int64) {
	var y big.Int
	for x := lo; x < hi; x++ {
		switch orderAS(&y, left, right, x) {
		case -1:
			pointAS(out, x, &y, below)
		case 0:
			pointAS(out, x, &y, tie)
		case 1:
			pointAS(out, x, &y, above)
		}
	}
}

// At most one callback per polynomial. Translate x by lo using Horner
// shifts on each coefficient of t^j. The floor itself stays in the original
// coordinates. No x^4 term occurs, so at most three powers of lo enter.
func intervalAS(out *big.Int, lo, hi int64, l Line, c [15]int64, fourth Quartic) {
	if hi <= lo || c == [15]int64{} {
		return
	}
	if c == [15]int64{c[0]} {
		out.Add(out, new(big.Int).Mul(big.NewInt(hi-lo), big.NewInt(c[0])))
		return
	}
	var storage [15]big.Int
	var p [15]*big.Int
	for i, value := range c {
		p[i] = storage[i].SetInt64(value)
	}
	b := big.NewInt(l.B)
	if lo != 0 {
		var temp big.Int
		shift := big.NewInt(lo)
		b.Add(b, temp.Mul(shift, big.NewInt(l.A)))
		for j := 0; j < 4; j++ {
			for base := j; base < 4; base++ {
				for deg := 4; deg > base; deg-- {
					i := deg*(deg+1)/2 + j
					if p[i].Sign() != 0 {
						p[i-deg].Add(p[i-deg], temp.Mul(p[i], shift))
					}
				}
			}
		}
	}
	out.Add(out, fourth(hi-lo, l.A, b, l.D, p))
}

func fixedAS(out *big.Int, lo, hi int64, l Line, c [10]int64, fourth Quartic) {
	if lo >= hi || c == [10]int64{} {
		return
	}
	if hi-lo <= 3 && c != [10]int64{c[0]} {
		var y big.Int
		for x := lo; x < hi; x++ {
			floorAS(&y, l, x)
			pointAS(out, x, &y, c)
		}
		return
	}
	var p [15]int64
	copy(p[:], c[:])
	intervalAS(out, lo, hi, l, p, fourth)
}

// Here z is y or y-s. At each x construct F(t) with
// F(t) - F(t-s) = 12*(different(x,t)-tie(x,t)) for s in {1,-1}.
// These are the discrete primitives of 1,t,t^2,t^3, with the powers
// of x carried along. Thus 12*tie(x,y)+F(y)-F(z) covers both cases.
// All unshifted coefficients fit easily within 10^8.
func bandAS(out *big.Int, lo, hi, s int64, left, right Line, different, tie [10]int64, fourth Quartic) {
	if lo >= hi {
		return
	}
	if hi-lo <= 3 {
		directAS(out, lo, hi, left, right, different, tie, different)
		return
	}
	var w [10]int64
	for i := range w {
		w[i] = s * (different[i] - tie[i])
	}
	f := [15]int64{
		2:  12*w[0] + 6*s*w[2] + 2*w[5],
		4:  12*w[1] + 6*s*w[4] + 2*w[8],
		5:  6*w[2] + 6*s*w[5] + 3*w[9],
		7:  12*w[3] + 6*s*w[7],
		8:  6*w[4] + 6*s*w[8],
		9:  4*w[5] + 6*s*w[9],
		11: 12 * w[6], 12: 6 * w[7], 13: 4 * w[8], 14: 3 * w[9],
	}
	p := f
	for i, v := range tie {
		p[i] += 12 * v
	}
	for i := range f {
		f[i] = -f[i]
	}
	var subtotal big.Int
	intervalAS(&subtotal, lo, hi, left, p, fourth)
	intervalAS(&subtotal, lo, hi, right, f, fourth)
	out.Add(out, subtotal.Quo(&subtotal, big.NewInt(12)))
}

// pairedAS uses at most two uncertain intervals regardless of the number
// of times the actual rounded values meet. Let d,r be the denominators,
// U,V the real lines and T=dr(V-U). Integer remainders imply
//
//	r-dr <= T-dr(z-y) <= dr-d.
//
// A tie requires T in [r-dr,dr-d]. Within that band z<y is possible
// only up to -d and z>y only from r onwards. In either uncertain part
// the two floors can differ by at most one. Each long uncertain interval
// takes at most two callbacks. Combining matching tails and absorbing a
// central tie keeps the overall bound at five calls for equality and its
// complement, or four for an ordered comparison.
func pairedAS(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	out := new(big.Int)
	if n == 0 {
		return out
	}
	below, tie, above := no, no, no // Ordered by z relative to y.
	switch relation {
	case "<":
		above = yes
	case "<=":
		above, tie = yes, yes
	case "==":
		tie = yes
	case "!=":
		below, above = yes, yes
	case ">=":
		below, tie = yes, yes
	case ">":
		below = yes
	}
	if n <= 3 {
		directAS(out, 0, n, left, right, below, tie, above)
		return out
	}
	left, right = reduceAS(left, n), reduceAS(right, n)
	if yes == no || left == right {
		fixedAS(out, 0, n, left, tie, fourth)
		return out
	}
	// Parallel lines occupy just one band. Their offset difference
	// fits in int64 and needs no cross products or boundary search.
	if left.A == right.A && left.D == right.D {
		gap, side, sign := right.B-left.B, above, int64(-1)
		if gap < 0 {
			gap, side, sign = -gap, below, 1
		}
		if gap >= left.D || side == tie {
			fixedAS(out, 0, n, left, side, fourth)
		} else {
			bandAS(out, 0, n, sign, left, right, side, tie, fourth)
		}
		return out
	}

	d, r := big.NewInt(left.D), big.NewInt(right.D)
	var rise, start, last, unit, t big.Int
	rise.Mul(big.NewInt(right.A), d)
	rise.Sub(&rise, t.Mul(big.NewInt(left.A), r))
	start.Mul(big.NewInt(right.B), d)
	start.Sub(&start, t.Mul(big.NewInt(left.B), r))
	// Orient the gap to be nondecreasing, without changing which floor
	// supplies the polynomial argument. s restores the actual sign.
	s := int64(1)
	if rise.Sign() < 0 {
		rise.Neg(&rise)
		start.Neg(&start)
		below, above = above, below
		d, r = r, d
		s = -1
	}
	unit.Mul(d, r)
	last.Mul(&rise, big.NewInt(n-1))
	last.Add(&last, &start)
	one := big.NewInt(1)
	// First index with oriented gap >= bound. The endpoint checks
	// guarantee positive rise and an in-range quotient before conversion.
	cutAS := func(bound *big.Int) int64 {
		if start.Cmp(bound) >= 0 {
			return 0
		}
		if last.Cmp(bound) < 0 {
			return n
		}
		var q big.Int
		q.Sub(bound, &start)
		q.Sub(&q, one)
		return q.Quo(&q, &rise).Int64() + 1
	}
	// Only separate a side from the tie region if its charge differs.
	i, j, k, h := int64(0), int64(0), n, n
	if below != tie {
		i = cutAS(t.Sub(r, &unit))
		if i == n {
			fixedAS(out, 0, n, left, below, fourth)
			return out
		}
		j = cutAS(t.Sub(one, d))
	}
	if above != tie {
		h = cutAS(t.Sub(&unit, d).Add(&t, one))
		if h == 0 {
			fixedAS(out, 0, n, left, above, fourth)
			return out
		}
		k = cutAS(r)
	}

	// For a narrow equality window, one base sum plus a few corrections
	// avoids splitting a long unchanged polynomial into two calls.
	if below == above && h-i <= 3 {
		fixedAS(out, 0, n, left, below, fourth)
		for u := range tie {
			tie[u] -= below[u]
		}
		directAS(out, i, h, left, right, [10]int64{}, tie, [10]int64{})
		return out
	}
	// A lone uncertain point belongs to one of its known neighbours.
	var y big.Int
	if j-i == 1 {
		if orderAS(&y, left, right, i) == 0 {
			j = i
		} else {
			i = j
		}
	}
	if h-k == 1 {
		if orderAS(&y, left, right, k) == 0 {
			k = h
		} else {
			h = k
		}
	}
	if below == above {
		// Charge two long matching tails in one full sum. The middle
		// now only owes the difference when y and z coincide.
		if i > 3 && n-h > 3 && below != [10]int64{} {
			fixedAS(out, 0, n, left, below, fourth)
			for u := range tie {
				tie[u] -= below[u]
			}
			below, above = [10]int64{}, [10]int64{}
		}
		// A guaranteed tie satisfies either primitive. Absorb the
		// middle into an adjacent long band to avoid another call.
		if j-i > 3 {
			j = k
		} else if h-k > 3 {
			k = j
		}
	}
	fixedAS(out, 0, i, left, below, fourth)
	bandAS(out, i, j, s, left, right, below, tie, fourth)
	fixedAS(out, j, k, left, tie, fourth)
	bandAS(out, k, h, -s, left, right, above, tie, fourth)
	fixedAS(out, h, n, left, above, fourth)
	return out
}
