package main

import "math/big"

// A strip contains positions where the two floors can differ by at
// most one. The two intervals outside the strips have a fixed ordering.
// This path accumulates charges scaled by 12 until the final division.
// Two fixed intervals and two strips require at most six callback sums.
type bandsCI struct {
	left, right Line
	tie         *[10]int64
	sum         *big.Int
	fourth      Quartic
}

func floorCI(a, d int64) int64 {
	if a < 0 {
		return (a+1)/d - 1
	}
	return a / d
}

// A tiny direct path avoids setting up any arbitrary precision geometry.
// Each numerator is <= 32*10^15 in magnitude. With |y|<=2048 even the
// sum of absolute charges is <= 32*10*10^6*2048^3 < 2^62.
func tinyCI(n int64, l, r Line, gt, eq, lt *[10]int64) *big.Int {
	var sum int64
	for x := int64(0); x < n; x++ {
		y := floorCI(l.A*x+l.B, l.D)
		if y < -2048 || y > 2048 {
			return nil
		}
		z := floorCI(r.A*x+r.B, r.D)
		c := eq
		if y > z {
			c = gt
		} else if y < z {
			c = lt
		}
		sum += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
			y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
	}
	return big.NewInt(sum)
}

// An increment has only two possible values. For a given starting
// residue, count how many steps can stay on either affine trajectory.
func affineCI(a, d, phase, span int64) (int64, bool) {
	k := floorCI(a, d)
	r := a - k*d
	if r == 0 || span <= (d-1-phase)/r {
		return k, true
	}
	return k + 1, span <= phase/(d-r)
}

// Products by d in the reduction differ from the original A or B
// by less than d, so all are bounded in magnitude by 2*10^15.
func reduceCI(l Line, n int64) Line {
	u := floorCI(l.B, l.D)
	if k, ok := affineCI(l.A, l.D, l.B-u*l.D, n-1); ok {
		return Line{k, u, 1}
	}
	// A and D share g. Rounding B down to a multiple of g preserves
	// every floor and makes proportional slopes directly comparable.
	g, r := l.D, l.A%l.D
	if r < 0 {
		r = -r
	}
	for r != 0 {
		g, r = r, g%r
	}
	return Line{l.A / g, floorCI(l.B, g), l.D / g}
}

func crossCI(a, b, c, d int64) *big.Int {
	var t big.Int
	z := new(big.Int).Mul(big.NewInt(a), big.NewInt(b))
	return z.Sub(z, t.Mul(big.NewInt(c), big.NewInt(d)))
}

// First i in [0,n) for which a*i+b >= threshold, or n. Here a>=0.
// Clamp to n before converting an arbitrarily large crossing to int64.
func cutCI(n int64, a, b, threshold *big.Int) int64 {
	if b.Cmp(threshold) >= 0 {
		return 0
	}
	if a.Sign() == 0 {
		return n
	}
	var q big.Int
	q.Sub(b, threshold)
	if q.IsInt64() && a.IsInt64() {
		return -max(-n, floorCI(q.Int64(), a.Int64()))
	}
	q.Div(&q, a)
	if q.BitLen() > 50 {
		return n
	}
	return min(n, -q.Int64())
}

func originCI(l Line, x int64) *big.Int {
	b := new(big.Int).Mul(big.NewInt(l.A), big.NewInt(x))
	return b.Add(b, big.NewInt(l.B))
}

// Translate x to i+lo by repeated synthetic division, independently
// for each power of t. No x^4 term occurs, so with |w|<10^8 the new
// coefficients are below 10^54 and each translated offset below 2*10^30.
func (s bandsCI) addCI(lo, hi int64, l Line, w [15]int64) {
	if w == [15]int64{w[0]} {
		var term big.Int
		s.sum.Add(s.sum, term.Mul(big.NewInt(hi-lo), big.NewInt(w[0])))
		return
	}
	var coeff [15]big.Int
	var ptr [15]*big.Int
	for i, v := range w {
		ptr[i] = coeff[i].SetInt64(v)
	}
	if lo != 0 {
		x := big.NewInt(lo)
		var part big.Int
		for t := 0; t < 4; t++ {
			for bottom := t; bottom < 4; bottom++ {
				for j := 3; j >= bottom; j-- {
					i := j*(j+1)/2 + t
					src := ptr[i+j+1]
					if src.Sign() != 0 {
						ptr[i].Add(ptr[i], part.Mul(src, x))
					}
				}
			}
		}
	}
	v := s.fourth(hi-lo, l.A, originCI(l, lo), l.D, ptr)
	s.sum.Add(s.sum, v)
}

// At a single crossing, Horner evaluation avoids both translations.
func (s bandsCI) pointCI(x int64, c *[10]int64, compare bool) {
	y := originCI(s.left, x)
	y.Div(y, big.NewInt(s.left.D))
	if compare {
		z := originCI(s.right, x)
		if z.Div(z, big.NewInt(s.right.D)).Cmp(y) == 0 {
			c = s.tie
		}
	}
	var row, v big.Int
	for t := 3; t >= 0; t-- {
		row.SetInt64(12 * c[6+t])
		for j := 2; j >= t; j-- {
			row.Mul(&row, big.NewInt(x))
			row.Add(&row, big.NewInt(12*c[j*(j+1)/2+t]))
		}
		v.Mul(&v, y)
		v.Add(&v, &row)
	}
	s.sum.Add(s.sum, &v)
}

func (s bandsCI) plainCI(lo, hi int64, c *[10]int64) {
	if hi <= lo || *c == [10]int64{} {
		return
	}
	if hi == lo+1 {
		s.pointCI(lo, c, false)
		return
	}
	var w [15]int64
	for j, v := range c {
		w[j] = 12 * v
	}
	s.addCI(lo, hi, s.left, w)
}

// If a floor is affine, only the other line has to be compared
// against it. Equality in the strip becomes a single inequality.
// The local intercept and products with divisors can exceed int64.
func (s bandsCI) linearCI(lo, hi int64, l, r Line, high bool, other *[10]int64) bool {
	m := hi - lo
	if m > l.D { // Nonintegral reduced slope, a full period of increments.
		return false
	}
	var v, rem big.Int
	v.DivMod(originCI(l, lo), big.NewInt(l.D), &rem)
	k, ok := affineCI(l.A, l.D, rem.Int64(), m-1)
	if !ok {
		return false
	}
	// The other line minus the integral one, times r.D.
	g := crossCI(r.A, 1, k, r.D)
	h := originCI(r, lo)
	h.Sub(h, rem.Mul(&v, big.NewInt(r.D)))
	if !high {
		// Low floor equals high iff high's numerator is below
		// the next level of the low floor.
		g.Neg(g)
		h.Sub(big.NewInt(r.D-1), h)
	}
	first, last := other, s.tie
	if g.Sign() < 0 {
		g.Neg(g)
		h.Sub(big.NewInt(-1), h)
		first, last = last, first
	}
	p := lo + cutCI(m, g, h, new(big.Int))
	s.plainCI(lo, p, first)
	s.plainCI(p, hi, last)
	return true
}

// In this strip z=y or z=y-side. A polynomial primitive W satisfies
// W(x,y)-W(x,y-side)=12*(tie-other)(x,y), even at negative y.
// Thus 12*tie(x,y)-W(x,y)+W(x,z) charges the requested branch.
// Taking differences before integration removes common high powers.
func (s bandsCI) bandCI(lo, hi, side int64, other *[10]int64) {
	if lo >= hi {
		return
	}
	if hi-lo <= 2 {
		for i := lo; i < hi; i++ {
			s.pointCI(i, other, true)
		}
		return
	}
	if s.linearCI(lo, hi, s.left, s.right, side > 0, other) ||
		s.linearCI(lo, hi, s.right, s.left, side < 0, other) {
		return
	}
	var d [10]int64
	for i, v := range s.tie {
		d[i] = side * (v - other[i])
	}
	f := 6 * side
	z := [15]int64{2: 12*d[0] + f*d[2] + 2*d[5],
		4: 12*d[1] + f*d[4] + 2*d[8], 5: 6*d[2] + f*d[5] + 3*d[9],
		7: 12*d[3] + f*d[7], 8: 6*d[4] + f*d[8], 9: 4*d[5] + f*d[9],
		11: 12 * d[6], 12: 6 * d[7], 13: 4 * d[8], 14: 3 * d[9]}
	var y [15]int64
	for i, k := range z {
		y[i] = -k
	}
	for i, v := range s.tie {
		y[i] += 12 * v
	}
	s.addCI(lo, hi, s.left, y)
	s.addCI(lo, hi, s.right, z)
}

// When reduced slopes coincide, the starting residues visit every
// class exactly once per period. A constant premium is then immediate
// for whole periods, even when the common charge is cubic.
func (s bandsCI) premiumCI(n int64, other *[10]int64) bool {
	if n%s.left.D != 0 {
		return false
	}
	for i := 1; i < 10; i++ {
		if s.tie[i] != other[i] {
			return false
		}
	}
	gap := s.left.B - s.right.B
	if gap < 0 {
		gap = -gap
	}
	count := min(gap, s.left.D) * (n / s.left.D)
	s.plainCI(0, n, s.tie)
	var delta big.Int
	s.sum.Add(s.sum, delta.Mul(big.NewInt(count), big.NewInt(12*(other[0]-s.tie[0]))))
	return true
}

func pairedCI(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	if n == 0 || yes == [10]int64{} && no == [10]int64{} {
		return new(big.Int)
	}
	first, tie, last := &no, &no, &no
	if relation == ">" || relation == ">=" || relation == "!=" {
		first = &yes
	}
	if relation == "==" || relation == "<=" || relation == ">=" {
		tie = &yes
	}
	if relation == "<" || relation == "<=" || relation == "!=" {
		last = &yes
	}
	if n <= 32 {
		if v := tinyCI(n, left, right, first, tie, last); v != nil {
			return v
		}
	}
	left, right = reduceCI(left, n), reduceCI(right, n)
	sum := new(big.Int)
	s := bandsCI{left, right, tie, sum, fourth}
	scale := big.NewInt(12)
	if yes == no || left == right {
		s.plainCI(0, n, tie)
		return sum.Quo(sum, scale)
	}

	// T = A*x+B is the real-valued difference times both divisors.
	// Orient it to be nondecreasing. The first side then means
	// T<0, and side records which original floor is higher there.
	a := crossCI(right.A, left.D, left.A, right.D)
	b := crossCI(right.B, left.D, left.B, right.D)
	unit := new(big.Int).Mul(big.NewInt(left.D), big.NewInt(right.D))
	side := int64(1)
	l, r := left, right
	if a.Sign() < 0 {
		a.Neg(a)
		b.Neg(b)
		side = -1
		first, last = last, first
		l, r = r, l
	}
	var zero big.Int
	negative := new(big.Int).Sub(big.NewInt(1), unit)
	if a.Sign() == 0 {
		other := last
		if b.Sign() < 0 {
			other = first
		}
		if other != tie && s.premiumCI(n, other) {
			return sum.Quo(sum, scale)
		}
	}

	if l.D == 1 || r.D == 1 {
		// Integer left schedule ties precisely for 0 <= T < unit.
		// Integer right schedule ties precisely for -unit < T <= 0.
		lower, upper := &zero, unit
		if l.D != 1 {
			lower, upper = negative, big.NewInt(1)
		}
		lo, hi := int64(0), n
		if first != tie {
			lo = cutCI(n, a, b, lower)
		}
		if last != tie {
			hi = cutCI(n, a, b, upper)
		}
		s.plainCI(0, lo, first)
		s.plainCI(lo, hi, tie)
		s.plainCI(hi, n, last)
	} else {
		mid := cutCI(n, a, b, &zero)
		if first == tie {
			s.plainCI(0, mid, tie)
		} else if mid > 0 {
			lo := cutCI(n, a, b, negative)
			s.plainCI(0, lo, first)
			s.bandCI(lo, mid, side, first)
		}
		if last == tie {
			s.plainCI(mid, n, tie)
		} else if mid < n {
			hi := cutCI(n, a, b, unit)
			s.bandCI(mid, hi, -side, last)
			s.plainCI(hi, n, last)
		}
	}
	return sum.Quo(sum, scale)
}
