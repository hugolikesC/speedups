package main

import "math/big"

// A cubic has zero fourth-degree coefficients. Keep this representation
// until changing coordinates, where even the constant term can be huge.
type polyBJ [15]int64

func minusBJ(p, q polyBJ) polyBJ {
	for i := range p {
		p[i] -= q[i]
	}
	return p
}

// Removing gcd(A,D) preserves the floor if we round B down in the same
// units. In particular, equal rational slopes now have identical A,D.
func reduceBJ(l Line, n int64) Line {
	g := l.D
	for a := max(l.A, -l.A); a != 0; {
		g, a = a, g%a
	}
	if g > 1 {
		q := l.B / g
		if l.B%g < 0 {
			q--
		}
		l = Line{A: l.A / g, B: q, D: l.D / g}
	}
	if n <= l.D {
		// On this finite interval every increment may equal the same
		// integer. Check both neighboring slopes using the residue at
		// zero and division, avoiding products of two large coordinates.
		a, r := l.A/l.D, l.A%l.D
		b, s := l.B/l.D, l.B%l.D
		if r < 0 {
			a, r = a-1, r+l.D
		}
		if s < 0 {
			b, s = b-1, s+l.D
		}
		if r <= (l.D-1-s)/(n-1) {
			return Line{A: a, B: b, D: 1}
		}
		if l.D-r <= s/(n-1) {
			return Line{A: a + 1, B: b, D: 1}
		}
	}
	return l
}

func ordinateBJ(v *big.Int, l Line, x int64) {
	// For small x, |A*x+B| <= (8192+3)*10^15 fits in int64.
	if x <= 8192 {
		num := l.A*x + l.B
		q := num / l.D
		if num%l.D < 0 {
			q--
		}
		v.SetInt64(q)
		return
	}
	v.Mul(big.NewInt(l.A), big.NewInt(x))
	v.Add(v, big.NewInt(l.B))
	v.Div(v, big.NewInt(l.D))
}

// Only for at most six positions. Horner in y, then x within each row.
func shortBJ(out *big.Int, lo, hi int64, left, right Line, equal bool, yes, no polyBJ) {
	var y, z, value, row big.Int
	for x := lo; x < hi; x++ {
		ordinateBJ(&y, left, x)
		p := no
		if yes != no {
			ordinateBJ(&z, right, x)
			if cmp := y.Cmp(&z); cmp == 0 || !equal && cmp < 0 {
				p = yes
			}
		}
		if p == (polyBJ{p[0]}) {
			out.Add(out, big.NewInt(p[0]))
			continue
		}
		value.SetInt64(0)
		for j := 3; j >= 0; j-- {
			row.SetInt64(0)
			for degree := 3; degree >= j; degree-- {
				row.Mul(&row, big.NewInt(x))
				row.Add(&row, big.NewInt(p[degree*(degree+1)/2+j]))
			}
			value.Mul(&value, &y)
			value.Add(&value, &row)
		}
		out.Add(out, &value)
	}
}

// A charge independent of the rounded value needs just four power sums.
func prefixBJ(n int64, p polyBJ) *big.Int {
	total := new(big.Int).Mul(big.NewInt(n), big.NewInt(p[0]))
	if n <= 1 {
		return total
	}
	var tri, part big.Int
	tri.Mul(big.NewInt(n), big.NewInt(n-1))
	tri.Rsh(&tri, 1)
	total.Add(total, part.Mul(&tri, big.NewInt(p[1])))
	if p[3] != 0 {
		part.Mul(&tri, big.NewInt(2*n-1))
		part.Quo(&part, big.NewInt(3))
		total.Add(total, part.Mul(&part, big.NewInt(p[3])))
	}
	if p[6] != 0 {
		part.Mul(&tri, &tri)
		total.Add(total, part.Mul(&part, big.NewInt(p[6])))
	}
	return total
}

// Add one polynomial sum on x=start+step*i. The only non-unit step
// used is the reduced denominator, making the ordinate affine in i.
func addBJ(out *big.Int, n, start, step int64, l Line, p polyBJ, fourth Quartic) {
	if n == 0 || p == (polyBJ{}) {
		return
	}
	if p == (polyBJ{p[0]}) {
		var term big.Int
		out.Add(out, term.Mul(big.NewInt(n), big.NewInt(p[0])))
		return
	}
	if step == 1 && p == (polyBJ{0: p[0], 1: p[1], 3: p[3], 6: p[6]}) {
		out.Add(out, prefixBJ(start+n, p))
		if start != 0 {
			out.Sub(out, prefixBJ(start, p))
		}
		return
	}
	// The quartic terms only arise in strips longer than six.
	if n == 1 || step == 1 && n <= 6 {
		shortBJ(out, start, start+n, l, l, true, p, p)
		return
	}
	var store [15]big.Int
	var c [15]*big.Int
	for i, v := range p {
		c[i] = store[i].SetInt64(v)
	}
	b := big.NewInt(l.B)
	if start != 0 || step != 1 {
		k, s := big.NewInt(start), big.NewInt(step)
		var tmp big.Int
		b.Add(b, tmp.Mul(k, big.NewInt(l.A)))
		if step != 1 {
			b.Div(b, big.NewInt(l.D))
			l.D = 1
		}
		// Compose each fixed-y-power row with k+s*i by Horner.
		// Advancing in increasing degree preserves the next coefficient.
		// x-degree <= 3, |p| <= 64*10^6, so |c| < 10^54. The
		// unscaled intercept is bounded by 10^30+3*10^15.
		for j := 0; j < 4; j++ {
			for first := 3; first >= j; first-- {
				for degree := first; degree < 4; degree++ {
					i := degree*(degree+1)/2 + j
					next := c[i+degree+1]
					if next.Sign() == 0 {
						continue
					}
					c[i].Add(c[i], tmp.Mul(next, k))
					if step != 1 {
						next.Mul(next, s)
					}
				}
			}
		}
	}
	out.Add(out, fourth(n, l.A, b, l.D, c))
}

// H(x,t)-H(x,t-1)=12*p(x,t) for every integer t. The factor 12
// clears all denominators of the power sums through the cubic.
func primitiveBJ(p polyBJ) polyBJ {
	return polyBJ{
		2: 12*p[0] + 6*p[2] + 2*p[5],
		4: 12*p[1] + 6*p[4] + 2*p[8], 5: 6*(p[2]+p[5]) + 3*p[9],
		7: 12*p[3] + 6*p[7], 8: 6 * (p[4] + p[8]), 9: 4*p[5] + 6*p[9],
		11: 12 * p[6], 12: 6 * p[7], 13: 4 * p[8], 14: 3 * p[9],
	}
}

// On -1 < gap < 0 the right floor z is y or y-1. The scaled charge
// is 12*yes(x,y)-H(x,y)+H(x,z), where p=yes-no. For equality on
// 0 <= gap < 1 it is 12*no(x,y)+H(x,y)-H(x,z-1) since z=y or y+1.
// Both strips accept just the ties. Each needs at most two callbacks.
func stripBJ(out *big.Int, from, to int64, left, right Line, positive bool, yes, no polyBJ, fourth Quartic) {
	lo, hi := min(from, to), max(from, to)
	if lo == hi {
		return
	}
	if hi-lo <= 6 {
		shortBJ(out, lo, hi, left, right, true, yes, no)
		return
	}
	r := primitiveBJ(minusBJ(yes, no))
	base := yes
	if positive {
		base = no
		right.B -= right.D
		for i := range r {
			r[i] = -r[i]
		}
	}
	for i := range base {
		base[i] = 12*base[i] - r[i]
	}
	var both big.Int
	addBJ(&both, hi-lo, lo, 1, left, base, fourth)
	addBJ(&both, hi-lo, lo, 1, right, r, fourth)
	out.Add(out, both.Quo(&both, big.NewInt(12)))
}

// With parallel slopes, a phase change of one or D-1 singles out
// one residue per period. Solve for its first position directly.
func rareBJ(out *big.Int, n int64, left Line, gap int64, yes, no polyBJ, fourth Quartic) {
	d := left.D
	near := gap == 1 || gap == -1
	usual, rare := yes, no
	if !near {
		usual, rare = rare, usual
	}
	addBJ(out, n, 0, 1, left, usual, fourth)
	target := int64(0)
	if (gap > 0) == near {
		target = d - 1
	}
	den := big.NewInt(d)
	k := new(big.Int).ModInverse(big.NewInt(left.A), den)
	k.Mul(k, big.NewInt(target-left.B))
	first := k.Mod(k, den).Int64()
	if first < n {
		addBJ(out, (n-1-first)/d+1, first, d, left, minusBJ(rare, usual), fourth)
	}
}

// The unrounded right line minus the left is (rate*x+offset)/unit.
// Cross products use big.Int. For equal denominators the differences
// fit in int64 even after shifting the right line for strict comparison.
type gapBJ struct{ rate, offset, unit big.Int }

func (g *gapBJ) buildBJ(l, r Line) {
	if l.D == r.D {
		g.rate.SetInt64(r.A - l.A)
		g.offset.SetInt64(r.B - l.B)
		g.unit.SetInt64(l.D)
		return
	}
	d, e := big.NewInt(l.D), big.NewInt(r.D)
	var tmp big.Int
	g.rate.Mul(big.NewInt(r.A), d)
	g.rate.Sub(&g.rate, tmp.Mul(big.NewInt(l.A), e))
	g.offset.Mul(big.NewInt(r.B), d)
	g.offset.Sub(&g.offset, tmp.Mul(big.NewInt(l.B), e))
	g.unit.Mul(d, e)
}

// Boundary between gap numerators below t and those at least t.
// A falling gap traverses the boundaries from n back to zero. Parallel
// lines have already been handled using the reduced denominators.
func (g *gapBJ) cutBJ(n int64, t *big.Int) int64 {
	var q, d big.Int
	q.Sub(&g.offset, t)
	q.Div(&q, d.Abs(&g.rate))
	if g.rate.Sign() < 0 {
		q.Add(&q, big.NewInt(1))
	} else {
		q.Neg(&q)
	}
	if q.Sign() <= 0 {
		return 0
	}
	if !q.IsInt64() {
		return n
	}
	return min(n, q.Int64())
}

// pairedBJ uses at most five quartic sums, independent of n and the periods.
func pairedBJ(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	out := new(big.Int)
	if n == 0 {
		return out
	}
	var hit, miss polyBJ
	copy(hit[:], yes[:])
	copy(miss[:], no[:])
	if yes == no {
		addBJ(out, n, 0, 1, left, hit, fourth)
		return out
	}
	// Complement the charges, or shift the right floor down by one,
	// to leave just <= and ==. The weight always uses the left floor.
	if relation == ">" || relation == ">=" || relation == "!=" {
		hit, miss = miss, hit
	}
	if relation == "<" || relation == ">=" {
		right.B -= right.D
	}
	equal := relation == "==" || relation == "!="
	if n <= 6 {
		shortBJ(out, 0, n, left, right, equal, hit, miss)
		return out
	}
	left, right = reduceBJ(left, n), reduceBJ(right, n)
	if left.A == right.A && left.D == right.D {
		gap, d := right.B-left.B, left.D
		mag := max(gap, -gap)
		switch {
		case gap == 0 || !equal && gap > 0:
			addBJ(out, n, 0, 1, left, hit, fourth)
		case mag >= d:
			addBJ(out, n, 0, 1, left, miss, fourth)
		case mag == 1 || mag == d-1:
			rareBJ(out, n, left, gap, hit, miss, fourth)
		default:
			stripBJ(out, 0, n, left, right, gap > 0, hit, miss, fourth)
		}
		return out
	}

	var g gapBJ
	g.buildBJ(left, right)
	first, last := int64(0), n
	if g.rate.Sign() < 0 {
		first, last = n, 0
	}
	// If y is integral before rounding, y<=z iff the gap is nonnegative.
	// If z is integral, add unit-1 so the same test handles gap > -1.
	// In either case equality selects [0,unit) in the adjusted numerator.
	linear := left.D == 1 || right.D == 1
	if right.D == 1 {
		g.offset.Add(&g.offset, &g.unit)
		g.offset.Sub(&g.offset, big.NewInt(1))
	}
	mid := g.cutBJ(n, big.NewInt(0))
	a, b := mid, mid
	if !linear {
		a = g.cutBJ(n, new(big.Int).Sub(big.NewInt(1), &g.unit))
	}
	tail := hit
	if equal {
		b = g.cutBJ(n, &g.unit)
		if a != first && b != last {
			// Both exterior intervals reject. Pay the common charge
			// once, then correct only the region between them.
			addBJ(out, n, 0, 1, left, miss, fourth)
			hit, miss = minusBJ(hit, miss), polyBJ{}
		}
		tail = miss
	}
	addBJ(out, max(first, a)-min(first, a), min(first, a), 1, left, miss, fourth)
	addBJ(out, max(b, last)-min(b, last), min(b, last), 1, left, tail, fourth)
	if linear {
		addBJ(out, max(a, b)-min(a, b), min(a, b), 1, left, hit, fourth)
	} else {
		stripBJ(out, a, mid, left, right, false, hit, miss, fourth)
		stripBJ(out, mid, b, left, right, true, hit, miss, fourth)
	}
	return out
}
