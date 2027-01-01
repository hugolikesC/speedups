package main

import "math/big"

// Canonicalize each floor before comparing. An integral change per tick
// lets us bypass the ambiguous strips, even for some fractional slopes.
func normalizePairCJ(l Line, n int64) Line {
	g, t := l.D, l.A
	if t < 0 {
		t = -t
	}
	for t != 0 {
		g, t = t, g%t
	}
	if g > 1 {
		l.A /= g
		l.D /= g
		q := l.B / g
		if l.B%g < 0 {
			q--
		}
		l.B = q
	}
	if l.D > 1 && n <= l.D {
		// The remaining slope is coprime, so 0<r<D. Its floor
		// makes either no steps, all steps, or a genuine staircase.
		d := l.D
		r, b := (l.A%d+d)%d, (l.B%d+d)%d
		flat := (n - 1) <= (d-1-b)/r
		if flat || n-1 <= b/(d-r) {
			l.A, l.B, l.D = (l.A-r)/d, (l.B-b)/d, 1
			if !flat {
				l.A++
			}
		}
	}
	return l
}

// The gap V-U, in increasing order, has numerator lo+step*i, i<n.
// If either line is integral, instead arrange for floor(gap)=z-y.
type gapPairCJ struct {
	lo, step, scale big.Int
	reverse         bool
}

func (g *gapPairCJ) setPairCJ(l, r Line, n int64) {
	if l.D == r.D {
		g.lo.SetInt64(r.B - l.B)
		g.step.SetInt64(r.A - l.A)
		g.scale.SetInt64(l.D)
	} else {
		a, b := big.NewInt(l.D), big.NewInt(r.D)
		var tmp big.Int
		g.step.Mul(big.NewInt(r.A), a)
		g.step.Sub(&g.step, tmp.Mul(big.NewInt(l.A), b))
		g.lo.Mul(big.NewInt(r.B), a)
		g.lo.Sub(&g.lo, tmp.Mul(big.NewInt(l.B), b))
		g.scale.Mul(a, b)
	}
	if r.D == 1 {
		// -floor(m/d) = floor((d-1-m)/d).
		g.lo.Add(&g.lo, big.NewInt(l.D-1))
	}
	if g.step.Sign() < 0 {
		g.reverse = true
		g.step.Neg(&g.step)
		g.lo.Sub(&g.lo, new(big.Int).Mul(&g.step, big.NewInt(n-1)))
	}
}

// First index with gap > -1, gap >= 0, or gap >= 1 respectively.
func (g *gapPairCJ) cutPairCJ(which int, n int64) int64 {
	var diff big.Int
	switch which {
	case -1:
		diff.Add(&g.lo, &g.scale)
		diff.Sub(&diff, big.NewInt(1))
	case 0:
		diff.Set(&g.lo)
	case 1:
		diff.Sub(&g.lo, &g.scale)
	}
	if diff.Sign() >= 0 {
		return 0
	}
	if g.step.Sign() == 0 {
		return n
	}
	diff.Div(&diff, &g.step)
	if diff.BitLen() > 50 {
		return n
	}
	return min(n, -diff.Int64())
}

// Direct evaluation only for a bounded number of ticks. A short strip
// can be very far from zero, so both the positions and levels use big.Int.
func fewPairCJ(start, n int64, l, r Line, same bool, yes, no [10]int64) *big.Int {
	total := new(big.Int)
	var x, y, z, v, row big.Int
	for i := int64(0); i < n; i++ {
		x.SetInt64(start + i)
		y.Mul(&x, big.NewInt(l.A))
		y.Add(&y, big.NewInt(l.B)).Div(&y, big.NewInt(l.D))
		c := yes
		if yes != no {
			z.Mul(&x, big.NewInt(r.A))
			z.Add(&z, big.NewInt(r.B)).Div(&z, big.NewInt(r.D))
			cmp := y.Cmp(&z)
			if cmp > 0 || same && cmp != 0 {
				c = no
			}
		}
		v.SetInt64(c[9])
		for j := 2; j >= 0; j-- {
			row.SetInt64(c[6+j])
			for k := 2; k >= j; k-- {
				row.Mul(&row, &x).Add(&row, big.NewInt(c[k*(k+1)/2+j]))
			}
			v.Mul(&v, &y).Add(&v, &row)
		}
		total.Add(total, &v)
	}
	return total
}

// Prefix of a cubic in x, using the sums of the first three powers.
func prefixPairCJ(n int64, q *[4]big.Int) *big.Int {
	var t, s big.Int
	ans := new(big.Int).Mul(&q[0], big.NewInt(n))
	t.Mul(big.NewInt(n), big.NewInt(n-1))
	t.Rsh(&t, 1)
	ans.Add(ans, s.Mul(&q[1], &t))
	if q[2].Sign() != 0 {
		s.Mul(&t, big.NewInt(2*n-1))
		s.Quo(&s, big.NewInt(3))
		ans.Add(ans, s.Mul(&s, &q[2]))
	}
	if q[3].Sign() != 0 {
		s.Mul(&t, &t)
		ans.Add(ans, s.Mul(&s, &q[3]))
	}
	return ans
}

// Rebase x onto [0,n) so the caller pays for one sum per polynomial.
// The highest x power is three, even in a primitive. Before translation
// all coefficients are below 10^8. Afterward they are below 10^54.
// The new offset is bounded by 10^30+3*10^15.
func seriesPairCJ(start, n int64, l Line, c [15]int64, fourth Quartic) *big.Int {
	if c == [15]int64{} {
		return new(big.Int)
	}
	var values [15]big.Int
	var args [15]*big.Int
	for i, k := range c {
		args[i] = values[i].SetInt64(k)
	}
	b := big.NewInt(l.B)
	if start != 0 {
		var tmp big.Int
		x := big.NewInt(start)
		b.Add(b, tmp.Mul(x, big.NewInt(l.A)))
		// Repeated Horner shifts within each fixed power of the level.
		for _, row := range [][]int{{0, 1, 3, 6}, {2, 4, 7, 11}, {5, 8, 12}, {9, 13}} {
			for j := 1; j < len(row); j++ {
				for i := len(row) - 1; i >= j; i-- {
					v := args[row[i-1]]
					v.Add(v, tmp.Mul(x, args[row[i]]))
				}
			}
		}
	}
	return new(big.Int).Set(fourth(n, l.A, b, l.D, args))
}

type spansPairCJ struct {
	n           int64
	reverse     bool
	left, right Line
	fourth      Quartic
}

func (s *spansPairCJ) startPairCJ(i, j int64) int64 {
	if s.reverse {
		return s.n - j
	}
	return i
}

func (s *spansPairCJ) fixedPairCJ(i, j int64, c [10]int64) *big.Int {
	if i >= j || c == [10]int64{} {
		return new(big.Int)
	}
	start, n := s.startPairCJ(i, j), j-i
	l := s.left
	if n == 1 {
		return fewPairCJ(start, n, l, l, false, c, c)
	}
	pure := c[2]|c[4]|c[5]|c[7]|c[8]|c[9] == 0
	if !pure && l.D != 1 {
		var w [15]int64
		copy(w[:], c[:])
		return seriesPairCJ(start, n, l, w, s.fourth)
	}
	var q [4]big.Int
	if pure {
		for k, m := range [4]int{0, 1, 3, 6} {
			q[k].SetInt64(c[m])
		}
	} else {
		// Substitute y=A*x+B from highest to lowest power of y.
		var tmp big.Int
		for m := 3; m >= 0; m-- {
			for k := 3 - m; k >= 0; k-- {
				q[k].Mul(&q[k], big.NewInt(l.B))
				if k > 0 {
					q[k].Add(&q[k], tmp.Mul(&q[k-1], big.NewInt(l.A)))
				}
				q[k].Add(&q[k], big.NewInt(c[(k+m)*(k+m+1)/2+m]))
			}
		}
	}
	result := prefixPairCJ(start+n, &q)
	if start != 0 {
		result.Sub(result, prefixPairCJ(start, &q))
	}
	return result
}

func differencePairCJ(a, b [10]int64) [10]int64 {
	for i := range a {
		a[i] -= b[i]
	}
	return a
}

// In this strip z is y or y-1. F(x,t)-F(x,t-1)=12*(yes-no)(x,t).
// Therefore 12*yes(x,y)-F(x,y)+F(x,z) accounts for both alternatives.
// Fold the baseline into the left polynomial to save a third call.
func (s *spansPairCJ) stripPairCJ(i, j int64, positive bool, yes, no [10]int64) *big.Int {
	if i >= j {
		return new(big.Int)
	}
	start, n := s.startPairCJ(i, j), j-i
	r := s.right
	if positive {
		// For equality with gap in [0,1), z is y or y+1. Moving
		// it down one level and swapping outcomes gives the same rule.
		r.B -= r.D
		yes, no = no, yes
	}
	if n <= 2 {
		return fewPairCJ(start, n, s.left, r, false, yes, no)
	}
	d := differencePairCJ(yes, no)
	f := [15]int64{
		2: 12*d[0] + 6*d[2] + 2*d[5],
		4: 12*d[1] + 6*d[4] + 2*d[8], 5: 6*d[2] + 6*d[5] + 3*d[9],
		7: 12*d[3] + 6*d[7], 8: 6*d[4] + 6*d[8], 9: 4*d[5] + 6*d[9],
		11: 12 * d[6], 12: 6 * d[7], 13: 4 * d[8], 14: 3 * d[9],
	}
	var left [15]int64
	for k, v := range f {
		left[k] = -v
	}
	for k, v := range yes {
		left[k] += 12 * v
	}
	lv := seriesPairCJ(start, n, s.left, left, s.fourth)
	rv := seriesPairCJ(start, n, r, f, s.fourth)
	return lv.Add(lv, rv).Quo(lv, big.NewInt(12))
}

func pairedCJ(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	// Reduce the six relations to <= or ==. The right intercept
	// stays within twice 10^15 and never appears in the charge.
	same := relation == "==" || relation == "!="
	if relation == ">" || relation == ">=" || relation == "!=" {
		yes, no = no, yes
	}
	if relation == "<" || relation == ">=" {
		right.B -= right.D
	}
	if n <= 4 {
		return fewPairCJ(0, n, left, right, same, yes, no)
	}

	left = normalizePairCJ(left, n)
	s := spansPairCJ{n: n, left: left, fourth: fourth}
	if yes == no {
		return s.fixedPairCJ(0, n, yes)
	}
	s.right = normalizePairCJ(right, n)
	if left == s.right {
		return s.fixedPairCJ(0, n, yes)
	}
	// A reduced parallel slope visits each residue once per period.
	// Within a unit gap, exactly |B2-B1| residues cross a floor boundary.
	// A constant penalty per crossing then needs only one baseline sum.
	if left.A == s.right.A && left.D == s.right.D && n%left.D == 0 {
		shift := s.right.B - left.B
		if shift >= 0 && !same {
			return s.fixedPairCJ(0, n, yes)
		}
		if shift < 0 {
			shift = -shift
		}
		if shift >= left.D {
			return s.fixedPairCJ(0, n, no)
		}
		test := yes
		test[0] = no[0]
		if test == no {
			count := (n / left.D) * shift
			delta := new(big.Int).Mul(big.NewInt(count), big.NewInt(no[0]-yes[0]))
			return delta.Add(delta, s.fixedPairCJ(0, n, yes))
		}
	}
	var gap gapPairCJ
	gap.setPairCJ(left, s.right, n)
	s.reverse = gap.reverse
	mid := gap.cutPairCJ(0, n)
	end := n
	if same {
		end = gap.cutPairCJ(1, n)
	}

	// One integral line gives an exact comparison of a single floor.
	// Otherwise only the two open unit strips need a pair of sums.
	exact := left.D == 1 || s.right.D == 1
	begin := mid
	if !exact {
		begin = gap.cutPairCJ(-1, n)
	}
	if begin == end {
		return s.fixedPairCJ(0, n, no)
	}
	ans := new(big.Int)
	if begin > 0 && end < n {
		// Both tails choose no. Pay for it on the whole domain once,
		// then add only the difference on the interior.
		ans = s.fixedPairCJ(0, n, no)
		yes = differencePairCJ(yes, no)
		no = [10]int64{}
	} else if begin > 0 {
		ans = s.fixedPairCJ(0, begin, no)
	} else if end < n {
		ans = s.fixedPairCJ(end, n, no)
	}
	if exact {
		return ans.Add(ans, s.fixedPairCJ(mid, end, yes))
	}
	if begin < mid {
		ans.Add(ans, s.stripPairCJ(begin, mid, false, yes, no))
	}
	if mid < end {
		if same {
			ans.Add(ans, s.stripPairCJ(mid, end, true, yes, no))
		} else {
			ans.Add(ans, s.fixedPairCJ(mid, end, yes))
		}
	}
	return ans
}
