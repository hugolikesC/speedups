package main

import "math/big"

// Costs use the callback's order. Keep a common scale of twelve so that the
// primitive of each cubic has integer coefficients. There is no pure x^4.
type costG [15]int64

type totalG struct {
	left, right Line
	fourth      Quartic
	sum         big.Int
}

func pairedG(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	t := totalG{left: left, right: right, fourth: fourth}
	var take, skip costG
	for i := range yes {
		take[i], skip[i] = 12*yes[i], 12*no[i]
	}
	// Low and high describe the right ordinate relative to the left.
	low, tie, high := &skip, &skip, &skip
	switch relation {
	case "<":
		high = &take
	case "<=":
		tie, high = &take, &take
	case "==":
		tie = &take
	case "!=":
		low, high = &take, &take
	case ">=":
		low, tie = &take, &take
	case ">":
		low = &take
	}
	if yes == no {
		t.addG(0, n, left, &take)
	} else if n <= 4 {
		t.fewG(0, n, low, tie, high)
	} else {
		t.left, t.right = reduceG(left), reduceG(right)
		if t.left.A == t.right.A && t.left.D == t.right.D {
			t.parallelG(n, low, tie, high)
		} else {
			t.crossG(n, low, tie, high)
		}
	}
	return new(big.Int).Quo(&t.sum, big.NewInt(12))
}

// Dropping the fractional part of B/g cannot change the outer floor.
// Equal rational slopes now have the same numerator and denominator.
func reduceG(l Line) Line {
	x, g := l.A, l.D
	if x < 0 {
		x = -x
	}
	for x != 0 {
		g, x = x, g%x
	}
	q := l.B / g
	if l.B%g < 0 {
		q--
	}
	return Line{l.A / g, q, l.D / g}
}

// For d,e the two denominators, X=d*e*(right-left) before rounding.
// X=d*e*(z-y)+d*rightRemainder-e*leftRemainder. Hence
//
//	X < e-de        z < y
//	e-de <= X <= -d z is y-1 or y
//	-d < X < e      z == y
//	e <= X <= de-d  z is y or y+1
//	de-d < X        z > y
//
// Reversing X and exchanging d,e preserves these cuts in increasing order.
// Bands disappear automatically if either denominator is one.
func cutsG(n int64, l, r Line) (sign, lo, m, k, hi int64) {
	sign = 1
	d, e := l.D, r.D
	if d <= 4096 && e <= 4096 {
		// Even two products and a threshold fit in a signed word.
		a, b := r.A*d-l.A*e, r.B*d-l.B*e
		if a < 0 {
			sign, a, b, d, e = -1, -a, -b, e, d
		}
		firstG := func(q int64) int64 {
			if q <= b {
				return 0
			}
			return min(n, 1+(q-b-1)/a)
		}
		return sign, firstG(e - d*e), firstG(1 - d), firstG(e), firstG(d*e - d + 1)
	}
	var a, b, u, t, end big.Int
	a.Mul(big.NewInt(r.A), big.NewInt(d)).Sub(&a, t.Mul(big.NewInt(l.A), big.NewInt(e)))
	b.Mul(big.NewInt(r.B), big.NewInt(d)).Sub(&b, t.Mul(big.NewInt(l.B), big.NewInt(e)))
	if a.Sign() < 0 {
		sign, d, e = -1, e, d
		a.Neg(&a)
		b.Neg(&b)
	}
	u.Mul(big.NewInt(d), big.NewInt(e))
	end.Mul(&a, big.NewInt(n-1)).Add(&end, &b)
	firstG := func(q *big.Int) int64 {
		if q.Cmp(&b) <= 0 {
			return 0
		}
		if q.Cmp(&end) > 0 {
			return n
		}
		t.Sub(q, &b).Sub(&t, big.NewInt(1)).Quo(&t, &a)
		return t.Int64() + 1
	}
	lo = firstG(t.Sub(big.NewInt(e), &u))
	m = firstG(big.NewInt(1 - d))
	k = firstG(big.NewInt(e))
	hi = firstG(t.Add(big.NewInt(1-d), &u))
	return
}

func (t *totalG) crossG(n int64, low, tie, high *costG) {
	sign, lo, m, k, hi := cutsG(n, t.left, t.right)
	if sign < 0 {
		low, high = high, low
	}
	// For equality tests the two outside runs cost the same. Charge their
	// common polynomial once everywhere and correct only the middle.
	if low == high && lo > 0 && hi < n && *low != (costG{}) {
		t.addG(0, n, t.left, low)
		var diff, zero costG
		for i := range diff {
			diff[i] = tie[i] - low[i]
		}
		low, tie, high = &zero, &diff, &zero
	}
	// A guaranteed tie may join either uncertain band at no extra call.
	// Do this before coalescing regions where the test makes no difference.
	if m < k && *tie != (costG{}) {
		if low != tie && m-lo > 4 && (high != tie || k == n) {
			m = k
		} else if high != tie && hi-k > 4 && (low != tie || m == 0) {
			k = m
		}
	}
	if low == tie {
		lo, m = 0, 0
	}
	if high == tie {
		k, hi = n, n
	}
	t.addG(0, lo, t.left, low)
	t.bandG(lo, m, sign, tie, low)
	t.addG(m, k, t.left, tie)
	t.bandG(k, hi, -sign, tie, high)
	t.addG(hi, n, t.left, high)
}

// On a band z is y or y-sign. Choose F(t)-F(t-sign)=tie(t)-other(t)
// with x fixed. Both cases cost tie(y)-F(y)+F(z). Thus each wide band
// needs just one call per line, even when it begins far from zero.
func (t *totalG) bandG(start, end, sign int64, tie, other *costG) {
	if start >= end {
		return
	}
	if end-start <= 4 {
		t.fewG(start, end, other, tie, other)
		return
	}
	var q [10]int64
	for i := range q {
		q[i] = (tie[i] - other[i]) / 12
	}
	f := costG{
		2:  sign*(12*q[0]+2*q[5]) + 6*q[2],
		4:  sign*(12*q[1]+2*q[8]) + 6*q[4],
		5:  sign*(6*q[2]+3*q[9]) + 6*q[5],
		7:  12*sign*q[3] + 6*q[7],
		8:  6*sign*q[4] + 6*q[8],
		9:  4*sign*q[5] + 6*q[9],
		11: 12 * sign * q[6], 12: 6 * sign * q[7], 13: 4 * sign * q[8], 14: 3 * sign * q[9],
	}
	var g costG
	for i := range g {
		g[i] = tie[i] - f[i]
	}
	t.addG(start, end, t.left, &g)
	t.addG(start, end, t.right, &f)
}

// Translate x to start+i using triangular addition on each fixed y power.
// No term has x degree above three, so the largest translated coefficient
// is below 10^54 even for a shift of 10^15.
func (t *totalG) addG(start, end int64, line Line, c *costG) {
	if start >= end || *c == (costG{}) {
		return
	}
	if *c == (costG{c[0]}) {
		var v big.Int
		t.sum.Add(&t.sum, v.Mul(big.NewInt(end-start), big.NewInt(c[0])))
		return
	}
	// Quartics are only constructed for bands longer than four.
	if end-start <= 2 {
		var y, v big.Int
		for x := start; x < end; x++ {
			ordinateG(&y, line, x)
			pointG(&v, c, x, &y)
			t.sum.Add(&t.sum, &v)
		}
		return
	}
	var work [15]big.Int
	var ptr [15]*big.Int
	for i := range work {
		ptr[i] = work[i].SetInt64(c[i])
	}
	b := big.NewInt(line.B)
	if start != 0 {
		x := big.NewInt(start)
		var p big.Int
		b.Add(b, p.Mul(x, big.NewInt(line.A)))
		for _, row := range [][]int{{0, 1, 3, 6}, {2, 4, 7, 11}, {5, 8, 12}, {9, 13}} {
			for first := len(row) - 2; first >= 0; first-- {
				for j := first; j < len(row)-1; j++ {
					to, from := ptr[row[j]], ptr[row[j+1]]
					if from.Sign() != 0 {
						to.Add(to, p.Mul(from, x))
					}
				}
			}
		}
	}
	t.sum.Add(&t.sum, t.fourth(end-start, line.A, b, line.D, ptr))
}

func ordinateG(dst *big.Int, l Line, x int64) {
	if x < 8192 {
		v := l.A*x + l.B
		q := v / l.D
		if v%l.D < 0 {
			q--
		}
		dst.SetInt64(q)
		return
	}
	dst.Mul(big.NewInt(x), big.NewInt(l.A)).Add(dst, big.NewInt(l.B)).Div(dst, big.NewInt(l.D))
}

// Evaluate a cubic by grouping terms of the same y degree.
func pointG(dst *big.Int, c *costG, x int64, y *big.Int) {
	if x < 4096 && y.BitLen() <= 12 {
		// At most four cubic monomials, three quadratic, two linear and
		// one constant, each coefficient bounded by 24 million.
		z := y.Int64()
		v := c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
			z*(c[2]+x*(c[4]+x*c[7])+z*(c[5]+x*c[8]+z*c[9]))
		dst.SetInt64(v)
		return
	}
	X := big.NewInt(x)
	var col big.Int
	dst.SetInt64(0)
	for j := 3; j >= 0; j-- {
		col.SetInt64(c[6+j])
		for k := 2; k >= j; k-- {
			col.Mul(&col, X).Add(&col, big.NewInt(c[k*(k+1)/2+j]))
		}
		dst.Mul(dst, y).Add(dst, &col)
	}
}

func (t *totalG) fewG(start, end int64, low, tie, high *costG) {
	var y, z, w big.Int
	for x := start; x < end; x++ {
		ordinateG(&y, t.left, x)
		ordinateG(&z, t.right, x)
		c := tie
		switch z.Cmp(&y) {
		case -1:
			c = low
		case 1:
			c = high
		}
		if *c != (costG{}) {
			pointG(&w, c, x, &y)
			t.sum.Add(&t.sum, &w)
		}
	}
}

// Equal slopes give a fixed phase difference. When only one or two
// residues disagree with the common cost, sum those progressions exactly.
func (t *totalG) parallelG(n int64, low, tie, high *costG) {
	l := t.left
	gap := t.right.B - l.B
	other, sign := high, int64(-1)
	if gap < 0 {
		other, sign = low, 1
	}
	if gap == 0 || other == tie {
		t.addG(0, n, l, tie)
		return
	}
	d := l.D
	if gap >= d || gap <= -d {
		t.addG(0, n, l, other)
		return
	}
	width := -sign * gap
	if min(width, d-width) > 2 {
		t.bandG(0, n, sign, tie, other)
		return
	}
	if width > d-width {
		width = d - width
		tie, other = other, tie
		sign = -sign
	}
	t.addG(0, n, l, tie)
	var delta costG
	for i := range delta {
		delta[i] = other[i] - tie[i]
	}

	// A and D are coprime. Each exceptional remainder of A*x+B
	// therefore specifies one x modulo D, even for negative A.
	var inv, divisor, x big.Int
	D := big.NewInt(d)
	divisor.GCD(&inv, nil, big.NewInt(l.A), D)
	residue := int64(0)
	if sign < 0 {
		residue = d - width
	}
	for j := int64(0); j < width; j++ {
		x.Mul(big.NewInt(residue+j-l.B), &inv).Mod(&x, D)
		start := x.Int64()
		if start < n {
			t.progressionG(start, (n-1-start)/d+1, &delta)
		}
	}
}

// Along x=start+i*D the left ordinate increases by A. Its cost is a
// cubic in i. The sum of its kth Newton basis function is C(count,k+1).
func (t *totalG) progressionG(start, count int64, c *costG) {
	var row [4]big.Int
	var y, term big.Int
	ordinateG(&y, t.left, start)
	limit := min(count, int64(4))
	for i := int64(0); i < limit; i++ {
		pointG(&row[i], c, start+i*t.left.D, &y)
		y.Add(&y, big.NewInt(t.left.A))
	}
	for k := int64(0); k < limit; k++ {
		term.Binomial(count, k+1)
		t.sum.Add(&t.sum, term.Mul(&term, &row[0]))
		for i := int64(0); i < limit-1-k; i++ {
			row[i].Sub(&row[i+1], &row[i])
		}
	}
}
