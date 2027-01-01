package main

import "math/big"

// Divide with floor rounding for a positive denominator.
func floorBD(a, d int64) int64 {
	q := a / d
	if a%d < 0 {
		q--
	}
	return q
}

// Removing a common step from A and D is exact if B is rounded down
// by that same factor. If the residual steps never occur, or occur
// at every position, replace the whole floor by an integer line.
func compactBD(n int64, l Line) Line {
	a, b, d := l.A, l.B, l.D
	if d == 1 {
		return l
	}
	g, r := d, max(a, -a)
	for r != 0 {
		g, r = r, g%r
	}
	if g > 1 {
		a, b, d = a/g, floorBD(b, g), d/g
	}
	if n <= d {
		u, v := floorBD(a, d), floorBD(b, d)
		if n == 1 {
			return Line{0, v, 1}
		}
		// Products u*d and v*d have magnitude at most 2*10^15.
		rem, start := a-u*d, b-v*d
		if rem <= (d-1-start)/(n-1) {
			return Line{u, v, 1}
		}
		if d-rem <= start/(n-1) {
			return Line{u + 1, v, 1}
		}
	}
	return Line{a, b, d}
}

// G is the unrounded gap in common denominator units. Select its
// orientation so that G increases with x. dir=1 uses right minus left.
type gapBD struct {
	first, last, slope, unit, tmp big.Int
	n                             int64
}

func (g *gapBD) buildBD(n int64, l, r Line) (dir, up, down int64) {
	g.n = n
	dir, up, down = 1, r.D, l.D
	if l.D == r.D {
		g.slope.SetInt64(r.A - l.A)
		g.first.SetInt64(r.B - l.B)
		g.unit.SetInt64(l.D)
		up, down = 1, 1
	} else {
		u, v := big.NewInt(up), big.NewInt(down)
		g.unit.Mul(u, v)
		g.first.Mul(v, g.tmp.SetInt64(r.B))
		g.first.Sub(&g.first, g.tmp.Mul(u, g.tmp.SetInt64(l.B)))
		g.slope.Mul(v, g.tmp.SetInt64(r.A))
		g.slope.Sub(&g.slope, g.tmp.Mul(u, g.tmp.SetInt64(l.A)))
	}
	if g.slope.Sign() < 0 {
		g.slope.Neg(&g.slope)
		g.first.Neg(&g.first)
		dir, up, down = -1, down, up
	}
	g.last.Mul(&g.slope, g.tmp.SetInt64(n-1)).Add(&g.last, &g.first)
	return
}

func (g *gapBD) thresholdBD(units, offset int64) *big.Int {
	v := g.tmp.SetInt64(offset)
	if units > 0 {
		v.Add(v, &g.unit)
	} else if units < 0 {
		v.Sub(v, &g.unit)
	}
	return v
}

// First x with G(x) >= units*D + offset, or n. The endpoint checks
// bracket any division in [1,n-1], even when G exceeds 128 bits.
func (g *gapBD) cutBD(units, offset int64) int64 {
	v := g.thresholdBD(units, offset)
	if g.first.Cmp(v) >= 0 {
		return 0
	}
	if g.last.Cmp(v) < 0 {
		return g.n
	}
	v.Sub(&g.first, v)
	return -v.Div(v, &g.slope).Int64()
}

// Rebase x=lo+i. Only terms containing the rounded coordinate can have
// degree four, so powers of lo stop at three. Each unshifted weight
// is at most 52*10^6 in magnitude. Translation multiplies that bound
// by at most (1+lo)^3, below 10^54 overall. The intercept fits 2*10^30.
func addBD(out *big.Int, lo, hi int64, l Line, p *[15]int64, fourth Quartic) {
	var buf [15]big.Int
	var c [15]*big.Int
	for j, v := range p {
		c[j] = buf[j].SetInt64(v)
	}
	b := big.NewInt(l.B)
	if lo != 0 {
		k := big.NewInt(lo)
		var t big.Int
		b.Add(b, t.Mul(k, t.SetInt64(l.A)))
		// Translate each coefficient polynomial in x independently.
		for _, row := range [][]int{{0, 1, 3, 6}, {2, 4, 7, 11}, {5, 8, 12}, {9, 13}} {
			for j := len(row) - 2; j >= 0; j-- {
				for i := j; i+1 < len(row); i++ {
					next := c[row[i+1]]
					if next.Sign() != 0 {
						v := c[row[i]]
						v.Add(v, t.Mul(k, next))
					}
				}
			}
		}
	}
	out.Add(out, fourth(hi-lo, l.A, b, l.D, c))
}

type planBD struct {
	left, right Line
	yes, no     [10]int64
	fourth      Quartic
	total       *big.Int
}

// A fixed charge independent of y needs no rounded sum. Use the
// triangular number T for the linear moment and T squared for the cubic.
func prefixBD(z *big.Int, n int64, c *[10]int64) *big.Int {
	var x, k, t, v big.Int
	x.SetInt64(n)
	z.Mul(&x, k.SetInt64(c[0]))
	t.Mul(&x, k.SetInt64(n-1)).Rsh(&t, 1)
	v.Mul(&t, k.SetInt64(3*c[6]))
	v.Add(&v, k.SetInt64(3*c[1]))
	x.SetInt64(2*n - 1)
	v.Add(&v, x.Mul(&x, k.SetInt64(c[3])))
	v.Mul(&v, &t).Quo(&v, k.SetInt64(3))
	return z.Add(z, &v)
}

func (p *planBD) fixedBD(lo, hi int64, charge *[10]int64) {
	if hi <= lo {
		return
	}
	if *charge == [10]int64{0: charge[0], 1: charge[1], 3: charge[3], 6: charge[6]} {
		var v big.Int
		if charge[1] == 0 && charge[3] == 0 && charge[6] == 0 {
			if charge[0] != 0 {
				p.total.Add(p.total, v.Mul(big.NewInt(hi-lo), big.NewInt(charge[0])))
			}
			return
		}
		p.total.Add(p.total, prefixBD(&v, hi, charge))
		if lo > 0 {
			p.total.Sub(p.total, prefixBD(&v, lo, charge))
		}
		return
	}
	var weights [15]int64
	copy(weights[:], charge[:])
	addBD(p.total, lo, hi, p.left, &weights, p.fourth)
}

// Direct evaluation avoids two callback setups on a very short strip.
// The floors tie or move one step in the selected direction. Either
// way, the charge is evaluated at the left value.
func (p *planBD) shortBD(lo, hi int64) {
	var x, y, z, tmp, term, row big.Int
	for i := lo; i < hi; i++ {
		x.SetInt64(i)
		y.Mul(&x, tmp.SetInt64(p.left.A)).Add(&y, tmp.SetInt64(p.left.B)).Div(&y, tmp.SetInt64(p.left.D))
		z.Mul(&x, tmp.SetInt64(p.right.A)).Add(&z, tmp.SetInt64(p.right.B)).Div(&z, tmp.SetInt64(p.right.D))
		c := &p.no
		if y.Cmp(&z) != 0 {
			c = &p.yes
		}
		term.SetInt64(0)
		for j := 3; j >= 0; j-- {
			row.SetInt64(c[6+j])
			for k := 2; k >= j; k-- {
				row.Mul(&row, &x).Add(&row, tmp.SetInt64(c[k*(k+1)/2+j]))
			}
			term.Mul(&term, &y).Add(&term, &row)
		}
		p.total.Add(p.total, &term)
	}
}

// In an uncertain strip z=y or z=y+s. For delta=yes-no choose the
// discrete primitive R(x,t+s)-R(x,t)=12*delta(x,t), with R(x,0)=0.
// Thus 12*no(x,y)-R(x,y)+R(x,z) works for both cases. One callback
// per line covers the entire strip, including the default charge.
func (p *planBD) stripBD(lo, hi, s int64) {
	if hi <= lo {
		return
	}
	if hi-lo <= 3 {
		p.shortBD(lo, hi)
		return
	}
	var d [10]int64
	for i := range d {
		d[i] = p.yes[i] - p.no[i]
	}
	right := [15]int64{
		2: s*(12*d[0]+2*d[5]) - 6*d[2],
		4: s*(12*d[1]+2*d[8]) - 6*d[4],
		5: s*(6*d[2]+3*d[9]) - 6*d[5],
		7: s*12*d[3] - 6*d[7], 8: s*6*d[4] - 6*d[8], 9: s*4*d[5] - 6*d[9],
		11: s * 12 * d[6], 12: s * 6 * d[7], 13: s * 4 * d[8], 14: s * 3 * d[9],
	}
	var left [15]int64
	for i, v := range right {
		left[i] = -v
	}
	for i, v := range p.no {
		left[i] += 12 * v
	}
	var sum big.Int
	// A pure x remainder can travel with the right-hand line.
	if left == [15]int64{0: left[0], 1: left[1], 3: left[3], 6: left[6]} {
		for _, i := range [...]int{0, 1, 3, 6} {
			right[i] = left[i]
		}
	} else {
		addBD(&sum, lo, hi, p.left, &left, p.fourth)
	}
	addBD(&sum, lo, hi, p.right, &right, p.fourth)
	p.total.Add(p.total, sum.Quo(&sum, big.NewInt(12)))
}

// For at most 64 positions both numerators fit in 64*10^15.
// If |y|<=2048, all 640 monomials together fit in signed int64 since
// 640*10^6*2048^3 < 2^63. Leave larger charges to the general path.
func (p *planBD) tinyBD(n int64, positive, negative bool) bool {
	var total int64
	for x := int64(0); x < n; x++ {
		y := floorBD(p.left.A*x+p.left.B, p.left.D)
		if y < -2048 || y > 2048 {
			return false
		}
		z := floorBD(p.right.A*x+p.right.B, p.right.D)
		c := &p.no
		if positive && z > y || negative && z < y {
			c = &p.yes
		}
		total += c[0] + x*(c[1]+x*(c[3]+x*c[6])) + y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
	}
	p.total.SetInt64(total)
	return true
}

func pairedBD(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	out := new(big.Int)
	if n == 0 {
		return out
	}
	// Normalize each inclusive test to its strict complement. The two
	// flags now select which nonzero signs of z-y use the first charge.
	positive := relation != ">" && relation != "<="
	negative := relation != "<" && relation != ">="
	if relation == "<=" || relation == ">=" || relation == "==" {
		yes, no = no, yes
	}
	p := planBD{left, right, yes, no, fourth, out}
	if n <= 64 && p.tinyBD(n, positive, negative) {
		return out
	}
	p.left = compactBD(n, left)
	if yes == no {
		p.fixedBD(0, n, &p.no)
		return out
	}
	p.right = compactBD(n, right)
	if p.left == p.right {
		p.fixedBD(0, n, &p.no)
		return out
	}
	var g gapBD
	dir, up, down := g.buildBD(n, p.left, p.right)
	if dir < 0 {
		positive, negative = negative, positive
	}

	// Let m=dir*(z-y), D=common denominator. The two fractional parts
	// live on grids of spacings up/D and down/D. Consequently
	// m*D - (D-up) <= G <= m*D + (D-down).
	// This gives two fixed tails, a tie interval, and at most two
	// uncertain strips. Integer lines collapse their strips entirely.
	a, b, c, d := int64(0), int64(0), n, n
	if negative {
		a = g.cutBD(-1, up)
		b = g.cutBD(0, 1-down)
	}
	if positive {
		c = g.cutBD(0, up)
		d = g.cutBD(1, 1-down)
	}
	if a == d {
		p.fixedBD(0, n, &p.yes)
		return out
	}
	// Absorb an adjacent fixed piece if the same two-value identity
	// covers all of it. Never extend across a possible opposite sign.
	if a < b {
		if a > 0 && g.first.Cmp(g.thresholdBD(-1, 1-down)) >= 0 {
			a = 0
		}
		if positive || g.last.Cmp(g.thresholdBD(0, up)) < 0 {
			b = c
		}
	}
	if c < d {
		if d < n && g.last.Cmp(g.thresholdBD(1, up)) < 0 {
			d = n
		}
		if negative || g.first.Cmp(g.thresholdBD(0, 1-down)) >= 0 {
			c = b
		}
	}
	p.fixedBD(0, a, &p.yes)
	p.stripBD(a, b, -dir)
	p.fixedBD(b, c, &p.no)
	p.stripBD(c, d, dir)
	p.fixedBD(d, n, &p.yes)
	return out
}
