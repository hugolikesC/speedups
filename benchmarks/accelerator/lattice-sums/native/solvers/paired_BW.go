package main

import "math/big"

// Divmod with a positive divisor. Inputs are at most 10^15 in magnitude.
func divideBW(x, d int64) (int64, int64) {
	q, r := x/d, x%d
	if r < 0 {
		return q - 1, r + d
	}
	return q, r
}

// Removing gcd(A,D) leaves an intercept remainder too small to carry.
// For a short schedule the residual may stay flat or rise every step.
func reduceBW(l Line, n int64) Line {
	g, t := l.D, l.A
	if t < 0 {
		t = -t
	}
	for t != 0 {
		g, t = t, g%t
	}
	if g > 1 {
		l.A /= g
		l.B, _ = divideBW(l.B, g)
		l.D /= g
	}
	if n <= l.D {
		a, r := divideBW(l.A, l.D)
		b, s := divideBW(l.B, l.D)
		if r <= (l.D-1-s)/(n-1) {
			return Line{a, b, 1}
		}
		if l.D-r <= s/(n-1) {
			return Line{a + 1, b, 1}
		}
	}
	return l
}

// A callback over x=start+step*i. Normally step=1. For a single
// phase step=D, so the tick is floor((A*start+B)/D) + A*i.
// No weight has an x^4 term. The largest shift or scaling degree is
// three, giving coefficients below 10^54 even after the primitive.
func totalBW(n, start, step int64, l Line, c [15]int64, fourth Quartic) *big.Int {
	if n == 0 || c == [15]int64{} {
		return new(big.Int)
	}
	if c == [15]int64{c[0]} {
		return new(big.Int).Mul(big.NewInt(n), big.NewInt(c[0]))
	}
	var values [15]big.Int
	var w [15]*big.Int
	for i, v := range c {
		w[i] = values[i].SetInt64(v)
	}
	x := big.NewInt(start)
	if start != 0 {
		// Expand each horizontal row, with fixed power of the tick.
		var z, temp big.Int
		shift := func(i int, b, e, f int64) {
			if b == 0 && e == 0 && f == 0 {
				return
			}
			z.Mul(x, big.NewInt(f))
			z.Add(&z, big.NewInt(e))
			temp.Mul(x, &z)
			temp.Add(&temp, big.NewInt(b))
			w[i].Add(w[i], z.Mul(x, &temp))
		}
		shift(0, c[1], c[3], c[6])
		shift(1, 2*c[3], 3*c[6], 0)
		shift(3, 3*c[6], 0, 0)
		shift(2, c[4], c[7], c[11])
		shift(4, 2*c[7], 3*c[11], 0)
		shift(7, 3*c[11], 0, 0)
		shift(5, c[8], c[12], 0)
		shift(8, 2*c[12], 0, 0)
		shift(9, c[13], 0, 0)
	}
	b := new(big.Int).Mul(big.NewInt(l.A), x)
	b.Add(b, big.NewInt(l.B))
	if step != 1 {
		b.Div(b, big.NewInt(step))
		l.D = 1
		scale := big.NewInt(step)
		for i, p := range [...]int{0, 1, 0, 2, 1, 0, 3, 2, 1, 0} {
			for j := 0; j < p; j++ {
				w[i].Mul(w[i], scale)
			}
		}
	}
	return fourth(n, l.A, b, l.D, w)
}

func plainBW(n, start, step int64, l Line, c [10]int64, fourth Quartic) *big.Int {
	if n == 1 && c != [10]int64{} {
		return tinyBW(1, start, l, l, false, false, c, c)
	}
	var w [15]int64
	copy(w[:], c[:])
	return totalBW(n, start, step, l, w, fourth)
}

func differenceBW(a, b [10]int64) [10]int64 {
	for i := range a {
		a[i] -= b[i]
	}
	return a
}

// At most three samples. This also handles narrow bands far from x=0.
func tinyBW(n, start int64, l, r Line, positive, negative bool, hit, base [10]int64) *big.Int {
	sum := new(big.Int)
	var y, z, row, term, value big.Int
	for i := int64(0); i < n; i++ {
		x := big.NewInt(start + i)
		y.Mul(x, big.NewInt(l.A))
		y.Add(&y, big.NewInt(l.B))
		y.Div(&y, big.NewInt(l.D))
		cost := &base
		if positive || negative {
			z.Mul(x, big.NewInt(r.A))
			z.Add(&z, big.NewInt(r.B))
			z.Div(&z, big.NewInt(r.D))
			cmp := z.Cmp(&y)
			if positive && cmp > 0 || negative && cmp < 0 {
				cost = &hit
			}
		}
		value.SetInt64(0)
		for j := 3; j >= 0; j-- {
			row.SetInt64(cost[6+j])
			for k := 2; k >= j; k-- {
				row.Add(term.Mul(x, &row), big.NewInt(cost[k*(k+1)/2+j]))
			}
			value.Add(term.Mul(&y, &value), &row)
		}
		sum.Add(sum, &value)
	}
	return sum
}

// For two reduced, parallel lines separated by 1/D or (D-1)/D,
// a single left remainder distinguishes the exceptional result.
// Locate that progression once via a Bezout coefficient.
func phaseBW(n int64, l Line, rem int64, hit, base [10]int64, fourth Quartic) *big.Int {
	sum := plainBW(n, 0, 1, l, base, fourth)
	var inv, z big.Int
	d := big.NewInt(l.D)
	z.GCD(&inv, nil, big.NewInt(l.A), d)
	z.Mul(&inv, big.NewInt(rem-l.B))
	start := z.Mod(&z, d).Int64()
	if start >= n {
		return sum
	}
	count := (n-1-start)/l.D + 1
	extra := plainBW(count, start, l.D, l, differenceBW(hit, base), fourth)
	return sum.Add(sum, extra)
}

// On this interval z-y is zero or sign. Build H with
// H(x,y+sign) - H(x,y) = 12*(hit-base)(x,y). The actual scaled
// charge is (12*base-H)(x,y)+H(x,z), one evaluation on each line.
func bandBW(n, start, sign int64, l, r Line, hit, base [10]int64, fourth Quartic) *big.Int {
	if n <= 3 {
		return tinyBW(n, start, l, r, true, true, hit, base)
	}
	c := differenceBW(hit, base)
	h := [15]int64{
		2: sign*(12*c[0]+2*c[5]) - 6*c[2],
		4: sign*(12*c[1]+2*c[8]) - 6*c[4],
		5: sign*(6*c[2]+3*c[9]) - 6*c[5],
		7: sign*12*c[3] - 6*c[7], 8: sign*6*c[4] - 6*c[8],
		9:  sign*4*c[5] - 6*c[9],
		11: sign * 12 * c[6], 12: sign * 6 * c[7], 13: sign * 4 * c[8], 14: sign * 3 * c[9],
	}
	var first [15]int64
	for i, v := range h {
		first[i] = -v
	}
	for i, v := range base {
		first[i] += 12 * v
	}
	a := totalBW(n, start, 1, l, first, fourth)
	b := totalBW(n, start, 1, r, h, fourth)
	a.Add(a, b)
	return a.Quo(a, big.NewInt(12))
}

// Keep cuts in increasing order of the real gap, regardless of
// which end of the original schedule has the larger value.
type gapBW struct {
	lo, hi, step big.Int
	n            int64
	backwards    bool
}

func (g *gapBW) initBW(n int64, l, r Line) {
	g.n = n
	d, e := big.NewInt(l.D), big.NewInt(r.D)
	var t big.Int
	g.step.Mul(d, big.NewInt(r.A))
	g.step.Sub(&g.step, t.Mul(e, big.NewInt(l.A)))
	g.lo.Mul(d, big.NewInt(r.B))
	g.lo.Sub(&g.lo, t.Mul(e, big.NewInt(l.B)))
	g.backwards = g.step.Sign() < 0
	if g.backwards {
		g.step.Neg(&g.step)
	}
	t.Mul(&g.step, big.NewInt(n-1))
	if g.backwards {
		g.hi.Set(&g.lo)
		g.lo.Sub(&g.lo, &t)
	} else {
		g.hi.Add(&g.lo, &t)
	}
}

// Index of the first gap >= k. Only divide if the answer is interior.
func (g *gapBW) cutBW(k *big.Int) int64 {
	if g.lo.Cmp(k) >= 0 {
		return 0
	}
	if g.hi.Cmp(k) < 0 {
		return g.n
	}
	var t big.Int
	t.Sub(k, &g.lo)
	t.Sub(&t, big.NewInt(1))
	return 1 + t.Quo(&t, &g.step).Int64()
}

func pairedBW(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	// Equality always uses base. A hit means a permitted strict direction.
	hit, base := yes, no
	if relation == "<=" || relation == ">=" || relation == "==" {
		hit, base = no, yes
	}
	pos := relation != ">" && relation != "<="
	neg := relation != "<" && relation != ">="
	if n <= 3 {
		return tinyBW(n, 0, left, right, pos, neg, hit, base)
	}
	left = reduceBW(left, n)
	if yes == no || left == right {
		return plainBW(n, 0, 1, left, base, fourth)
	}
	right = reduceBW(right, n)
	if left.A == right.A && left.D == right.D {
		delta := right.B - left.B
		if delta == 0 || delta > 0 && !pos || delta < 0 && !neg {
			return plainBW(n, 0, 1, left, base, fourth)
		}
		rem := left.D - 1
		if delta < 0 {
			rem = 0
			delta = -delta
		}
		if delta >= left.D {
			return plainBW(n, 0, 1, left, hit, fourth)
		}
		if delta == left.D-1 {
			hit, base = base, hit
			rem = left.D - 1 - rem
			delta = 1
		}
		if delta == 1 {
			return phaseBW(n, left, rem, hit, base, fourth)
		}
		// Parallel lines less than one tick apart occupy one band.
		if rem == 0 {
			return bandBW(n, 0, -1, left, right, hit, base, fourth)
		}
		return bandBW(n, 0, 1, left, right, hit, base, fourth)
	}

	// With scaled gap G = D*(P*x+Q) - R*(A*x+B) and S=D*R,
	// S*(z-y)=G+R*leftRemainder-D*rightRemainder.
	// Thus z>y needs G>=R, and is certain at G>S-D. Similarly
	// z<y needs G<=-D, and is certain at G<R-S.
	l, r, sign := left, right, int64(1)
	if !pos {
		l, r, sign = right, left, -1
	}
	var g gapBW
	g.initBW(n, l, r)
	d, e := big.NewInt(l.D), big.NewInt(r.D)
	var boundary big.Int
	if g.hi.Cmp(e) < 0 && (!pos || !neg || g.lo.Cmp(boundary.Neg(d)) > 0) {
		return plainBW(n, 0, 1, left, base, fourth)
	}
	scale := new(big.Int).Mul(d, e)
	positive := g.cutBW(e)
	boundary.Sub(scale, d)
	sure := g.cutBW(boundary.Add(&boundary, big.NewInt(1)))

	out := new(big.Int)
	// The x argument always increases inside a callback. Only interval
	// endpoints are reflected. Costs always use the original left line.
	add := func(i, j, dir int64, c [10]int64) {
		if j <= i {
			return
		}
		start := i
		if g.backwards {
			start = n - j
		}
		if dir == 0 {
			out.Add(out, plainBW(j-i, start, 1, left, c, fourth))
		} else {
			out.Add(out, bandBW(j-i, start, dir, left, right, hit, base, fourth))
		}
	}
	if !pos || !neg {
		// A strip may absorb an adjacent plain sum if the larger
		// range still has only the same two possible differences.
		// Keep tiny strips and constant tails on their direct paths.
		if sure-positive > 3 {
			if base != [10]int64{base[0]} && g.lo.Cmp(boundary.Neg(d)) > 0 {
				positive = 0
			}
			if hit != [10]int64{hit[0]} && g.hi.Cmp(boundary.Add(scale, e)) < 0 {
				sure = n
			}
		}
		add(0, positive, 0, base)
		add(positive, sure, sign, base)
		add(sure, n, 0, hit)
		return out
	}

	// Both tails use hit. Pay it once, then correct only possible ties.
	first := g.cutBW(boundary.Sub(e, scale))
	if first == sure {
		return plainBW(n, 0, 1, left, hit, fourth)
	}
	if first > 0 || sure < n {
		out = plainBW(n, 0, 1, left, hit, fourth)
		base = differenceBW(base, hit)
		hit = [10]int64{}
	}
	leftEnd := g.cutBW(boundary.Sub(big.NewInt(1), d))
	switch {
	case first == leftEnd && positive == sure:
		add(first, sure, 0, base)
	case first == leftEnd:
		add(first, sure, 1, base)
	case positive == sure:
		add(first, sure, -1, base)
	default:
		mid := g.cutBW(big.NewInt(0))
		add(first, mid, -1, base)
		add(mid, sure, 1, base)
	}
	return out
}
