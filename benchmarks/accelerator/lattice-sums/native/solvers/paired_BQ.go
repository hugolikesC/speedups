package main

import "math/big"

type polyBQ [15]int64

func floorBQ(a, d int64) int64 {
	if a < 0 {
		return -1 - ((-1 - a) / d)
	}
	return a / d
}

// Normalize to an integral line if the remainder never wraps or
// wraps at every step. Otherwise remove a common divisor of A and D.
// Dropping the fixed fractional part tightens the comparison bounds.
func normalizeBQ(l Line, n int64) Line {
	if l.D == 1 {
		return l
	}
	a, b := floorBQ(l.A, l.D), floorBQ(l.B, l.D)
	r, s := l.A-a*l.D, l.B-b*l.D
	if r <= (l.D-1-s)/(n-1) {
		return Line{a, b, 1}
	}
	if l.D-r <= s/(n-1) {
		return Line{a + 1, b, 1}
	}
	g, h := l.D, r
	for h != 0 {
		g, h = h, g%h
	}
	if g > 1 {
		return Line{l.A / g, floorBQ(l.B, g), l.D / g}
	}
	return l
}

func offsetBQ(l Line, x int64) *big.Int {
	b := big.NewInt(l.B)
	if x != 0 {
		b.Add(b, new(big.Int).Mul(big.NewInt(l.A), big.NewInt(x)))
	}
	return b
}

func levelBQ(l Line, x int64) *big.Int {
	v := offsetBQ(l, x)
	return v.Div(v, big.NewInt(l.D))
}

// Horner evaluation also covers the two unmatched quartic endpoints.
func pointBQ(x int64, y *big.Int, c polyBQ) *big.Int {
	X := big.NewInt(x)
	z := new(big.Int)
	var row, t big.Int
	for j := 4; j >= 0; j-- {
		row.SetInt64(0)
		for d := 4; d >= j; d-- {
			row.Mul(&row, X)
			row.Add(&row, t.SetInt64(c[d*(d+1)/2+j]))
		}
		z.Add(z.Mul(z, y), &row)
	}
	return z
}

// If y is affine, use the midpoint plus the exact second moment.
// X,Y are twice the midpoint. Odd centered terms cancel and the
// variance of x is (n²-1)/12. The common scale is 24.
func affineBQ(lo, n int64, l Line, c polyBQ) *big.Int {
	X, A := big.NewInt(2*lo+n-1), big.NewInt(l.A)
	Y := new(big.Int).Mul(X, A)
	Y.Add(Y, big.NewInt(2*l.B))
	var u, v, t, tmp big.Int
	linearBQ := func(dst *big.Int, k, a, b int64) {
		dst.SetInt64(k)
		if a != 0 {
			dst.Add(dst, tmp.Mul(tmp.SetInt64(a), X))
		}
		if b != 0 {
			dst.Add(dst, tmp.Mul(tmp.SetInt64(b), Y))
		}
	}
	z := new(big.Int)
	linearBQ(z, 24*c[0], 12*c[1], 12*c[2])
	linearBQ(&u, 6*c[3], 3*c[6], 3*c[7])
	z.Add(z, u.Mul(&u, t.Mul(X, X)))
	if Y.Sign() != 0 {
		linearBQ(&u, 6*c[5], 3*c[8], 3*c[9])
		u.Mul(&u, Y)
		u.Add(&u, t.Mul(t.SetInt64(6*c[4]), X))
		z.Add(z, u.Mul(&u, Y))
	}
	if n > 1 {
		linearBQ(&u, 2*c[3], 3*c[6], c[7])
		if l.A != 0 {
			linearBQ(&v, 2*c[5], c[8], 3*c[9])
			v.Mul(&v, A)
			linearBQ(&t, 2*c[4], 2*c[7], 2*c[8])
			v.Add(&v, &t)
			u.Add(&u, v.Mul(&v, A))
		}
		v.Mul(v.SetInt64(n-1), t.SetInt64(n+1))
		z.Add(z, u.Mul(&u, &v))
	}
	z.Mul(z, t.SetInt64(n))
	return z.Quo(z, t.SetInt64(24))
}

// A single call per nontrivial interval. Substitute x=lo+i by
// synthetic division, separately for each power of the rounded value.
// Only powers up to x³ occur, so all shifted coefficients fit 10^60.
func totalBQ(lo, hi int64, l Line, c polyBQ, fourth Quartic) *big.Int {
	n := hi - lo
	if n <= 0 || c == (polyBQ{}) {
		return new(big.Int)
	}
	if c[11]|c[12]|c[13]|c[14] == 0 {
		if c[2]|c[4]|c[5]|c[7]|c[8]|c[9] == 0 {
			if c[1]|c[3]|c[6] == 0 {
				return new(big.Int).Mul(big.NewInt(n), big.NewInt(c[0]))
			}
			l = Line{D: 1}
		}
		if l.D == 1 {
			return affineBQ(lo, n, l, c)
		}
	}
	if n == 1 {
		return pointBQ(lo, levelBQ(l, lo), c)
	}
	var values [15]big.Int
	var w [15]*big.Int
	for i, v := range c {
		w[i] = values[i].SetInt64(v)
	}
	if lo != 0 {
		x := big.NewInt(lo)
		var t big.Int
		for start := 3; start >= 0; start-- {
			for d := start; d < 4; d++ {
				for j := 0; j <= start; j++ {
					i := d*(d+1)/2 + j
					if w[i+d+1].Sign() != 0 {
						w[i].Add(w[i], t.Mul(x, w[i+d+1]))
					}
				}
			}
		}
	}
	return new(big.Int).Set(fourth(n, l.A, offsetBQ(l, lo), l.D, w))
}

// Throughout one strip, z is either y or y+s, with s=±1. Choose
// F so F(x,y+s)-F(x,y)=12*(apart-tie)(x,y). Then the two summands
// are 12*tie(x,y)-F(x,y) and F(x,z), also for negative floors.
func stripBQ(lo, hi int64, l, r Line, s int64, tie, apart polyBQ, fourth Quartic) *big.Int {
	if hi-lo == 1 {
		y := levelBQ(l, lo)
		if y.Cmp(levelBQ(r, lo)) != 0 {
			tie = apart
		}
		return pointBQ(lo, y, tie)
	}
	a := apart
	for i, v := range tie {
		a[i] -= v
	}
	f := polyBQ{
		2: s*(12*a[0]+2*a[5]) - 6*a[2], 4: s*(12*a[1]+2*a[8]) - 6*a[4],
		5: s*(6*a[2]+3*a[9]) - 6*a[5], 7: 12*s*a[3] - 6*a[7],
		8: 6 * (s*a[4] - a[8]), 9: 4*s*a[5] - 6*a[9],
		11: 12 * s * a[6], 12: 6 * s * a[7], 13: 4 * s * a[8], 14: 3 * s * a[9],
	}
	for i, v := range tie {
		tie[i] = 12 * v
	}
	var z *big.Int
	if l.D == r.D && l.A == r.A && (r.B-l.B == l.A || l.B-r.B == l.A) {
		// Reindex a lead or lag of one step. Add F(x-k,y) to
		// the left polynomial, leaving just two boundary terms.
		k, first := int64(1), lo-1
		if r.B-l.B != l.A {
			k, first = -1, lo
		}
		// F(x-k,y)-F(x,y) is cubic since k is constant.
		tie[2] += f[7] - k*(f[4]+f[11])
		tie[4] += 3*f[11] - 2*k*f[7]
		tie[5] += f[12] - k*f[8]
		tie[7] -= 3 * k * f[11]
		tie[8] -= 2 * k * f[12]
		tie[9] -= k * f[13]
		last := first + (hi - lo)
		u, v := pointBQ(first, levelBQ(r, first), f), pointBQ(last, levelBQ(r, last), f)
		if k < 0 {
			u, v = v, u
		}
		z = v.Sub(v, u)
	} else {
		for i, v := range f {
			tie[i] -= v
		}
		z = totalBQ(lo, hi, r, f, fourth)
	}
	z.Add(z, totalBQ(lo, hi, l, tie, fourth))
	return z.Quo(z, big.NewInt(12))
}

// At most two ambiguous strips and one shared outside sum need five calls.
func pairedBQ(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	// The three costs are indexed by the sign of z-y.
	var a, b polyBQ
	copy(a[:], yes[:])
	copy(b[:], no[:])
	low, tie, high := b, b, b
	if relation == ">" || relation == ">=" || relation == "!=" {
		low = a
	}
	if relation == "==" || relation == "<=" || relation == ">=" {
		tie = a
	}
	if relation == "<" || relation == "<=" || relation == "!=" {
		high = a
	}
	if n <= 12 {
		// Here |A*x+B|<=12*10^15. Below the y cutoff each cubic
		// has magnitude at most 10*10^6*2048³, so twelve fit in int64.
		var small int64
		sum := new(big.Int)
		var t big.Int
		for x := int64(0); x < n; x++ {
			y := floorBQ(left.A*x+left.B, left.D)
			z := floorBQ(right.A*x+right.B, right.D)
			c := tie
			if z < y {
				c = low
			} else if z > y {
				c = high
			}
			if y >= -2048 && y <= 2048 {
				small += c[0] + x*(c[1]+x*(c[3]+x*c[6])) + y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
			} else {
				sum.Add(sum, pointBQ(x, t.SetInt64(y), c))
			}
		}
		return sum.Add(sum, t.SetInt64(small))
	}
	l := normalizeBQ(left, n)
	if yes == no {
		return totalBQ(0, n, l, a, fourth)
	}
	r := normalizeBQ(right, n)
	if l == r {
		return totalBQ(0, n, l, tie, fourth)
	}

	// D=left denominator, R=right denominator. The scaled gap in
	// real values is D*R*(z-y)+D*rightRemainder-R*leftRemainder.
	// Cancel the denominator when equal. Orient the gap to increase.
	neg, pos := l.D, r.D
	var step, base, size, tmp big.Int
	var slope, origin, unit int64
	if neg == pos {
		slope, origin, unit = r.A-l.A, r.B-l.B, neg
		neg, pos = 1, 1
	} else if max(neg, pos) <= 2048 {
		// Cross products sum to at most 4096*10^15. Thresholds
		// add at most 2048²+2048 in this branch.
		slope, origin, unit = r.A*neg-l.A*pos, r.B*neg-l.B*pos, neg*pos
	} else {
		d, h := big.NewInt(neg), big.NewInt(pos)
		size.Mul(d, h)
		step.Mul(step.SetInt64(r.A), d)
		step.Sub(&step, tmp.Mul(tmp.SetInt64(l.A), h))
		base.Mul(base.SetInt64(r.B), d)
		base.Sub(&base, tmp.Mul(tmp.SetInt64(l.B), h))
	}
	dir := int64(1)
	if slope < 0 || step.Sign() < 0 {
		dir = -1
		slope, origin = -slope, -origin
		step.Neg(&step)
		base.Neg(&base)
		neg, pos = pos, neg
		low, high = high, low
	}
	var last, threshold big.Int
	if unit == 0 {
		last.Mul(&step, tmp.SetInt64(n-1))
		last.Add(&last, &base)
	}
	// First index where the oriented gap reaches k*size+offset.
	crossBQ := func(k, offset int64) int64 {
		if unit != 0 {
			diff := k*unit + offset - origin
			if diff <= 0 {
				return 0
			}
			if slope == 0 {
				return n
			}
			return min(n, 1+(diff-1)/slope)
		}
		threshold.Mul(&size, tmp.SetInt64(k))
		threshold.Add(&threshold, tmp.SetInt64(offset))
		if threshold.Cmp(&base) <= 0 {
			return 0
		}
		if threshold.Cmp(&last) > 0 {
			return n
		}
		threshold.Sub(&threshold, &base)
		threshold.Sub(&threshold, tmp.SetInt64(1))
		return 1 + threshold.Quo(&threshold, &step).Int64()
	}

	// Ties require pos-size <= gap <= size-neg. Unequal floors
	// require gap <= -neg or >= pos. Merge a whole side with ties
	// when it uses the same cost, removing one ambiguous strip.
	lower, upper := int64(-1), int64(1)
	if low == tie {
		lower = 0
	} else if high == tie {
		upper = 0
	}
	lo, hi := crossBQ(lower, pos), crossBQ(upper, 1-neg)
	if lo == n {
		return totalBQ(0, n, l, low, fourth)
	}
	if hi == 0 {
		return totalBQ(0, n, l, high, fourth)
	}
	var sum *big.Int
	if low == high && (lo != 0 || hi != n) {
		// Equality and inequality share one baseline for both tails.
		sum = totalBQ(0, n, l, low, fourth)
		for i, v := range low {
			tie[i] -= v
		}
		low, high = polyBQ{}, polyBQ{}
	} else {
		sum = totalBQ(0, lo, l, low, fourth)
		sum.Add(sum, totalBQ(hi, n, l, high, fourth))
	}
	if hi == lo {
		return sum
	}
	below := lower < 0 && (upper == 0 || crossBQ(0, 1-neg) > lo)
	above := upper > 0 && (lower == 0 || crossBQ(0, pos) < hi)
	if !below && !above {
		return sum.Add(sum, totalBQ(lo, hi, l, tie, fourth))
	}
	cut := lo
	if below {
		cut = hi
		if above {
			cut = crossBQ(0, 0)
		}
		sum.Add(sum, stripBQ(lo, cut, l, r, -dir, tie, low, fourth))
	}
	if above {
		sum.Add(sum, stripBQ(cut, hi, l, r, dir, tie, high, fourth))
	}
	return sum
}
