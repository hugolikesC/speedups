package main

import "math/big"

// The three prices correspond to z<y, z=y, z>y. Keep all prices
// scaled by 12 to make the discrete primitives integral.
type priceR [15]int64

type pairR struct {
	left, right     Line
	low, same, high priceR
	sum             *big.Int
	fourth          Quartic
}

// Removing the fractional part of B/g cannot change the floor.
// Parallel schedules then have identical A and D.
func reduceR(l Line) Line {
	g, t := l.D, l.A
	if t < 0 {
		t = -t
	}
	for t != 0 {
		g, t = t, g%t
	}
	if g > 1 {
		b := l.B / g
		if l.B%g < 0 {
			b--
		}
		return Line{l.A / g, b, l.D / g}
	}
	return l
}

func mulR(a, b int64) *big.Int {
	return new(big.Int).Mul(big.NewInt(a), big.NewInt(b))
}

func atR(l Line, x int64) *big.Int {
	t := mulR(l.A, x)
	return t.Add(t, big.NewInt(l.B)).Div(t, big.NewInt(l.D))
}

// Horner evaluation for short intervals and the two edge corrections.
func valueR(p priceR, x int64, y *big.Int) *big.Int {
	var out, col, v big.Int
	u := big.NewInt(x)
	for j := 4; j >= 0; j-- {
		col.SetInt64(p[10+j])
		for k := 3; k >= j; k-- {
			col.Mul(&col, u).Add(&col, v.SetInt64(p[k*(k+1)/2+j]))
		}
		out.Mul(&out, y).Add(&out, &col)
	}
	return &out
}

// A translated interval costs one call. Substitute x+start in each
// column of fixed y degree by triangular Horner updates. No x^4 term
// occurs, so even after an offset of 10^15 all coefficients fit 10^60.
func (r *pairR) addR(l Line, start, n int64, p priceR) {
	if n == 0 || p == (priceR{}) {
		return
	}
	if p == (priceR{p[0]}) {
		r.sum.Add(r.sum, mulR(n, p[0]))
		return
	}
	if n == 1 {
		r.sum.Add(r.sum, valueR(p, start, atR(l, start)))
		return
	}
	var cells [15]big.Int
	var c [15]*big.Int
	for i, v := range p {
		c[i] = cells[i].SetInt64(v)
	}
	b := big.NewInt(l.B)
	if start != 0 {
		var t big.Int
		u := big.NewInt(start)
		b.Add(b, t.Mul(u, big.NewInt(l.A)))
		for j := 0; j <= 3; j++ {
			for lo := j; lo < 4; lo++ {
				for k := 4; k > lo; k-- {
					i := k*(k+1)/2 + j
					if c[i].Sign() != 0 {
						c[i-k].Add(c[i-k], t.Mul(c[i], u))
					}
				}
			}
		}
	}
	r.sum.Add(r.sum, r.fourth(n, l.A, b, l.D, c))
}

// For sign +1, F(t)-F(t-1)=plus(t)-minus(t).
// For sign -1, F(t+1)-F(t)=plus(t)-minus(t).
// These are the power sums of 1,t,t²,t³ with F(0)=0.
func primitiveR(plus, minus priceR, sign int64) (f priceR) {
	var d [10]int64
	for i := range d {
		d[i] = (plus[i] - minus[i]) / 12
	}
	s := 6 * sign
	f[2] = 12*d[0] + s*d[2] + 2*d[5]
	f[4] = 12*d[1] + s*d[4] + 2*d[8]
	f[5] = 6*d[2] + s*d[5] + 3*d[9]
	f[7] = 12*d[3] + s*d[7]
	f[8] = 6*d[4] + s*d[8]
	f[9] = 4*d[5] + s*d[9]
	f[11], f[12], f[13], f[14] = 12*d[6], 6*d[7], 4*d[8], 3*d[9]
	return
}

func (r *pairR) tinyR(start, n int64) {
	for x := start; x < start+n; x++ {
		y := atR(r.left, x)
		p := r.same
		switch atR(r.right, x).Cmp(y) {
		case -1:
			p = r.low
		case 1:
			p = r.high
		}
		r.sum.Add(r.sum, valueR(p, x, y))
	}
}

// For an uncertain gap, z equals y or the adjacent integer.
// In either orientation the price is same(y)-F(y)+F(z).
func (r *pairR) bandR(start, n int64, lower, parallel bool) {
	if n <= 3 {
		r.tinyR(start, n)
		return
	}
	var f priceR
	if lower {
		f = primitiveR(r.same, r.low, 1)
	} else {
		f = primitiveR(r.high, r.same, -1)
	}
	p := r.same
	for i := range p {
		p[i] -= f[i]
	}
	if parallel && r.slideR(n, p, f) {
		return
	}
	r.addR(r.left, start, n, p)
	r.addR(r.right, start, n, f)
}

// If z(x)=y(x+s)+t for a small step s, reindex the right sum.
// F(x-s,y+t)-F(x,y) is at most cubic. Only short end corrections remain.
func (r *pairR) slideR(n int64, p, f priceR) bool {
	l := r.left
	for _, s := range [...]int64{1, -1, 2, -2, 3, -3} {
		diff := r.right.B - l.B - s*l.A
		if diff%l.D != 0 {
			continue
		}
		t := diff / l.D
		if t < -255 || t > 255 {
			continue
		}
		// Sum of absolute coefficients of F is at most 240 million.
		// Each term grows by at most 256^4, keeping every partial
		// sum below 2^60. Larger translations use both callbacks.
		q := f
		for axis, step := range [...]int64{-s, t} {
			if step == 0 {
				continue
			}
			for lo := 0; lo < 4; lo++ {
				for k := 4; k > lo; k-- {
					for j := 0; j < k-lo; j++ {
						i := k*(k+1)/2 + j
						if axis == 1 {
							i += k - 2*j
						}
						q[i-k-axis] += step * q[i]
					}
				}
			}
		}
		for i := range p {
			p[i] += q[i]
		}
		r.addR(l, 0, n, p)
		first, last, steps := int64(0), n, -s
		if s > 0 {
			first, last, steps = n-s, -s, s
		}
		for k := int64(0); k < steps; k++ {
			r.sum.Add(r.sum, valueR(f, first+k, atR(r.right, first+k)))
			r.sum.Sub(r.sum, valueR(f, last+k, atR(r.right, last+k)))
		}
		return true
	}
	return false
}

// On a reduced parallel pair with one exceptional residue, that class
// advances by (D,A) in (x,y). Its correction is a cubic in the visit
// index, so at most four samples determine the sum by finite differences.
func (r *pairR) rareR(n, residue int64, common, rare priceR) {
	l := r.left
	r.addR(l, 0, n, common)
	mod := big.NewInt(l.D)
	inv := new(big.Int).ModInverse(big.NewInt(l.A), mod)
	x := inv.Mul(inv, big.NewInt(residue-l.B)).Mod(inv, mod).Int64()
	if x >= n {
		return
	}
	for i := range rare {
		rare[i] -= common[i]
	}
	count := (n-1-x)/l.D + 1
	if rare == (priceR{rare[0]}) {
		r.sum.Add(r.sum, mulR(count, rare[0]))
		return
	}
	var values [4]*big.Int
	y := atR(l, x)
	size := min(count, 4)
	for i := int64(0); i < size; i++ {
		values[i] = valueR(rare, x, y)
		x += l.D
		y.Add(y, big.NewInt(l.A))
	}
	var scale big.Int
	for i := int64(0); i < size; i++ {
		scale.Binomial(count, i+1)
		r.sum.Add(r.sum, scale.Mul(&scale, values[0]))
		for j := int64(1); j < size-i; j++ {
			values[j-1].Sub(values[j], values[j-1])
		}
	}
}

func (r *pairR) parallelR(n int64) {
	gap, d := r.right.B-r.left.B, r.left.D
	other := r.high
	if gap < 0 {
		other = r.low
	}
	m := gap
	if m < 0 {
		m = -m
	}
	switch {
	case m == 0 || other == r.same:
		r.addR(r.left, 0, n, r.same)
	case m >= d:
		r.addR(r.left, 0, n, other)
	case m == 1 || m == d-1:
		// For a negative gap the outcomes differ at residues <m.
		// For a positive gap they differ at residues >=d-m.
		common, rare := r.same, other
		if m != 1 {
			common, rare = other, r.same
		}
		residue := int64(0)
		if (gap > 0) == (m == 1) {
			residue = d - 1
		}
		r.rareR(n, residue, common, rare)
	default:
		r.bandR(0, n, gap < 0, true)
	}
}

// First i with base+slope*i >= target, clamped to [0,n].
func cutR(base, slope, target *big.Int, n int64) int64 {
	if target.Cmp(base) <= 0 {
		return 0
	}
	var t big.Int
	t.Sub(target, base).Sub(&t, big.NewInt(1)).Quo(&t, slope)
	if !t.IsInt64() || t.Int64() >= n {
		return n
	}
	return t.Int64() + 1
}

// The unrounded gap z_real-y_real crosses -1, 0, 1 at most once each.
// Work in increasing gap order and translate spans back to the given x.
// Strict and non-strict inequalities need just one uncertain band.
func (r *pairR) crossR(n int64) {
	l, h := r.left, r.right
	slope := mulR(h.A, l.D)
	slope.Sub(slope, mulR(l.A, h.D))
	base := mulR(h.B, l.D)
	base.Sub(base, mulR(l.B, h.D))
	scale := mulR(l.D, h.D)
	rev := slope.Sign() < 0
	var t big.Int
	if rev {
		base.Add(base, t.Mul(slope, big.NewInt(n-1)))
		slope.Neg(slope)
	}
	middle := int64(0)
	if r.low == r.same {
		middle = 1
	} // an exact tie belongs to the fixed low span
	mid := cutR(base, slope, big.NewInt(middle), n)
	lo, hi := mid, mid
	if r.low != r.same && mid != 0 {
		lo = cutR(base, slope, t.Sub(big.NewInt(1), scale), n)
	}
	if r.high != r.same && mid != n {
		hi = cutR(base, slope, scale, n)
	}
	a, b, c, e := int64(0), lo, mid, hi
	if rev {
		a, b, c, e = n-lo, n-mid, n-hi, 0
	}
	r.addR(l, a, lo, r.low)
	if mid > lo {
		r.bandR(b, mid-lo, true, false)
	}
	if hi > mid {
		r.bandR(c, hi-mid, false, false)
	}
	r.addR(l, e, n-hi, r.high)
}

func pairedR(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	// Complement the predicate by exchanging the prices. Both prices
	// still use the left schedule, regardless of the comparison.
	if relation == ">" || relation == ">=" || relation == "!=" {
		yes, no = no, yes
	}
	var u, v priceR
	for i := range yes {
		u[i] = 12 * yes[i]
		v[i] = 12 * no[i]
	}
	r := pairR{left: left, right: right, fourth: fourth, sum: new(big.Int),
		low: v, same: u, high: v}
	switch relation {
	case "<", ">=":
		r.same, r.high = v, u
	case "<=", ">":
		r.high = u
	}
	switch {
	case yes == no:
		r.addR(r.left, 0, n, u)
	case n <= 3:
		r.tinyR(0, n)
	default:
		r.left, r.right = reduceR(left), reduceR(right)
		if r.left.A == r.right.A && r.left.D == r.right.D {
			r.parallelR(n)
		} else {
			r.crossR(n)
		}
	}
	return r.sum.Quo(r.sum, big.NewInt(12))
}
