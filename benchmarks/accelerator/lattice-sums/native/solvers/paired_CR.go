package main

import "math/big"

// Express each floor in lowest terms. If the residual after subtracting
// the closest integer slope stays in one cell, the whole run is affine.
func reduceCR(l Line, n int64) Line {
	a, b, d := l.A, l.B, l.D
	if d == 1 {
		return l
	}
	if n <= d {
		r, v := a%d, b%d
		if 2*r > d {
			r -= d
		} else if 2*r < -d {
			r += d
		}
		if v < 0 {
			v += d
		}
		// The division test avoids a product as large as 10^30.
		if -r <= v/(n-1) && r <= (d-1-v)/(n-1) {
			return Line{(a - r) / d, (b - v) / d, 1}
		}
	}
	g, r := max(a, -a), d
	for r != 0 {
		g, r = r, g%r
	}
	// Discarding the fraction in b/g preserves every floor.
	if g > 1 {
		return Line{a / g, floorCR(b, g), d / g}
	}
	return l
}

func floorCR(v, d int64) int64 {
	q := v / d
	if v%d < 0 {
		q--
	}
	return q
}

func minusCR(a, b [10]int64) [10]int64 {
	for i := range a {
		a[i] -= b[i]
	}
	return a
}

func levelCR(l Line, x int64) *big.Int {
	v := new(big.Int).Mul(big.NewInt(l.A), big.NewInt(x))
	return v.Add(v, big.NewInt(l.B)).Div(v, big.NewInt(l.D))
}

func pointCR(c [10]int64, x int64, y *big.Int) *big.Int {
	// Even a difference of two charges fits here. The four cubic
	// terms together contribute at most 8*10^18, lower terms <10^15.
	if x <= 10000 && y.IsInt64() && y.Int64() >= -10000 && y.Int64() <= 10000 {
		t := y.Int64()
		return big.NewInt(c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
			t*(c[2]+x*(c[4]+x*c[7])+t*(c[5]+x*c[8]+t*c[9])))
	}
	var row big.Int
	answer := new(big.Int)
	for j := 3; j >= 0; j-- {
		row.SetInt64(c[6+j])
		for k := 2; k >= j; k-- {
			row.Mul(&row, big.NewInt(x)).Add(&row, big.NewInt(c[k*(k+1)/2+j]))
		}
		answer.Mul(answer, y).Add(answer, &row)
	}
	return answer
}

// Accumulate twelve times the answer so no primitive needs fractions.
type tallyCR struct {
	total  big.Int
	fourth Quartic
}

func (s *tallyCR) addCR(v *big.Int) {
	s.total.Add(&s.total, v.Mul(v, big.NewInt(12)))
}

// A cubic on an arithmetic progression has a cubic Newton expansion.
// Its j-th difference at zero multiplies binomial(n,j+1) in the sum.
// At most four samples, with x <= 4*10^15 even when extrapolating.
func (s *tallyCR) progressionCR(n, x, dx int64, y *big.Int, dy int64, c [10]int64) {
	var p [4]*big.Int
	for i := int64(0); i < min(n, 4); i++ {
		p[i] = pointCR(c, x, y)
		if n < 4 {
			s.addCR(p[i])
		}
		x += dx
		y.Add(y, big.NewInt(dy))
	}
	if n < 4 {
		return
	}
	for j := 1; j <= 3; j++ {
		for k := 3; k >= j; k-- {
			p[k].Sub(p[k], p[k-1])
		}
	}
	v := p[3].Rsh(p[3], 1) // third difference is a multiple of six
	for j := 2; j >= 0; j-- {
		v.Mul(v, big.NewInt(n-int64(j+1)))
		v.Add(v, p[j].Mul(p[j], big.NewInt([3]int64{12, 6, 2}[j])))
	}
	s.total.Add(&s.total, v.Mul(v, big.NewInt(n)))
}

// Shift x by lo for one callback per segment. No x^4 term occurs,
// so the largest shift power is lo^3. Input coefficients here are
// bounded by 64*10^6, shifted coefficients by 10^54, offsets by 2*10^30.
func (s *tallyCR) edgeCR(lo, hi int64, l Line, c [15]int64) {
	if c == [15]int64{} {
		return
	}
	var data [15]big.Int
	var args [15]*big.Int
	for i, v := range c {
		args[i] = data[i].SetInt64(v)
	}
	b := big.NewInt(l.B)
	if lo != 0 {
		t := big.NewInt(lo)
		var tmp big.Int
		b.Add(b, tmp.Mul(big.NewInt(l.A), t))
		// Translate each polynomial in x by repeated adjacent additions.
		for j := 0; j < 4; j++ {
			degree := min(3, 4-j)
			for k := degree - 1; k >= 0; k-- {
				for i := k; i < degree; i++ {
					h := i + j
					m := h*(h+1)/2 + j
					args[m].Add(args[m], tmp.Mul(args[m+h+1], t))
				}
			}
		}
	}
	s.total.Add(&s.total, s.fourth(hi-lo, l.A, b, l.D, args))
}

func (s *tallyCR) plainCR(lo, hi int64, l Line, c [10]int64) {
	if hi <= lo || c == [10]int64{} {
		return
	}
	if c == [10]int64{c[0]} {
		s.total.Add(&s.total, new(big.Int).Mul(big.NewInt(hi-lo), big.NewInt(12*c[0])))
		return
	}
	if c[2]|c[4]|c[5]|c[7]|c[8]|c[9] == 0 {
		l = Line{0, 0, 1}
	}
	if l.D == 1 {
		s.progressionCR(hi-lo, lo, 1, levelCR(l, lo), l.A, c)
		return
	}
	if hi-lo <= 3 {
		for x := lo; x < hi; x++ {
			s.addCR(pointCR(c, x, levelCR(l, x)))
		}
		return
	}
	var scaled [15]int64
	for i, v := range c {
		scaled[i] = 12 * v
	}
	s.edgeCR(lo, hi, l, scaled)
}

// Here z-y is either zero or sign. Construct H with
// H(x,y+sign)-H(x,y) = 12*delta(x,y), valid for signed y.
// The sum of (12*base-H)(x,y) and H(x,z) selects the right charge.
func (s *tallyCR) bandCR(lo, hi, sign int64, l, r Line, base, delta [10]int64) {
	if lo >= hi {
		return
	}
	if hi-lo <= 3 {
		for x := lo; x < hi; x++ {
			y := levelCR(l, x)
			c := base
			if y.Cmp(levelCR(r, x)) != 0 {
				for i, v := range delta {
					c[i] += v
				}
			}
			s.addCR(pointCR(c, x, y))
		}
		return
	}
	d := delta
	h := [15]int64{
		2: sign*(12*d[0]+2*d[5]) - 6*d[2], 4: sign*(12*d[1]+2*d[8]) - 6*d[4],
		5: sign*(6*d[2]+3*d[9]) - 6*d[5], 7: sign*12*d[3] - 6*d[7],
		8: sign*6*d[4] - 6*d[8], 9: sign*4*d[5] - 6*d[9],
		11: sign * 12 * d[6], 12: sign * 6 * d[7], 13: sign * 4 * d[8], 14: sign * 3 * d[9],
	}
	var first [15]int64
	for i, v := range h {
		first[i] = -v
	}
	for i, v := range base {
		first[i] += 12 * v
	}
	s.edgeCR(lo, hi, l, first)
	s.edgeCR(lo, hi, r, h)
}

// For equal reduced slopes, shifting the intercept by one changes
// only a single residue of a*x+b. A shift by d-1 selects its complement.
// Solve the congruence once and sum over the resulting progression.
func (s *tallyCR) residueCR(n int64, l Line, diff int64, yes, no [10]int64) {
	if diff != 1 && diff != -1 {
		diff, yes, no = -diff, no, yes
	}
	s.plainCR(0, n, l, no)
	target := -l.B
	if diff > 0 {
		target--
	}
	d := big.NewInt(l.D)
	inv := new(big.Int).ModInverse(big.NewInt(l.A), d)
	x := inv.Mul(inv, big.NewInt(target)).Mod(inv, d).Int64()
	if x < n {
		s.progressionCR(1+(n-1-x)/l.D, x, l.D, levelCR(l, x), l.A, minusCR(yes, no))
	}
}

func (s *tallyCR) runCR(n int64, l Line, rel string, r Line, yes, no [10]int64) {
	// Convert to a strict difference in the chosen direction, or
	// either direction for inequality. Ties now always receive no.
	if rel == "<=" || rel == ">=" || rel == "==" {
		yes, no = no, yes
	}
	side := int64(0)
	switch rel {
	case "<", ">=":
		side = 1
	case ">", "<=":
		side = -1
	}
	if n <= 3 {
		for x := int64(0); x < n; x++ {
			y, z := floorCR(l.A*x+l.B, l.D), floorCR(r.A*x+r.B, r.D)
			c := no
			if (side >= 0 && z > y) || (side <= 0 && z < y) {
				c = yes
			}
			s.addCR(pointCR(c, x, big.NewInt(y)))
		}
		return
	}
	l = reduceCR(l, n)
	if yes == no {
		s.plainCR(0, n, l, no)
		return
	}
	r = reduceCR(r, n)
	if l.A == r.A && l.D == r.D {
		diff := r.B - l.B
		if diff == 0 || side*diff < 0 {
			s.plainCR(0, n, l, no)
		} else if diff >= l.D || diff <= -l.D {
			s.plainCR(0, n, l, yes)
		} else if diff == 1 || diff == -1 || diff == l.D-1 || diff == 1-l.D {
			s.residueCR(n, l, diff, yes, no)
		} else {
			s.bandCR(0, n, int64(big.NewInt(diff).Sign()), l, r, no, minusCR(yes, no))
		}
		return
	}

	// Orient the exact unrounded gap G to increase, in units 1/(d*r).
	// G=unit*sign*(z-y)+error with up-unit <= error <= unit-down,
	// by the two ranges of integer remainders. Thus both outer parts
	// are settled and the middle needs at most two one-level bands.
	d, e := big.NewInt(l.D), big.NewInt(r.D)
	cross := func(a, b int64) *big.Int {
		v := new(big.Int).Mul(big.NewInt(a), d)
		return v.Sub(v, new(big.Int).Mul(big.NewInt(b), e))
	}
	gap, step, unit := cross(r.B, l.B), cross(r.A, l.A), new(big.Int).Mul(d, e)
	sign, up, down := int64(1), r.D, l.D
	if step.Sign() < 0 {
		gap.Neg(gap)
		step.Neg(step)
		sign, up, down, side = -1, down, up, -side
	}
	last := new(big.Int).Mul(step, big.NewInt(n-1))
	last.Add(last, gap)
	if gap.Cmp(big.NewInt(-down)) > 0 && last.Cmp(big.NewInt(up)) < 0 {
		s.plainCR(0, n, l, no)
		return
	}
	cut := func(t *big.Int) int64 {
		if gap.Cmp(t) >= 0 {
			return 0
		}
		if last.Cmp(t) < 0 {
			return n
		}
		// This crossing is strictly inside (0,n), so it fits int64.
		v := new(big.Int).Sub(t, gap)
		v.Sub(v, big.NewInt(1))
		return 1 + v.Quo(v, step).Int64()
	}
	start, stop := big.NewInt(up), big.NewInt(1-down)
	if side <= 0 {
		start.Sub(start, unit)
	}
	if side >= 0 {
		stop.Add(stop, unit)
	}
	lo, hi := cut(start), cut(stop)
	before, after, base := yes, yes, no
	if side > 0 {
		before = no
	} else if side < 0 {
		after = no
	}
	delta := minusCR(yes, no)
	if side == 0 && lo > 0 && hi < n {
		s.plainCR(0, n, l, yes)
		base = minusCR(no, yes)
	} else {
		s.plainCR(0, lo, l, before)
		s.plainCR(hi, n, l, after)
	}
	if lo == hi {
		return
	}
	if l.D == 1 || r.D == 1 {
		s.plainCR(lo, hi, l, base)
		return
	}
	neg, pos := lo, lo
	if side < 0 {
		neg, pos = hi, hi
	} else if side == 0 {
		neg, pos = cut(big.NewInt(1-down)), cut(big.NewInt(up))
		// Skip free ties. Otherwise absorb them into the longer band
		// so the short one may fit the direct cutoff or disappear.
		if neg == lo && pos == hi {
			s.plainCR(lo, hi, l, base)
			return
		}
		if base != [10]int64{} {
			if neg-lo <= hi-pos {
				pos = neg
			} else {
				neg = pos
			}
		}
	}
	s.bandCR(lo, neg, -sign, l, r, base, delta)
	s.bandCR(pos, hi, sign, l, r, base, delta)
}

func pairedCR(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	s := tallyCR{fourth: fourth}
	s.runCR(n, left, relation, right, yes, no)
	return new(big.Int).Quo(&s.total, big.NewInt(12))
}
