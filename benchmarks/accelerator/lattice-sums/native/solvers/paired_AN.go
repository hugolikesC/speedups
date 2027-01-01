package main

import "math/big"

// Integer division for signed offsets and positive divisors.
func floorAN(a, d int64) int64 {
	q := a / d
	if a%d < 0 {
		q--
	}
	return q
}

// Cancel the common factor of the step and divisor, rounding the offset
// down. Remove a divisor entirely if the nearest integral step gives
// the same schedule at both endpoints and hence everywhere between.
func reduceAN(n int64, l Line) Line {
	a, b, d := l.A, l.B, l.D
	g, h := d, a
	if h < 0 {
		h = -h
	}
	for h != 0 {
		g, h = h, g%h
	}
	if g > 1 {
		a, b, d = a/g, floorAN(b, g), d/g
	}
	if d > 1 && n <= d {
		// Each floor quotient times d differs from its numerator by
		// less than d. Thus both native products stay within 3*10^15.
		step := floorAN(a, d)
		drift := a - step*d
		if drift*2 > d {
			step++
			drift -= d
		}
		v := floorAN(b, d)
		start := b - v*d
		if drift >= -(start/(n-1)) && drift <= (d-1-start)/(n-1) {
			return Line{step, v, 1}
		}
	}
	return Line{a, b, d}
}

// Try the other schedule's coarser denominator. In units of 1/dst.D
// the exact source position is dst.A*x + (drift*x+src.B*dst.D)/src.D.
// The fractional part of the second term cannot survive the final floor.
// If its integer part never changes, both schedules share a reduced step.
func alignAN(n int64, src, dst Line, drift int64) (Line, bool) {
	limit := (src.D - 1) / (n - 1)
	if drift < -limit || drift > limit {
		return src, false
	}
	var offset, rem big.Int
	offset.Mul(big.NewInt(src.B), big.NewInt(dst.D))
	offset.DivMod(&offset, big.NewInt(src.D), &rem)
	last := rem.Int64() + drift*(n-1) // magnitude below 2*src.D
	if last < 0 || last >= src.D {
		return src, false
	}
	// dst.D < src.D, so the new offset is bounded by |src.B|.
	return Line{dst.A, offset.Int64(), dst.D}, true
}

func pointAN(x int64, l Line) *big.Int {
	y := new(big.Int)
	if x <= 4096 { // at most 4098 * 10^15 in magnitude
		return y.SetInt64(floorAN(x*l.A+l.B, l.D))
	}
	var t big.Int
	y.SetInt64(x)
	y.Mul(y, t.SetInt64(l.A)).Add(y, t.SetInt64(l.B))
	return y.Div(y, t.SetInt64(l.D))
}

func valueAN(x int64, y *big.Int, c [10]int64) *big.Int {
	z := new(big.Int)
	// Even for a difference of charges, 10 * 2e6 * 4096^3 fits in int64.
	if x <= 4096 && y.IsInt64() {
		v := y.Int64()
		if v >= -4096 && v <= 4096 {
			return z.SetInt64(c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
				v*(c[2]+x*(c[4]+x*c[7])+v*(c[5]+x*c[8]+v*c[9])))
		}
	}
	var t, xx, s big.Int
	xx.SetInt64(x)
	z.SetInt64(c[9])
	for j := 2; j >= 0; j-- {
		t.SetInt64(c[6+j])
		for k := 2; k >= j; k-- {
			t.Mul(&t, &xx).Add(&t, s.SetInt64(c[k*(k+1)/2+j]))
		}
		z.Mul(z, y).Add(z, &t)
	}
	return z
}

func fewAN(lo, hi int64, left, right Line, equal bool, yes, no [10]int64) *big.Int {
	ans := new(big.Int)
	for x := lo; x < hi; x++ {
		y := pointAN(x, left)
		cmp := y.Cmp(pointAN(x, right))
		if cmp == 0 || !equal && cmp < 0 {
			ans.Add(ans, valueAN(x, y, yes))
		} else {
			ans.Add(ans, valueAN(x, y, no))
		}
	}
	return ans
}

// Translate x to a zero origin on each interval. The largest x power
// is three even for the discrete primitive. With original coefficients
// below 10^8, all translated coefficients are below 10^54.
func totalAN(lo, hi int64, l Line, c [15]int64, fourth Quartic) *big.Int {
	if hi == lo || c == [15]int64{c[0]} {
		return new(big.Int).Mul(big.NewInt(hi-lo), big.NewInt(c[0]))
	}
	var vals [15]big.Int
	var weights [15]*big.Int
	for k, v := range c {
		weights[k] = vals[k].SetInt64(v)
	}
	var intercept big.Int
	intercept.SetInt64(l.B)
	if lo != 0 {
		var h, t big.Int
		h.SetInt64(lo)
		intercept.Add(&intercept, t.Mul(&h, big.NewInt(l.A)))
		// Repeated synthetic division at h gives the Taylor coefficients
		// separately for each fixed power of the rounded coordinate.
		for j := 0; j <= 3; j++ {
			for pass := j; pass <= 3; pass++ {
				for k := 3; k >= pass; k-- {
					idx := k*(k+1)/2 + j
					next := weights[idx+k+1]
					if next.Sign() != 0 {
						weights[idx].Add(weights[idx], t.Mul(next, &h))
					}
				}
			}
		}
	}
	return fourth(hi-lo, l.A, &intercept, l.D, weights)
}

func fixedAN(i, j int64, left Line, c [10]int64, fourth Quartic) *big.Int {
	if i == j || c == [10]int64{} {
		return new(big.Int)
	}
	lo, hi := min(i, j), max(i, j)
	if hi-lo <= 3 {
		z := new(big.Int)
		for x := lo; x < hi; x++ {
			z.Add(z, valueAN(x, pointAN(x, left), c))
		}
		return z
	}
	var w [15]int64
	copy(w[:], c[:])
	return totalAN(lo, hi, left, w, fourth)
}

// Here z equals y or y-1. For delta=yes-no, let F(t)-F(t-1)
// equal 12*delta(t). The selected cost times 12 then equals
// F(z) + (12*yes(y) - F(y)). Each term needs just one line.
func stripAN(i, j int64, left, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	lo, hi := min(i, j), max(i, j)
	if hi-lo <= 4 {
		return fewAN(lo, hi, left, right, false, yes, no)
	}
	var v [10]int64
	for k := range v {
		v[k] = yes[k] - no[k]
	}
	f := [15]int64{
		2: 12*v[0] + 6*v[2] + 2*v[5], 4: 12*v[1] + 6*v[4] + 2*v[8], 5: 6*v[2] + 6*v[5] + 3*v[9],
		7: 12*v[3] + 6*v[7], 8: 6*v[4] + 6*v[8], 9: 4*v[5] + 6*v[9],
		11: 12 * v[6], 12: 6 * v[7], 13: 4 * v[8], 14: 3 * v[9],
	}
	g := f
	for k := range yes {
		g[k] -= 12 * yes[k]
	}
	z := totalAN(lo, hi, right, f, fourth)
	y := totalAN(lo, hi, left, g, fourth)
	ans := new(big.Int).Sub(z, y)
	return ans.Quo(ans, big.NewInt(12))
}

// Equal reduced steps share a denominator. If the schedules differ
// on very few residues, correct a single baseline over those classes.
// Within one residue, (x,y) advances by (D,A), so four evaluations
// determine the complete cubic by forward differences.
func parallelAN(n int64, left, right Line, equal bool, yes, no [10]int64, fourth Quartic) *big.Int {
	d := left.D
	if equal && left.B < right.B {
		right.B -= d
		yes, no = no, yes
	}
	cut := left.B - right.B
	if cut <= 0 {
		return fixedAN(0, n, left, yes, fourth)
	}
	if cut >= d {
		return fixedAN(0, n, left, no, fourth)
	}
	if min(cut, d-cut) > 2 {
		return stripAN(0, n, left, right, yes, no, fourth)
	}
	// The first charge applies exactly when (A*x+B) mod D >= cut.
	first, end := cut, d
	if cut < d-cut {
		first, end = 0, cut
		yes, no = no, yes
	}
	ans := fixedAN(0, n, left, no, fourth)
	for k := range yes {
		yes[k] -= no[k]
	}
	var inv, t, q big.Int
	den := big.NewInt(d)
	t.GCD(&inv, nil, big.NewInt(left.A), den)
	for u := first; u < end; u++ {
		t.Mul(&inv, q.SetInt64(u-left.B)).Mod(&t, den)
		x := t.Int64()
		if x >= n {
			continue
		}
		m := (n-1-x)/d + 1
		var pts [4]*big.Int
		size := min(int64(4), m)
		for k := int64(0); k < size; k++ {
			ix := x + k*d
			pts[k] = valueAN(ix, pointAN(ix, left), yes)
		}
		for j := int64(0); j < size; j++ {
			ans.Add(ans, t.Mul(pts[0], q.Binomial(m, j+1)))
			for k := int64(1); k < size-j; k++ {
				pts[k-1].Sub(pts[k], pts[k-1])
			}
		}
	}
	return ans
}

// G(x) = slope*x + base is the unrounded right-minus-left difference
// multiplied by both denominators. Return a boundary separating G < level
// from G >= level. Traverse from n to 0 for a negative slope.
func cutAN(n int64, slope, base, level *big.Int) int64 {
	var q, d big.Int
	q.Sub(base, level)
	if slope.Sign() > 0 {
		if q.Sign() >= 0 {
			return 0
		}
		q.Div(&q, slope).Neg(&q)
	} else {
		if q.Sign() < 0 {
			return 0
		}
		q.Quo(&q, d.Neg(slope)).Add(&q, d.SetInt64(1))
	}
	if !q.IsInt64() {
		return n
	}
	return min(q.Int64(), n)
}

func pairedAN(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	// Complement the choice and move a strict boundary by one whole
	// tick. This leaves only <= and ==. Offset magnitudes stay <=2e15.
	if relation == ">" || relation == ">=" || relation == "!=" {
		yes, no = no, yes
	}
	if relation == "<" || relation == ">=" {
		right.B -= right.D
	}
	equal := relation == "==" || relation == "!="
	if n <= 4 {
		return fewAN(0, n, left, right, equal, yes, no)
	}
	left = reduceAN(n, left)
	if yes == no {
		return fixedAN(0, n, left, yes, fourth)
	}
	right = reduceAN(n, right)
	if left.A == right.A && left.D == right.D {
		return parallelAN(n, left, right, equal, yes, no, fourth)
	}
	var slope, base, unit, t, k big.Int
	d, r := big.NewInt(left.D), big.NewInt(right.D)
	slope.Mul(d, t.SetInt64(right.A)).Sub(&slope, k.Mul(r, t.SetInt64(left.A)))
	if left.D != right.D && slope.BitLen() <= 50 {
		var matched bool
		if left.D < right.D {
			right, matched = alignAN(n, right, left, slope.Int64())
		} else {
			left, matched = alignAN(n, left, right, -slope.Int64())
		}
		if matched {
			return parallelAN(n, left, right, equal, yes, no, fourth)
		}
	}
	base.Mul(d, t.SetInt64(right.B)).Sub(&base, k.Mul(r, t.SetInt64(left.B)))
	unit.Mul(d, r)
	start, end := int64(0), n
	if slope.Sign() < 0 {
		start, end = end, start
	}
	// G = (z-y)*unit + d*rightRemainder - r*leftRemainder.
	// Thus G < r-unit forces z<y, and G > -d forces z>=y.
	// Between these cuts z can only be y or y-1. Applying the same
	// test one unit higher locates the region with z equal to y or y+1.
	i := cutAN(n, &slope, &base, t.Sub(r, &unit))
	j := cutAN(n, &slope, &base, t.SetInt64(1-left.D))
	if !equal {
		ans := fixedAN(start, i, left, no, fourth)
		ans.Add(ans, stripAN(i, j, left, right, yes, no, fourth))
		return ans.Add(ans, fixedAN(j, end, left, yes, fourth))
	}
	l := cutAN(n, &slope, &base, r)
	m := cutAN(n, &slope, &base, t.Add(&unit, k.SetInt64(1-left.D)))
	if i == m {
		return fixedAN(0, n, left, no, fourth)
	}
	// A region of certain equality can join either adjacent strip.
	if i != j {
		j = l
	} else if l != m {
		l = j
	}
	ans := fixedAN(start, i, left, no, fourth)
	ans.Add(ans, stripAN(i, j, left, right, yes, no, fourth))
	ans.Add(ans, fixedAN(j, l, left, yes, fourth))
	right.B -= right.D
	ans.Add(ans, stripAN(l, m, left, right, no, yes, fourth))
	return ans.Add(ans, fixedAN(m, end, left, no, fourth))
}
