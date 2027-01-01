package main

import "math/big"

func floorBO(a, d int64) int64 {
	v := a / d
	if a%d < 0 {
		v--
	}
	return v
}

// Replace schedules that are affine throughout this call by integer
// lines. Residual increments are zero or one, so testing for no carry
// or a carry on every step needs only two small divisions.
func reduceBO(f Line, n int64) Line {
	u, v := floorBO(f.A, f.D), floorBO(f.B, f.D)
	a, b := f.A%f.D, f.B%f.D
	if a < 0 {
		a += f.D
	}
	if b < 0 {
		b += f.D
	}
	if a == 0 || n-1 <= (f.D-1-b)/a {
		return Line{u, v, 1}
	}
	if n-1 <= b/(f.D-a) {
		return Line{u + 1, v, 1}
	}
	// Restrict the phase to the lattice reached by the numerator.
	g, r := f.D, a
	for r != 0 {
		g, r = r, g%r
	}
	if g > 1 {
		return Line{f.A / g, floorBO(f.B, g), f.D / g}
	}
	return f
}

// For at most four initial positions, the line numerators have magnitude
// at most 4*10^15 and each coefficient in y has magnitude at most 4*10^7.
func fewBO(n int64, l, r Line, negative, equal, positive [10]int64) *big.Int {
	total := new(big.Int)
	var z, k, Y big.Int
	for x := int64(0); x < n; x++ {
		y := floorBO(l.A*x+l.B, l.D)
		t := floorBO(r.A*x+r.B, r.D)
		c := equal
		if t < y {
			c = negative
		} else if t > y {
			c = positive
		}
		Y.SetInt64(y)
		z.SetInt64(c[9])
		for _, v := range [...]int64{c[5] + x*c[8], c[2] + x*(c[4]+x*c[7]), c[0] + x*(c[1]+x*(c[3]+x*c[6]))} {
			z.Mul(&z, &Y)
			z.Add(&z, k.SetInt64(v))
		}
		total.Add(total, &z)
	}
	return total
}

// Sums without a rounded quantity need no callback. Use differences
// of triangular numbers and their squares for the odd powers.
func pureBO(l, r int64, p *[15]int64) *big.Int {
	z := big.NewInt(r - l)
	var a, b, k, t big.Int
	z.Mul(z, k.SetInt64(p[0]))
	if p[1] == 0 && p[3] == 0 && p[6] == 0 {
		return z
	}
	a.Mul(a.SetInt64(r), k.SetInt64(r-1))
	a.Rsh(&a, 1)
	b.Mul(b.SetInt64(l), k.SetInt64(l-1))
	b.Rsh(&b, 1)
	if p[3] != 0 {
		t.Mul(&a, k.SetInt64(2*r-1))
		var q big.Int
		t.Sub(&t, q.Mul(&b, k.SetInt64(2*l-1)))
		t.Quo(&t, k.SetInt64(3))
		z.Add(z, t.Mul(&t, k.SetInt64(p[3])))
	}
	t.Add(&a, &b)
	t.Mul(&t, k.SetInt64(p[6]))
	t.Add(&t, k.SetInt64(p[1]))
	return z.Add(z, t.Mul(&t, a.Sub(&a, &b)))
}

// Translate x alone. Each polynomial has x degree at most three,
// including the primitives. Binomial shifts by <=10^15 on coefficients
// below 6*10^7 stay below 10^60. The intercept stays below 2*10^30.
func segmentBO(l, r int64, f Line, p [15]int64, fourth Quartic) *big.Int {
	if p == ([15]int64{0: p[0], 1: p[1], 3: p[3], 6: p[6]}) {
		return pureBO(l, r, &p)
	}
	var vals [15]big.Int
	var coeff [15]*big.Int
	for i, c := range p {
		coeff[i] = vals[i].SetInt64(c)
	}
	b := big.NewInt(f.B)
	if l != 0 {
		L := big.NewInt(l)
		var v big.Int
		b.Add(b, v.Mul(L, big.NewInt(f.A)))
		// Rows are coefficients in ascending x powers for one fixed
		// power of the floor. Each pass keeps the next Taylor term.
		for _, row := range [...][]int{{0, 1, 3, 6}, {2, 4, 7, 11}, {5, 8, 12}, {9, 13}} {
			for i := 1; i < len(row); i++ {
				for j := len(row) - 1; j >= i; j-- {
					if coeff[row[j]].Sign() != 0 {
						prev := coeff[row[j-1]]
						prev.Add(prev, v.Mul(L, coeff[row[j]]))
					}
				}
			}
		}
	}
	return fourth(r-l, f.A, b, f.D, coeff)
}

// An isolated column may lie very far from the origin. Evaluate the
// chosen cubic at that point instead of constructing two primitives.
func singleBO(total *big.Int, i int64, left, right Line, away, equal [10]int64) {
	x := big.NewInt(i)
	var y, z, k big.Int
	at := func(t *big.Int, f Line) {
		t.Mul(x, k.SetInt64(f.A))
		t.Add(t, k.SetInt64(f.B))
		t.Div(t, k.SetInt64(f.D))
	}
	at(&y, left)
	c := equal
	if away != equal {
		at(&z, right)
		if z.Cmp(&y) != 0 {
			c = away
		}
	}
	acc := big.NewInt(c[9])
	for _, row := range [...][]int{{8, 5}, {7, 4, 2}, {6, 3, 1, 0}} {
		z.SetInt64(c[row[0]])
		for _, idx := range row[1:] {
			z.Mul(&z, x)
			z.Add(&z, k.SetInt64(c[idx]))
		}
		acc.Mul(acc, &y)
		acc.Add(acc, &z)
	}
	total.Add(total, acc)
}

func fixedBO(total *big.Int, l, r int64, f Line, c [10]int64, fourth Quartic) {
	if r <= l || c == ([10]int64{}) {
		return
	}
	if r-l == 1 {
		singleBO(total, l, f, f, c, c)
		return
	}
	var p [15]int64
	copy(p[:], c[:])
	total.Add(total, segmentBO(l, r, f, p, fourth))
}

// On a mixed interval z equals y or y+s. Choose Q so that
// Q(x,y+s)-Q(x,y) = scale*(away-equal)(x,y). The four primitives
// of 1,y,y²,y³ are s*y, (s*y²-y)/2, (2s*y³-3y²+s*y)/6 and
// (s*y⁴-2y³+s*y²)/4. These identities hold at negative y as well.
// Add the equal charge into the y polynomial before either callback.
func mixedBO(total *big.Int, l, r int64, left, right Line, s int64, away, equal [10]int64, fourth Quartic) {
	if r <= l {
		return
	}
	if r-l == 1 {
		singleBO(total, l, left, right, away, equal)
		return
	}
	var delta [10]int64
	for i, v := range away {
		delta[i] = v - equal[i]
	}
	var q, p [15]int64
	scale := int64(1)
	if delta == ([10]int64{0: delta[0], 1: delta[1], 3: delta[3], 6: delta[6]}) {
		q[2], q[4], q[7], q[11] = s*delta[0], s*delta[1], s*delta[3], s*delta[6]
	} else {
		scale = 12
		q[2] = s*(12*delta[0]+2*delta[5]) - 6*delta[2]
		q[4] = s*(12*delta[1]+2*delta[8]) - 6*delta[4]
		q[5] = s*(6*delta[2]+3*delta[9]) - 6*delta[5]
		q[7] = 12*s*delta[3] - 6*delta[7]
		q[8] = 6 * (s*delta[4] - delta[8])
		q[9] = 4*s*delta[5] - 6*delta[9]
		q[11] = 12 * s * delta[6]
		q[12] = 6 * s * delta[7]
		q[13] = 4 * s * delta[8]
		q[14] = 3 * s * delta[9]
	}
	for i, v := range q {
		p[i] = -v
	}
	for i, v := range equal {
		p[i] += scale * v
	}
	y := segmentBO(l, r, left, p, fourth)
	z := segmentBO(l, r, right, q, fourth)
	y.Add(y, z)
	if scale != 1 {
		y.Quo(y, big.NewInt(scale))
	}
	total.Add(total, y)
}

// The gap of the unrounded lines is (first + step*x)/unit. Orient
// it to be nondecreasing. Each of the three breakpoints can then be
// found with one division, clamped before conversion to int64.
type gapBO struct {
	first, step, unit big.Int
	n                 int64
}

func (g *gapBO) cutBO(target *big.Int) int64 {
	var q big.Int
	q.Sub(&g.first, target)
	if q.Sign() >= 0 {
		return 0
	}
	if g.step.Sign() == 0 {
		return g.n
	}
	q.Div(&q, &g.step)
	if q.BitLen() > 50 {
		return g.n
	}
	return min(g.n, -q.Int64())
}

func pairedBO(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	total := new(big.Int)
	if n == 0 {
		return total
	}
	// Index outcomes by the sign of z-y, keeping both charges in y.
	negative, equal, positive := no, no, no
	switch relation {
	case "<":
		positive = yes
	case "<=":
		positive, equal = yes, yes
	case ">":
		negative = yes
	case ">=":
		negative, equal = yes, yes
	case "==":
		equal = yes
	case "!=":
		negative, positive = yes, yes
	}
	if n <= 4 {
		return fewBO(n, left, right, negative, equal, positive)
	}
	left = reduceBO(left, n)
	if yes == no {
		fixedBO(total, 0, n, left, yes, fourth)
		return total
	}
	right = reduceBO(right, n)
	// With a common reduced slope only the phase gap matters.
	// Its magnitude is at most 2*10^15 even after reduction.
	if left.A == right.A && left.D == right.D {
		gap, s, away := right.B-left.B, int64(1), positive
		if gap < 0 {
			gap, s, away = -gap, -1, negative
		}
		switch {
		case gap == 0 || away == equal:
			fixedBO(total, 0, n, left, equal, fourth)
		case gap >= left.D:
			fixedBO(total, 0, n, left, away, fourth)
		default:
			mixedBO(total, 0, n, left, right, s, away, equal, fourth)
		}
		return total
	}

	var g gapBO
	g.n = n
	d, e := big.NewInt(left.D), big.NewInt(right.D)
	var k, t big.Int
	g.unit.Mul(d, e)
	g.first.Mul(d, k.SetInt64(right.B))
	g.first.Sub(&g.first, t.Mul(e, k.SetInt64(left.B)))
	g.step.Mul(d, k.SetInt64(right.A))
	g.step.Sub(&g.step, t.Mul(e, k.SetInt64(left.A)))
	dir := int64(1)
	if g.step.Sign() < 0 {
		g.first.Neg(&g.first)
		g.step.Neg(&g.step)
		dir = -1
		negative, positive = positive, negative
	}

	// When one schedule is integral, the oriented difference of floors
	// is exactly the floor or ceiling of the oriented real difference.
	// Floor has ties on [0,1), ceiling on (-1,0]. Fold adjacent zones
	// using the same polynomial before asking for any totals.
	zero, one := new(big.Int), big.NewInt(1)
	if left.D == 1 || right.D == 1 {
		lo, hi := int64(0), n
		lower, upper := zero, &g.unit
		if (dir == 1 && left.D != 1) || (dir < 0 && right.D != 1) {
			lower, upper = t.Sub(one, &g.unit), one
		}
		if negative != equal {
			lo = g.cutBO(lower)
		}
		if positive != equal {
			hi = g.cutBO(upper)
		}
		fixedBO(total, 0, lo, left, negative, fourth)
		fixedBO(total, lo, hi, left, equal, fourth)
		fixedBO(total, hi, n, left, positive, fourth)
		return total
	}

	// Outside (-1,1) the real gap fixes the sign. Within it each half
	// needs only one pair of primitives. Assign an exact zero to the
	// constant half when possible. There are at most six callbacks.
	split := zero
	if negative == equal {
		split = one
	}
	middle := g.cutBO(split)
	lower, upper := middle, middle
	if negative != equal && middle > 0 {
		lower = g.cutBO(t.Sub(one, &g.unit))
		mixedBO(total, lower, middle, left, right, -dir, negative, equal, fourth)
	}
	if positive != equal && middle < n {
		upper = g.cutBO(&g.unit)
		mixedBO(total, middle, upper, left, right, dir, positive, equal, fourth)
	}
	fixedBO(total, 0, lower, left, negative, fourth)
	fixedBO(total, upper, n, left, positive, fourth)
	return total
}
