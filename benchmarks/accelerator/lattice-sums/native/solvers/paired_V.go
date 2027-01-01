package main

import "math/big"

// Scale charges by 12 to keep the primitive of a cubic integral.
// The active charge applies to selected strict outcomes. All remaining
// outcomes pay the tie charge. An ordering test needs at most four
// calls to fourth. Each of == and != needs at most five.
func pairedV(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	active, tie := yes, no
	if relation == "<=" || relation == ">=" || relation == "==" {
		active, tie = tie, active
	}
	both := relation == "==" || relation == "!="
	sign := int64(1)
	if relation == ">" || relation == "<=" {
		sign = -1
	}
	if n <= 6 {
		return tinyV(n, left, right, sign, both, active, tie)
	}
	left, right = reduceV(left, n), reduceV(right, n)
	p := &planV{n: n, left: left, right: right, fourth: fourth}
	var delta [10]int64
	for i := range active {
		p.active[i] = 12 * active[i]
		p.tie[i] = 12 * tie[i]
		delta[i] = active[i] - tie[i]
	}
	if yes == no || left == right {
		p.addV(0, n, left, p.tie)
	} else {
		lower, upper := left, right
		if sign < 0 {
			lower, upper = upper, lower
		}
		p.splitV(lower, upper, sign, both, delta)
	}
	return new(big.Int).Quo(&p.total, big.NewInt(12))
}

type planV struct {
	n                       int64
	left, right             Line
	fourth                  Quartic
	tie, active             [15]int64
	total, low, high, slope big.Int
	reversed                bool
}

func floorV(a, d int64) int64 {
	q := a / d
	if a%d < 0 {
		q--
	}
	return q
}

// With x<=5 the numerators fit int64. So do the coefficients in
// Horner form by y. The y products themselves can be much larger.
func tinyV(n int64, l, r Line, sign int64, both bool, active, tie [10]int64) *big.Int {
	out := new(big.Int)
	var v, w big.Int
	for x := int64(0); x < n; x++ {
		y := floorV(l.A*x+l.B, l.D)
		z := floorV(r.A*x+r.B, r.D)
		c := tie
		if (both && z != y) || sign*(z-y) > 0 {
			c = active
		}
		t := big.NewInt(y)
		v.SetInt64(c[9])
		v.Mul(&v, t).Add(&v, w.SetInt64(c[5]+x*c[8]))
		v.Mul(&v, t).Add(&v, w.SetInt64(c[2]+x*(c[4]+x*c[7])))
		v.Mul(&v, t).Add(&v, w.SetInt64(c[0]+x*(c[1]+x*(c[3]+x*c[6]))))
		out.Add(out, &v)
	}
	return out
}

// Divide out the common slope factor. The discarded fraction of B
// cannot cross the next integer. Also detect a floor that is affine
// over this whole interval because every step takes the same increment.
func reduceV(l Line, n int64) Line {
	g, h := l.D, max(l.A, -l.A)
	for h != 0 {
		g, h = h, g%h
	}
	if g != 1 {
		l = Line{l.A / g, floorV(l.B, g), l.D / g}
	}
	if l.D == 1 || n > l.D {
		return l
	}
	p, q := floorV(l.A, l.D), floorV(l.B, l.D)
	r, s := l.A-p*l.D, l.B-q*l.D
	// A reduced nonintegral slope has 0 < r < D.
	if n-1 <= (l.D-1-s)/r {
		return Line{p, q, 1}
	}
	if n-1 <= s/(l.D-r) {
		return Line{p + 1, q, 1}
	}
	return l
}

// Order the indices virtually by increasing gap. For lower denominator
// d and upper denominator r, g is dr times (upper-lower), before floors.
// Strict order requires g>=r. Equality is impossible at g>dr-d.
// The opposite direction uses -g and interchanges the denominators.
func (p *planV) splitV(lower, upper Line, sign int64, both bool, delta [10]int64) {
	d, r := big.NewInt(lower.D), big.NewInt(upper.D)
	var tmp, unit big.Int
	unit.Mul(d, r)
	p.slope.Mul(big.NewInt(upper.A), d).Sub(&p.slope, tmp.Mul(big.NewInt(lower.A), r))
	p.low.Mul(big.NewInt(upper.B), d).Sub(&p.low, tmp.Mul(big.NewInt(lower.B), r))
	tmp.Mul(&p.slope, big.NewInt(p.n-1))
	if p.slope.Sign() < 0 {
		p.reversed = true
		p.high.Set(&p.low)
		p.low.Add(&p.low, &tmp)
		p.slope.Neg(&p.slope)
	} else {
		p.high.Add(&p.low, &tmp)
	}

	// [a,b) can have strict order or equality. The flanking intervals
	// are deterministic for a one-sided comparison.
	a := p.cutV(r)
	b := p.cutV(tmp.Sub(&unit, d).Add(&tmp, big.NewInt(1)))
	a, b = p.trimV(a, b, true)
	if a < b && p.high.Cmp(tmp.Add(&unit, r)) < 0 {
		// Even the forced strict suffix differs by only one floor unit.
		b = p.n
	}
	if !both {
		if a < b && p.low.Cmp(tmp.Neg(d)) > 0 {
			a = 0
		}
		p.addV(0, a, p.left, p.tie)
		p.bandV(a, b, sign, delta)
		p.addV(b, p.n, p.left, p.active)
		return
	}

	// Equality has a second uncertain strip [l,h). The central gap is
	// entirely ties and can be absorbed by either neighboring strip.
	l := p.cutV(tmp.Sub(r, &unit))
	h := p.cutV(tmp.Sub(big.NewInt(1), d))
	l, h = p.trimV(l, h, false)
	if l < h && p.low.Cmp(tmp.Add(&unit, d).Neg(&tmp)) > 0 {
		l = 0
	}
	if l == 0 || b == p.n {
		// Only one outer end can be nonempty.
		p.addV(0, l, p.left, p.active)
		p.addV(b, p.n, p.left, p.active)
	} else {
		// Charge both outer strict pieces in one pass. In the middle
		// only the tie correction remains. The difference is unchanged.
		p.addV(0, p.n, p.left, p.active)
		for i, c := range p.active {
			p.tie[i], p.active[i] = p.tie[i]-c, 0
		}
	}
	switch {
	case l < h && a < b:
		p.bandV(l, h, -1, delta)
		p.bandV(h, b, 1, delta)
	case l < h:
		p.bandV(l, b, -1, delta)
	case a < b:
		p.bandV(l, b, 1, delta)
	default:
		p.addV(l, b, p.left, p.tie)
	}
}

// First virtual position whose scaled gap reaches a threshold. The
// endpoint tests cover a constant gap and bound the quotient by n.
func (p *planV) cutV(t *big.Int) int64 {
	if p.low.Cmp(t) >= 0 {
		return 0
	}
	if p.high.Cmp(t) < 0 {
		return p.n
	}
	var u big.Int
	u.Sub(t, &p.low).Sub(&u, big.NewInt(1))
	return 1 + u.Quo(&u, &p.slope).Int64()
}

// At most six uncertain positions can be inspected cheaply. Move any
// consecutive deterministic ends into their respective neighbors.
func (p *planV) trimV(lo, hi int64, positive bool) (int64, int64) {
	if hi-lo <= 6 {
		for lo < hi && p.equalV(lo) == positive {
			lo++
		}
		for lo < hi && p.equalV(hi-1) != positive {
			hi--
		}
	}
	return lo, hi
}

func (p *planV) equalV(i int64) bool {
	if p.reversed {
		i = p.n - 1 - i
	}
	if i <= 8192 {
		// Each numerator is bounded by 8193*10^15.
		return floorV(i*p.left.A+p.left.B, p.left.D) == floorV(i*p.right.A+p.right.B, p.right.D)
	}
	var y, z big.Int
	x := big.NewInt(i)
	y.Mul(x, big.NewInt(p.left.A)).Add(&y, big.NewInt(p.left.B)).Div(&y, big.NewInt(p.left.D))
	z.Mul(x, big.NewInt(p.right.A)).Add(&z, big.NewInt(p.right.B)).Div(&z, big.NewInt(p.right.D))
	return y.Cmp(&z) == 0
}

// If one floor is affine throughout a band, the other floor differs
// from it by zero or one step of known sign. One linear test suffices.
func (p *planV) linearV(lo, hi, s int64) bool {
	last, start := hi-lo-1, lo
	if p.reversed {
		start = p.n - hi
	}
	a, b := p.left, p.right
	for pass := 0; pass < 2; pass, a, b, s = pass+1, b, a, -s {
		if last >= a.D {
			continue
		}
		m := floorV(a.A, a.D)
		r := a.A - m*a.D
		if min(r, a.D-r) > (a.D-1)/last {
			continue
		}
		var y, t big.Int
		x := big.NewInt(start)
		y.Mul(x, big.NewInt(a.A)).Add(&y, big.NewInt(a.B))
		y.DivMod(&y, big.NewInt(a.D), &t)
		if last > (a.D-1-t.Int64())/r {
			if last > t.Int64()/(a.D-r) {
				continue
			}
			m++
		}
		// b's numerator minus b.D times the affine floor stays inside
		// a range of width 2*b.D. Thus |rate| < 2*b.D, and even
		// |m*b.D| <= |b.A|+2*b.D. Reflection uses the same endpoint bound.
		t.Mul(x, big.NewInt(b.A)).Add(&t, big.NewInt(b.B))
		w := t.Sub(&t, y.Mul(&y, big.NewInt(b.D))).Int64()
		rate := b.A - m*b.D
		if s > 0 {
			w -= b.D
		} else {
			w, rate = -1-w, -rate
		}
		if p.reversed {
			w, rate = w+last*rate, -rate
		}
		f, g := p.tie, p.active
		if rate < 0 {
			w, rate, f, g = -1-w, -rate, g, f
		}
		k := lo
		if w < 0 {
			k = hi
			if rate > 0 {
				k = min(hi, lo+1+(-1-w)/rate)
			}
		}
		p.addV(lo, k, p.left, f)
		p.addV(k, hi, p.left, g)
		return true
	}
	return false
}

// On this band z is y or y+s. Take a primitive Q with
// Q(x,y+s)-Q(x,y) = 12*delta(x,y), choosing Q(x,0)=0.
// The two sums below charge exactly 12*tie + Q(x,z)-Q(x,y).
func (p *planV) bandV(lo, hi, s int64, c [10]int64) {
	if lo >= hi || (hi-lo > 1 && p.linearV(lo, hi, s)) {
		return
	}
	q := [15]int64{
		2:  s*(12*c[0]+2*c[5]) - 6*c[2],
		4:  s*(12*c[1]+2*c[8]) - 6*c[4],
		5:  s*(6*c[2]+3*c[9]) - 6*c[5],
		7:  12*s*c[3] - 6*c[7],
		8:  6 * (s*c[4] - c[8]),
		9:  4*s*c[5] - 6*c[9],
		11: 12 * s * c[6], 12: 6 * s * c[7],
		13: 4 * s * c[8], 14: 3 * s * c[9],
	}
	left := p.tie
	for i, v := range q {
		left[i] -= v
	}
	p.addV(lo, hi, p.left, left)
	p.addV(lo, hi, p.right, q)
}

// Use a single locally translated sum for each interval. Substitution of
// x+lo adds at most three factors of lo to a coefficient below 10^8,
// keeping every coefficient below 10^55 and the offset below 10^31.
func (p *planV) addV(lo, hi int64, line Line, f [15]int64) {
	if lo >= hi || f == [15]int64{} {
		return
	}
	if p.reversed {
		lo, hi = p.n-hi, p.n-lo
	}
	if f == [15]int64{f[0]} {
		var u big.Int
		p.total.Add(&p.total, u.Mul(big.NewInt(hi-lo), big.NewInt(f[0])))
		return
	}
	if f == [15]int64{0: f[0], 1: f[1], 3: f[3], 6: f[6]} {
		// Pure x coefficients are multiples of 12. Evaluate the cubic
		// prefix using S1=t*(t-1)/2, S2=S1*(2*t-1)/3 and S3=S1^2.
		var a, b, c big.Int
		for _, t := range [2]int64{hi, lo} {
			if t == 0 {
				continue
			}
			a.Mul(big.NewInt(t), big.NewInt(t-1)).Rsh(&a, 1)
			b.Mul(&a, big.NewInt(f[6])).Add(&b, big.NewInt(f[1]))
			b.Add(&b, c.Mul(big.NewInt(2*t-1), big.NewInt(f[3]/3)))
			b.Mul(&a, &b).Add(&b, c.Mul(big.NewInt(t), big.NewInt(f[0])))
			if t == hi {
				p.total.Add(&p.total, &b)
			} else {
				p.total.Sub(&p.total, &b)
			}
		}
		return
	}
	var buf [15]big.Int
	var ptr [15]*big.Int
	for i, c := range f {
		ptr[i] = buf[i].SetInt64(c)
	}
	b := big.NewInt(line.B)
	if lo != 0 {
		x := big.NewInt(lo)
		var tmp big.Int
		b.Add(b, tmp.Mul(x, big.NewInt(line.A)))
		// Each column of equal y powers is a univariate polynomial.
		// Successive Horner passes give its coefficients at lo.
		for j := 0; j <= 3; j++ {
			top := min(4-j, 3)
			for pass := 0; pass < top; pass++ {
				for i := top; i > pass; i-- {
					k := i + j
					pos := k*(k+1)/2 + j
					if ptr[pos].Sign() != 0 {
						dst := ptr[pos-k]
						dst.Add(dst, tmp.Mul(ptr[pos], x))
					}
				}
			}
		}
	}
	p.total.Add(&p.total, p.fourth(hi-lo, line.A, b, line.D, ptr))
}
