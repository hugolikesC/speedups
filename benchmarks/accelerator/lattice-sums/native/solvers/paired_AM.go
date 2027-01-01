package main

import "math/big"

// Divide by the positive d with Euclidean remainder.
func divAM(x, d int64) (int64, int64) {
	q, r := x/d, x%d
	if r < 0 {
		q--
		r += d
	}
	return q, r
}

// Remove any common factor of A and D. The discarded part of B is
// smaller than one unit on that lattice and cannot affect the floor.
// On short intervals we can also detect an integral progression. After
// removing the integer slope, every step is zero or one. Test whether
// all steps coincide by division to avoid a large endpoint product.
func reduceAM(l Line, n int64) Line {
	if l.D == 1 {
		return l
	}
	slope, r := divAM(l.A, l.D)
	first, phase := divAM(l.B, l.D)
	if r == 0 || n-1 <= (l.D-1-phase)/r {
		return Line{slope, first, 1}
	}
	if n-1 <= phase/(l.D-r) {
		return Line{slope + 1, first, 1}
	}
	g := l.D
	for r != 0 {
		g, r = r, g%r
	}
	b, _ := divAM(l.B, g)
	return Line{l.A / g, b, l.D / g}
}

type jobAM struct {
	n               int64
	left            Line
	reverse         bool
	low, high, step big.Int
	out             *big.Int
	fourth          Quartic
}

// First position at or above t in the increasing difference sequence.
// If the step is zero, an endpoint comparison always decides the cut.
func (j *jobAM) cutAM(t *big.Int) int64 {
	if j.low.Cmp(t) >= 0 {
		return 0
	}
	if j.high.Cmp(t) < 0 {
		return j.n
	}
	// Here 0 < t-low <= (n-1)*step, so the quotient fits in int64.
	var k big.Int
	k.Sub(t, &j.low).Sub(&k, big.NewInt(1)).Quo(&k, &j.step)
	return k.Int64() + 1
}

func (j *jobAM) spanAM(i, k int64) (int64, int64) {
	if j.reverse {
		return j.n - k, j.n - i
	}
	return i, k
}

func offsetAM(l Line, x int64) *big.Int {
	if x <= 8192 {
		// Even with a one-step shift, |A*x+B| <= 8194*10^15.
		return big.NewInt(l.A*x + l.B)
	}
	v := new(big.Int)
	return v.Mul(big.NewInt(l.A), big.NewInt(x)).Add(v, big.NewInt(l.B))
}

// Evaluate a few positions exactly, including short bands very far from
// zero. Horner evaluation never converts a large ordinate to int64.
func (j *jobAM) tinyAM(lo, hi int64, right Line, equal bool, yes, no [10]int64) {
	var val, row, sum big.Int
	for x := lo; x < hi; x++ {
		if x <= 2048 {
			y, _ := divAM(j.left.A*x+j.left.B, j.left.D)
			if -2048 <= y && y <= 2048 {
				// Each of ten monomials costs at most 2*10^6*2048^3.
				z, _ := divAM(right.A*x+right.B, right.D)
				c := no
				if y == z || (!equal && y < z) {
					c = yes
				}
				v := c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
					y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
				sum.Add(&sum, big.NewInt(v))
				continue
			}
		}
		y, z := offsetAM(j.left, x), offsetAM(right, x)
		y.Div(y, big.NewInt(j.left.D))
		z.Div(z, big.NewInt(right.D))
		cmp := y.Cmp(z)
		c := no
		if cmp == 0 || (!equal && cmp < 0) {
			c = yes
		}
		v := big.NewInt(x)
		val.SetInt64(0)
		for t := 3; t >= 0; t-- {
			row.SetInt64(0)
			for k := 3; k >= t; k-- {
				row.Mul(&row, v).Add(&row, big.NewInt(c[k*(k+1)/2+t]))
			}
			val.Mul(&val, y).Add(&val, &row)
		}
		sum.Add(&sum, &val)
	}
	j.out.Add(j.out, sum.Mul(&sum, big.NewInt(12)))
}

// If y is affine, sum x^i*y^k directly. Starting with ordinary power
// sums, each further power of y combines two adjacent entries in place.
func (j *jobAM) affineAM(lo, hi int64, c [10]int64) {
	var p [4]big.Int
	var u, v, t, sum big.Int
	p[0].SetInt64(hi - lo)
	for _, end := range [...]int64{hi, lo} {
		if end == 0 {
			break
		}
		u.SetInt64(end).Mul(&u, big.NewInt(end-1)).Rsh(&u, 1)
		v.Mul(&u, big.NewInt(2*end-1)).Quo(&v, big.NewInt(3))
		t.Mul(&u, &u)
		if end == lo {
			p[1].Sub(&p[1], &u)
			p[2].Sub(&p[2], &v)
			p[3].Sub(&p[3], &t)
		} else {
			p[1].Set(&u)
			p[2].Set(&v)
			p[3].Set(&t)
		}
	}
	a, b := big.NewInt(j.left.A), big.NewInt(j.left.B)
	for k := 0; k <= 3; k++ {
		for i := 0; i <= 3-k; i++ {
			if k > 0 {
				p[i].Mul(&p[i], b)
				p[i].Add(&p[i], t.Mul(&p[i+1], a))
			}
			if v := c[(k+i)*(k+i+1)/2+k]; v != 0 {
				sum.Add(&sum, t.Mul(&p[i], big.NewInt(v)))
			}
		}
		if j.left.D != 1 { // Only x terms were requested.
			break
		}
	}
	j.out.Add(j.out, t.Mul(&sum, big.NewInt(12)))
}

// Shift only x by lo. The primitive has x degree <=3, and each input
// coefficient is bounded by 64*10^6. All shifted coefficients are below
// 10^54 and the shifted line offset is at most 10^30+2*10^15.
func (j *jobAM) chargeAM(lo, hi int64, l Line, c [15]int64) {
	if c == [15]int64{} {
		return
	}
	if lo > 0 && lo <= 4096 {
		// A cubic translation fits here since 64*10^6*4097^3 < 2^63.
		for _, idx := range [2][4]int{{0, 1, 3, 6}, {2, 4, 7, 11}} {
			a, b, d, e := idx[0], idx[1], idx[2], idx[3]
			c[a] += lo * (c[b] + lo*(c[d]+lo*c[e]))
			c[b] += lo * (2*c[d] + 3*lo*c[e])
			c[d] += 3 * lo * c[e]
		}
		c[5] += lo * (c[8] + lo*c[12])
		c[8] += 2 * lo * c[12]
		c[9] += lo * c[13]
	}
	var vals [15]big.Int
	var w [15]*big.Int
	for i, v := range c {
		w[i] = vals[i].SetInt64(v)
	}
	if lo > 4096 {
		var t big.Int
		h := big.NewInt(lo)
		for row, size := range [...]int{4, 4, 3, 2} {
			for first := size - 2; first >= 0; first-- {
				for i := first; i < size-1; i++ {
					k := (i+row)*(i+row+1)/2 + row
					w[k].Add(w[k], t.Mul(h, w[k+i+row+1]))
				}
			}
		}
	}
	value := j.fourth(hi-lo, l.A, offsetAM(l, lo), l.D, w)
	j.out.Add(j.out, value)
}

func (j *jobAM) fixedAM(i, k int64, c [10]int64) {
	if i == k || c == [10]int64{} {
		return
	}
	if c == [10]int64{c[0]} {
		var t big.Int
		j.out.Add(j.out, t.Mul(big.NewInt(k-i), big.NewInt(12*c[0])))
		return
	}
	lo, hi := j.spanAM(i, k)
	if hi-lo <= 2 {
		j.tinyAM(lo, hi, j.left, true, c, c)
		return
	}
	if j.left.D == 1 || (c[2] == 0 && c[4] == 0 && c[5] == 0 && c[7] == 0 && c[8] == 0 && c[9] == 0) {
		j.affineAM(lo, hi, c)
		return
	}
	var w [15]int64
	for k, v := range c {
		w[k] = 12 * v
	}
	j.chargeAM(lo, hi, j.left, w)
}

// On this strip z=y or z=y-1, and equality pays yes. Use a discrete
// primitive F(x,t)-F(x,t-1) = 12*(yes-no)(x,t). Then the scaled charge
// is 12*yes(x,y)-F(x,y)+F(x,z). Folding the ordinary charge into the
// left polynomial limits each strip to two independent callback sums.
func (j *jobAM) bandAM(i, k int64, right Line, yes, no [10]int64) {
	if i == k {
		return
	}
	lo, hi := j.spanAM(i, k)
	if hi-lo <= 2 || (hi-lo <= 6 && hi <= 2049) {
		j.tinyAM(lo, hi, right, true, yes, no)
		return
	}
	var d [10]int64
	for u := range d {
		d[u] = yes[u] - no[u]
	}
	f := [15]int64{
		2: 12*d[0] + 6*d[2] + 2*d[5], 4: 12*d[1] + 6*d[4] + 2*d[8],
		5: 6*(d[2]+d[5]) + 3*d[9], 7: 12*d[3] + 6*d[7], 8: 6 * (d[4] + d[8]),
		9: 4*d[5] + 6*d[9], 11: 12 * d[6], 12: 6 * d[7], 13: 4 * d[8], 14: 3 * d[9],
	}
	var left [15]int64
	for u, v := range yes {
		left[u] = 12 * v
	}
	for u, v := range f {
		left[u] -= v
	}
	j.chargeAM(lo, hi, j.left, left)
	j.chargeAM(lo, hi, right, f)
}

// pairedAM partitions the ticks into forced intervals and at most two
// uncertain strips. All partial sums use the same factor of twelve.
func pairedAM(n int64, left Line, relation string, right Line, yes, no [10]int64, fourth Quartic) *big.Int {
	out := new(big.Int)
	if n == 0 {
		return out
	}
	// Reduce to <= or ==. Strict comparison lowers the right floor by one.
	if relation == ">" || relation == ">=" || relation == "!=" {
		yes, no = no, yes
	}
	equal := relation == "==" || relation == "!="
	left, right = reduceAM(left, n), reduceAM(right, n)
	if relation == "<" || relation == ">=" {
		right.B -= right.D
	}
	j := jobAM{n: n, left: left, out: out, fourth: fourth}
	if n <= 6 {
		j.tinyAM(0, n, right, equal, yes, no)
		return out.Quo(out, big.NewInt(12))
	}
	if yes == no || left == right {
		j.fixedAM(0, n, yes)
		return out.Quo(out, big.NewInt(12))
	}

	// For denominators d,r put S=d*r and D=S*(V-U), where U,V are
	// the real ordinates. Sort only the direction of D. Its extrema
	// can need 151 bits, so all comparisons and cuts use big.Int.
	d, r := big.NewInt(left.D), big.NewInt(right.D)
	var scale, t big.Int
	scale.Mul(d, r)
	j.step.Mul(big.NewInt(right.A), d).Sub(&j.step, t.Mul(big.NewInt(left.A), r))
	j.low.Mul(big.NewInt(right.B), d).Sub(&j.low, t.Mul(big.NewInt(left.B), r))
	j.high.Add(&j.low, t.Mul(&j.step, big.NewInt(n-1)))
	if j.step.Sign() < 0 {
		j.reverse = true
		t.Set(&j.high)
		j.high.Set(&j.low)
		j.low.Set(&t)
		j.step.Neg(&j.step)
	}

	// D-S+d <= S*(z-y) <= D+S-r. The middle interval 1-d <= D < r
	// forces equality. On either neighboring strip only one step
	// separates the floors. An integral slope makes both strips empty.
	i := j.cutAM(t.Sub(r, &scale))
	mid := j.cutAM(big.NewInt(1 - left.D))
	if !equal {
		if i < mid {
			// Extend the band over any compatible forced outer pieces.
			if j.low.Cmp(t.Add(&scale, d).Neg(&t)) > 0 {
				i = 0
			}
			if j.high.Cmp(r) < 0 {
				mid = n
			}
		}
		j.fixedAM(0, i, no)
		j.bandAM(i, mid, right, yes, no)
		j.fixedAM(mid, n, yes)
	} else {
		upper := j.cutAM(r)
		last := j.cutAM(t.Sub(&scale, d).Add(&t, big.NewInt(1)))
		if i == last {
			j.fixedAM(0, n, no)
		} else {
			// The middle can join either nonempty strip. In the upper
			// strip lower z by one and exchange the two charges.
			if i < mid {
				if j.low.Cmp(t.Add(&scale, d).Neg(&t)) > 0 {
					i = 0
				}
				mid = upper
			} else if upper < last {
				upper = mid
			}
			if upper < last && j.high.Cmp(t.Add(&scale, r)) < 0 {
				last = n
			}
			// If both exterior pieces need the same charge, pay it
			// once over the whole range and keep only the correction.
			// The difference used by the primitive is unchanged.
			if i > 2 && last < n-2 && no != [10]int64{} {
				j.fixedAM(0, n, no)
				for k := range yes {
					yes[k] -= no[k]
				}
				no = [10]int64{}
			}
			j.fixedAM(0, i, no)
			j.bandAM(i, mid, right, yes, no)
			j.fixedAM(mid, upper, yes)
			right.B -= right.D
			j.bandAM(upper, last, right, no, yes)
			j.fixedAM(last, n, no)
		}
	}
	return out.Quo(out, big.NewInt(12))
}
