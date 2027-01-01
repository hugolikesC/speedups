package main

import "math/big"

func floorBU(b, d int64) int64 {
	if b < 0 {
		return -1 - (-1-b)/d
	}
	return b / d
}

// Divide out the slope's common factor, flooring the offset first.
// This preserves every sample and makes parallel slopes identical.
func reduceBU(l Line, n int64) Line {
	a, d := l.A, l.D
	if a < 0 {
		a = -a
	}
	for a != 0 {
		d, a = a, d%a
	}
	if d > 1 {
		l = Line{l.A / d, floorBU(l.B, d), l.D / d}
	}
	// A finite schedule can be affine even with a nonintegral slope.
	// Remove either adjacent integer slope and check the residual at
	// both endpoints. It is monotone, so all intermediate samples fit.
	if n <= l.D {
		step, offset := l.A%l.D, l.B%l.D
		if step < 0 {
			step += l.D
		}
		if offset < 0 {
			offset += l.D
		}
		if step <= (l.D-1-offset)/(n-1) {
			return Line{floorBU(l.A, l.D), floorBU(l.B, l.D), 1}
		}
		if l.D-step <= offset/(n-1) {
			return Line{floorBU(l.A, l.D) + 1, floorBU(l.B, l.D), 1}
		}
	}
	return l
}

// Crossover of the unrounded schedules. When either is integral,
// floor(gap/scale) is exactly z-y, so ties form a single interval.
func splitPairBU(n int64, left, right Line, neg, pos bool) (lo, mid, hi int64, flip bool) {
	var slope, b, scale, t big.Int
	affine := left.D == 1 || right.D == 1
	if left.D == right.D {
		slope.SetInt64(right.A - left.A)
		b.SetInt64(right.B - left.B)
		scale.SetInt64(left.D)
	} else if max(left.D, right.D, left.A, -left.A, right.A, -right.A,
		left.B, -left.B, right.B, -right.B) < 1<<31 {
		// Twice the square of a 31-bit magnitude still fits in int64.
		slope.SetInt64(right.A*left.D - left.A*right.D)
		b.SetInt64(right.B*left.D - left.B*right.D)
		scale.SetInt64(left.D * right.D)
	} else {
		d, r := big.NewInt(left.D), big.NewInt(right.D)
		slope.Mul(big.NewInt(right.A), d)
		slope.Sub(&slope, t.Mul(big.NewInt(left.A), r))
		b.Mul(big.NewInt(right.B), d)
		b.Sub(&b, t.Mul(big.NewInt(left.B), r))
		scale.Mul(d, r)
	}
	if right.D == 1 && left.D != 1 {
		b.Add(&b, big.NewInt(left.D-1))
	}
	one := big.NewInt(1)
	flip = slope.Sign() < 0
	if flip {
		neg, pos = pos, neg
		slope.Neg(&slope)
		b.Neg(&b)
		if affine {
			b.Add(&b, &scale).Sub(&b, one)
		}
	}

	// First x where slope*x+b >= threshold, clipped to [0,n].
	cutBU := func(threshold *big.Int) int64 {
		if b.Cmp(threshold) >= 0 {
			return 0
		}
		if slope.Sign() == 0 {
			return n
		}
		var q big.Int
		q.Sub(&b, threshold).Div(&q, &slope)
		if q.IsInt64() && q.Int64() > -n {
			return -q.Int64()
		}
		return n
	}
	if affine {
		lo, hi = 0, n
		if neg {
			lo = cutBU(big.NewInt(0))
		}
		if pos {
			hi = cutBU(&scale)
		}
		return lo, lo, hi, flip
	}
	// Outside the active strips the ordering is certain. Include gap
	// zero in the positive strip only when both signs are needed.
	if neg {
		mid = cutBU(big.NewInt(0))
	} else {
		mid = cutBU(one)
	}
	lo, hi = mid, mid
	if neg {
		lo = cutBU(t.Sub(one, &scale))
	}
	if pos {
		hi = cutBU(&scale)
	}
	return lo, mid, hi, flip
}

// Evaluate only a bounded number of samples, even for a strip starting
// close to 10^15. Horner's rule runs independently along each axis.
func fewBU(lo, hi int64, l, r Line, neg, pos bool, e, o [10]int64) *big.Int {
	// Up to six samples with |x|,|y| <= 4096 and weights <= 2*10^6
	// have absolute sum <= 60*2*10^6*4096^3 < 2^63. Both schedule
	// numerators at x < 4096 have magnitude <= 4096*10^15.
	if hi <= 4096 {
		var sum int64
		for i := lo; i < hi; i++ {
			y := floorBU(l.A*i+l.B, l.D)
			if y < -4096 || y > 4096 {
				break
			}
			z := floorBU(r.A*i+r.B, r.D)
			c := e
			if neg && z < y || pos && z > y {
				c = o
			}
			sum += c[0] + i*(c[1]+i*(c[3]+i*c[6])) + y*(c[2]+i*(c[4]+i*c[7])+y*(c[5]+i*c[8]+y*c[9]))
			if i+1 == hi {
				return big.NewInt(sum)
			}
		}
	}
	total := new(big.Int)
	var x, y, z, t, row, value big.Int
	for i := lo; i < hi; i++ {
		x.SetInt64(i)
		y.Mul(&x, big.NewInt(l.A)).Add(&y, big.NewInt(l.B)).Div(&y, big.NewInt(l.D))
		z.Mul(&x, big.NewInt(r.A)).Add(&z, big.NewInt(r.B)).Div(&z, big.NewInt(r.D))
		c := e
		order := z.Cmp(&y)
		if neg && order < 0 || pos && order > 0 {
			c = o
		}
		if c == [10]int64{} {
			continue
		}
		value.SetInt64(0)
		for j := 3; j >= 0; j-- {
			row.SetInt64(c[6+j])
			for k := 2; k >= j; k-- {
				row.Mul(&row, &x).Add(&row, t.SetInt64(c[k*(k+1)/2+j]))
			}
			value.Mul(&value, &y).Add(&value, &row)
		}
		total.Add(total, &value)
	}
	return total
}

// For y=m*x+b, start with sums of x^k on [lo,hi). Each update
// replaces the current moments with those for one higher power of y.
func linearBU(lo, hi, m, b int64, c [10]int64) *big.Int {
	n := hi - lo
	ans := new(big.Int).Mul(big.NewInt(n), big.NewInt(c[0]))
	if c == [10]int64{c[0]} {
		return ans
	}
	var s [4]big.Int
	var t big.Int
	s[0].SetInt64(n)
	s[1].Mul(&s[0], big.NewInt(lo+hi-1)).Rsh(&s[1], 1)
	s[2].Mul(big.NewInt(n-1), big.NewInt(2*n-1))
	s[2].Mul(&s[2], &s[0]).Quo(&s[2], big.NewInt(6))
	t.Mul(big.NewInt(lo), big.NewInt(hi-1))
	s[2].Add(&s[2], t.Mul(&t, &s[0]))
	s[3].Mul(big.NewInt(hi-1), big.NewInt(hi))
	s[3].Add(&s[3], t.Mul(big.NewInt(lo), big.NewInt(lo-1)))
	s[3].Mul(&s[3], &s[1]).Rsh(&s[3], 1)
	for j := 0; j <= 3; j++ {
		if j > 0 && m == 0 && b == 0 {
			break
		}
		for i := 0; i <= 3-j; i++ {
			if j > 0 {
				t.Mul(&s[i], big.NewInt(b))
				s[i].Mul(&s[i+1], big.NewInt(m)).Add(&s[i], &t)
			}
			k := (i+j)*(i+j+1)/2 + j
			if k != 0 && c[k] != 0 {
				ans.Add(ans, t.Mul(big.NewInt(c[k]), &s[i]))
			}
		}
	}
	return ans
}

// Substitute x=start+i. Binomial updates act only on x, whose degree
// is at most three. All translated weights are below 10^54.
func translatePairBU(c [15]int64, start int64) [15]*big.Int {
	var cells [15]big.Int
	var w [15]*big.Int
	for i, a := range c {
		w[i] = cells[i].SetInt64(a)
	}
	if start != 0 {
		x := big.NewInt(start)
		var t big.Int
		for _, p := range [...][2]int{
			{3, 6}, {1, 3}, {0, 1}, {3, 6}, {1, 3}, {3, 6},
			{7, 11}, {4, 7}, {2, 4}, {7, 11}, {4, 7}, {7, 11},
			{8, 12}, {5, 8}, {8, 12}, {9, 13},
		} {
			if w[p[1]].Sign() != 0 {
				w[p[0]].Add(w[p[0]], t.Mul(x, w[p[1]]))
			}
		}
	}
	return w
}

func sumPairBU(lo, hi int64, l Line, w [15]*big.Int, fourth Quartic) *big.Int {
	b := big.NewInt(l.B)
	if lo != 0 {
		var t big.Int
		b.Add(b, t.Mul(big.NewInt(l.A), big.NewInt(lo)))
	}
	return fourth(hi-lo, l.A, b, l.D, w)
}

func plainBU(lo, hi int64, l Line, c [10]int64, fourth Quartic) *big.Int {
	if lo == hi || c == [10]int64{} {
		return new(big.Int)
	}
	if c == [10]int64{c[0], c[1], 0, c[3], 0, 0, c[6]} {
		return linearBU(lo, hi, 0, 0, c)
	}
	if l.D == 1 {
		return linearBU(lo, hi, l.A, l.B, c)
	}
	if hi-lo <= 2 {
		return fewBU(lo, hi, l, l, false, false, c, c)
	}
	var p [15]int64
	copy(p[:], c[:])
	return sumPairBU(lo, hi, l, translatePairBU(p, lo), fourth)
}

// In a strip z differs from y by at most one. Write E for the tie
// fee and O for the other fee. H(t)-H(t-1)=12(E-O)(x,t). Then
//
//	negative gap: fee = E + (H(z)-H(y))/12
//	positive gap: fee = O + (H(y)-H(z-1))/12.
//
// Fold the base fee into the first polynomial. If the other fee is
// zero we can use H(y-1) instead, sharing the translated weights.
func stripBU(lo, hi int64, positive bool, l, r Line, e, o [10]int64, h [15]int64, fourth Quartic) *big.Int {
	if hi-lo <= 3 {
		return fewBU(lo, hi, l, r, true, true, e, o)
	}
	scale := int64(-12)
	if positive {
		e, o = o, e
		scale = 12
		r.B -= r.D
	}
	w := translatePairBU(h, lo)
	g := w
	if e != [10]int64{} {
		if o == [10]int64{} {
			l.B -= l.D
		} else {
			for i, v := range e {
				h[i] += scale * v
			}
			g = translatePairBU(h, lo)
		}
	}
	total := sumPairBU(lo, hi, l, g, fourth)
	total.Sub(total, sumPairBU(lo, hi, r, w, fourth))
	return total.Quo(total, big.NewInt(scale))
}

// neg and pos indicate which signs of z-y change the tie fee.
// At most two strips and two plain intervals survive the split.
func pairedBU(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	e, o := yes, no
	if relation == "<" || relation == ">" || relation == "!=" {
		e, o = o, e
	}
	neg := relation != "<" && relation != ">="
	pos := relation != ">" && relation != "<="
	if n <= 6 {
		return fewBU(0, n, left, right, neg, pos, e, o)
	}
	left, right = reduceBU(left, n), reduceBU(right, n)
	if e == o || left == right {
		return plainBU(0, n, left, e, fourth)
	}
	lo, mid, hi, flip := splitPairBU(n, left, right, neg, pos)
	if flip {
		neg, pos = pos, neg
	}
	var delta [10]int64
	for i := range delta {
		delta[i] = e[i] - o[i]
	}
	total := new(big.Int)
	affine := left.D == 1 || right.D == 1
	if neg && pos && (lo != 0 || hi != n) && (!affine || lo != 0 && hi != n) {
		// For equality and inequality, charge both exteriors at once.
		total = plainBU(0, n, left, o, fourth)
		e, o = delta, [10]int64{}
	} else {
		if lo != 0 {
			fee := e
			if neg {
				fee = o
			}
			total = plainBU(0, lo, left, fee, fourth)
		}
		if hi != n {
			fee := e
			if pos {
				fee = o
			}
			total.Add(total, plainBU(hi, n, left, fee, fourth))
		}
	}
	if lo == hi {
		return total
	}
	if affine {
		return total.Add(total, plainBU(lo, hi, left, e, fourth))
	}
	if hi-lo <= 6 {
		return total.Add(total, fewBU(lo, hi, left, right, true, true, e, o))
	}
	s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy := delta[0], delta[1], delta[2], delta[3], delta[4], delta[5], delta[6], delta[7], delta[8], delta[9]
	h := [15]int64{2: 12*s + 6*y + 2*yy, 4: 12*x + 6*xy + 2*xyy, 5: 6*y + 6*yy + 3*yyy,
		7: 12*xx + 6*xxy, 8: 6*xy + 6*xyy, 9: 4*yy + 6*yyy,
		11: 12 * xxx, 12: 6 * xxy, 13: 4 * xyy, 14: 3 * yyy}
	if lo < mid {
		total.Add(total, stripBU(lo, mid, flip, left, right, e, o, h, fourth))
	}
	if mid < hi {
		total.Add(total, stripBU(mid, hi, !flip, left, right, e, o, h, fourth))
	}
	return total
}
