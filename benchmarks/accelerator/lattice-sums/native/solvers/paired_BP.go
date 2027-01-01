package main

import "math/big"

// Raw coefficients use triangular order by total degree, then y exponent.
// Before translation even a scaled base minus a primitive fits in 52,000,000.
type polyBP [15]int64

// Removing the slope's common divisor also removes an irrelevant
// fractional part of the intercept. This makes parallel slopes identical.
func reduceBP(l Line, n int64) Line {
	g, r := l.D, l.A%l.D
	// If the residual stays in [0,D) for n ticks, the floor is affine.
	// Try both adjacent integer slopes without multiplying by n.
	if n > 1 && n <= l.D {
		a, b := (r+l.D)%l.D, (l.B%l.D+l.D)%l.D
		if l.D-a <= b/(n-1) {
			a -= l.D
		}
		if a <= (l.D-1-b)/(n-1) {
			return Line{(l.A - a) / l.D, (l.B - b) / l.D, 1}
		}
	}
	for r != 0 {
		g, r = r, g%r
	}
	g = max(g, -g)
	if l.B < 0 {
		l.B -= g - 1
	}
	return Line{l.A / g, l.B / g, l.D / g}
}

func offsetBP(l Line, x int64) *big.Int {
	var a, v big.Int
	b := new(big.Int).Mul(a.SetInt64(l.A), v.SetInt64(x))
	return b.Add(b, v.SetInt64(l.B))
}

func floorBP(l Line, x int64) *big.Int {
	b := offsetBP(l, x)
	return b.Div(b, big.NewInt(l.D))
}

func valueBP(w polyBP, x int64, y *big.Int) *big.Int {
	v := new(big.Int)
	var row, u, z big.Int
	u.SetInt64(x)
	for j := 4; j >= 0; j-- {
		row.SetInt64(0)
		for m := 4; m >= j; m-- {
			row.Add(row.Mul(&row, &u), z.SetInt64(w[m*(m+1)/2+j]))
		}
		v.Add(v.Mul(v, y), &row)
	}
	return v
}

func expandBP(w polyBP) (p [15]*big.Int) {
	var buf [15]big.Int
	for i, c := range w {
		p[i] = buf[i].SetInt64(c)
	}
	return
}

// Synthetic division along each row of constant untouched exponent
// translates x or y in-place on private, distinct coefficients.
func translateBP(p [15]*big.Int, h int64, vertical bool) {
	if h == 0 {
		return
	}
	var v, z big.Int
	v.SetInt64(h)
	for j := 0; j < 4; j++ {
		for k := 3; k >= j; k-- {
			for m := k; m < 4; m++ {
				i, hop := m*(m+1)/2+j, m+1
				if vertical {
					i, hop = i+m-2*j, m+2
				}
				if p[i+hop].Sign() != 0 {
					p[i].Add(p[i], z.Mul(&v, p[i+hop]))
				}
			}
		}
	}
}

// A deterministic region always has cubic weights. Strips use degree
// four but arise only when both denominators exceed one.
func totalBP(n int64, l Line, b *big.Int, p [15]*big.Int, fourth Quartic) *big.Int {
	out := new(big.Int)
	var v, z big.Int
	for m := 4; m > 0; m-- {
		for j := m; j > 0; j-- {
			i := m*(m+1)/2 + j
			if p[i].Sign() == 0 {
				continue
			}
			if l.D != 1 {
				// A shift on both axes can make the constant exceed
				// 10^60. Every other term uses at most three powers
				// of shifts <= 10^15 and stays below 10^56.
				if p[0].BitLen() > 199 {
					out.Mul(p[0], v.SetInt64(n))
					p[0] = new(big.Int)
				}
				return out.Add(out, fourth(n, l.A, b, l.D, p))
			}
			// Substitute one factor of y = A*x + b.
			p[i-1].Add(p[i-1], z.Mul(p[i], v.SetInt64(l.A)))
			p[i-m-1].Add(p[i-m-1], z.Mul(p[i], b))
		}
	}
	// No remaining floor dependency. There is no pure x^4 term.
	out.Mul(p[0], v.SetInt64(n))
	var pairs big.Int
	pairs.Rsh(pairs.Mul(&v, z.SetInt64(n-1)), 1)
	z.Add(z.Mul(&pairs, p[6]), p[1])
	out.Add(out, z.Mul(&z, &pairs))
	if p[3].Sign() != 0 {
		z.Mul(&pairs, v.SetInt64(2*n-1))
		z.Quo(&z, big.NewInt(3))
		out.Add(out, z.Mul(&z, p[3]))
	}
	return out
}

func sectionBP(lo, hi int64, l Line, w polyBP, fourth Quartic) *big.Int {
	if lo >= hi || w == (polyBP{}) {
		return new(big.Int)
	}
	if w == (polyBP{w[0]}) {
		return new(big.Int).Mul(big.NewInt(hi-lo), big.NewInt(w[0]))
	}
	if hi-lo == 1 {
		return valueBP(w, lo, floorBP(l, lo))
	}
	p := expandBP(w)
	translateBP(p, lo, false)
	return totalBP(hi-lo, l, offsetBP(l, lo), p, fourth)
}

// On one uncertain strip z is y or y+s. Choose F with
// F(x,y+s)-F(x,y) = 12*(other-base)(x,y), including negative y.
func primitiveBP(c polyBP, s int64) polyBP {
	return polyBP{
		2: s*(12*c[0]+2*c[5]) - 6*c[2],
		4: s*(12*c[1]+2*c[8]) - 6*c[4],
		5: s*(6*c[2]+3*c[9]) - 6*c[5],
		7: 12*s*c[3] - 6*c[7], 8: 6 * (s*c[4] - c[8]), 9: 4*s*c[5] - 6*c[9],
		11: 12 * s * c[6], 12: 6 * s * c[7], 13: 4 * s * c[8], 14: 3 * s * c[9],
	}
}

func differenceBP(f, base polyBP, h, j int64) [15]*big.Int {
	p := expandBP(f)
	translateBP(p, h, false)
	translateBP(p, j, true)
	var v big.Int
	for i := range p {
		p[i].Add(p[i], v.SetInt64(12*base[i]-f[i]))
	}
	return p
}

// Solve a*x = target modulo d for a reduced slope.
func residueBP(a, d, target int64) int64 {
	var k, v, t big.Int
	new(big.Int).GCD(&k, nil, big.NewInt(a), big.NewInt(d))
	v.Mul(&k, t.SetInt64(target))
	return v.Mod(&v, t.SetInt64(d)).Int64()
}

// For parallel lines, try a horizontal shift h with z(x+h)=y(x)+j.
// Subtracting the two translated primitives removes all quartic terms.
// For a short shift, fix the ends explicitly. For complete periods the
// end correction is a second cubic difference, shifted by n.
func slideBP(n int64, l, r Line, base, f polyBP, fourth Quartic) *big.Int {
	a, d, gap := l.A, l.D, r.B-l.B
	for _, h := range [...]int64{1, -1, 2, -2} {
		if (a*h+gap)%d != 0 {
			continue
		}
		j := (a*h + gap) / d
		out := totalBP(n, l, big.NewInt(l.B), differenceBP(f, base, h, j), fourth)
		for x := min(h, int64(0)); x < max(h, int64(0)); x++ {
			start, end := x, x+n
			if h < 0 {
				start, end = end, start
			}
			out.Add(out, valueBP(f, start, floorBP(r, start)))
			out.Sub(out, valueBP(f, end, floorBP(r, end)))
		}
		return out.Quo(out, big.NewInt(12))
	}
	if n%d != 0 || max(a, -a) > 1_000_000_000_000_000/(n/d) {
		return nil
	}
	h := residueBP(a, d, -gap)
	j := floorBP(Line{a, gap, d}, h).Int64()
	out := totalBP(n, l, big.NewInt(l.B), differenceBP(f, base, h, j), fourth)
	corr := differenceBP(f, polyBP{}, n, a*(n/d))
	out.Sub(out, totalBP(h, r, big.NewInt(r.B), corr, fourth))
	return out.Quo(out, big.NewInt(12))
}

func pairedBP(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	// Base is the price on a tie. Side is the sign of z-y that
	// switches the price, or zero if either nonzero sign suffices.
	var base, other, delta polyBP
	if relation == "==" || relation == "<=" || relation == ">=" {
		yes, no = no, yes
	}
	copy(base[:], no[:])
	copy(other[:], yes[:])
	l := reduceBP(left, n)
	if base == other || left == right {
		return sectionBP(0, n, l, base, fourth)
	}
	r := reduceBP(right, n)
	if l == r {
		return sectionBP(0, n, l, base, fourth)
	}
	var side int64
	switch relation {
	case "<", ">=":
		side = 1
	case ">", "<=":
		side = -1
	}
	for i := range delta {
		delta[i] = other[i] - base[i]
	}
	short := func(lo, hi int64) *big.Int {
		out := new(big.Int)
		for x := lo; x < hi; x++ {
			y := floorBP(l, x)
			diff := int64(floorBP(r, x).Cmp(y))
			w := base
			if diff != 0 && (side == 0 || diff == side) {
				w = other
			}
			out.Add(out, valueBP(w, x, y))
		}
		return out
	}
	if n <= 4 {
		return short(0, n)
	}
	strip := func(lo, hi, s int64) *big.Int {
		if hi-lo <= 4 {
			return short(lo, hi)
		}
		f := primitiveBP(delta, s)
		if l.A == r.A && l.D == r.D {
			// This strip covers the entire input. A full residue cycle
			// switches exactly |gap| times.
			gap := r.B - l.B
			width := max(gap, -gap)
			if n%l.D == 0 && delta == (polyBP{delta[0]}) {
				count := (n / l.D) * width
				change := new(big.Int).Mul(big.NewInt(count), big.NewInt(delta[0]))
				return change.Add(change, sectionBP(0, n, l, base, fourth))
			}
			// One exceptional residue gives x = x0 + d*i, y = y0 + a*i.
			if width == 1 || width == l.D-1 {
				usual, change := base, delta
				if width > 1 {
					usual, gap = other, -s
					for i := range change {
						change[i] = -change[i]
					}
				}
				out := sectionBP(0, n, l, usual, fourth)
				x := residueBP(l.A, l.D, -l.B-max(gap, 0))
				if x >= n {
					return out
				}
				p := expandBP(change)
				translateBP(p, x, false)
				d := big.NewInt(l.D)
				for m := 1; m <= 3; m++ {
					scale := big.NewInt(1)
					for j := m - 1; j >= 0; j-- {
						i := m*(m+1)/2 + j
						p[i].Mul(p[i], scale.Mul(scale, d))
					}
				}
				return out.Add(out, totalBP((n-1-x)/l.D+1, Line{l.A, 0, 1}, floorBP(l, x), p, fourth))
			}
			if out := slideBP(n, l, r, base, f, fourth); out != nil {
				return out
			}
		}
		var g polyBP
		for i := range g {
			g[i] = 12*base[i] - f[i]
		}
		out := sectionBP(lo, hi, l, g, fourth)
		out.Add(out, sectionBP(lo, hi, r, f, fourth))
		return out.Quo(out, big.NewInt(12))
	}

	// Write the unrounded difference as (a*x+b)/d. If one floor
	// is affine, z-y is a single floor and there are no strips.
	var a, b, d, t, v big.Int
	cross := func(p, q int64, dst *big.Int) {
		dst.Mul(t.SetInt64(p), v.SetInt64(l.D))
		dst.Sub(dst, t.Mul(t.SetInt64(q), v.SetInt64(r.D)))
	}
	cross(r.A, l.A, &a)
	cross(r.B, l.B, &b)
	d.Mul(t.SetInt64(l.D), v.SetInt64(r.D))
	exact := l.D == 1 || r.D == 1
	sign := int64(1)
	if a.Sign() < 0 {
		sign = -1
		a.Neg(&a)
		b.Neg(&b)
	}
	if (sign == 1 && r.D == 1) || (sign == -1 && l.D == 1) {
		b.Add(&b, t.Sub(&d, big.NewInt(1)))
	}
	// Thresholds 1-d, 0, d on the increasing numerator delimit the
	// two uncertain strips. Clip ceil((threshold-b)/a) before narrowing.
	cut := func(threshold *big.Int) int64 {
		t.Sub(&b, threshold)
		if t.Sign() >= 0 {
			return 0
		}
		if a.Sign() == 0 {
			return n
		}
		t.Div(&t, &a)
		if !t.IsInt64() || t.Int64() <= -n {
			return n
		}
		return -t.Int64()
	}
	mid := cut(new(big.Int))
	var out *big.Int
	if side == sign {
		out = sectionBP(0, mid, l, base, fourth)
	} else {
		low := mid
		if !exact {
			low = cut(v.Sub(big.NewInt(1), &d))
		}
		out = sectionBP(0, low, l, other, fourth)
		if low < mid {
			out.Add(out, strip(low, mid, -sign))
		}
	}
	if side == -sign {
		return out.Add(out, sectionBP(mid, n, l, base, fourth))
	}
	high := cut(&d)
	if exact {
		out.Add(out, sectionBP(mid, high, l, base, fourth))
	} else if mid < high {
		out.Add(out, strip(mid, high, sign))
	}
	return out.Add(out, sectionBP(high, n, l, other, fourth))
}
