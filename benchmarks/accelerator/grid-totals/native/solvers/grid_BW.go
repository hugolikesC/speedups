package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// A line (a*x+b)/d in an upper bound on y or on -y. Only the
// local descriptors are sorted. Their intercepts are read-only.
type edgeBW struct {
	a, d, start int64
	b           *big.Int
}

// Descending slopes. Products of signed 50-bit numerators and positive
// 50-bit denominators fit signed 128 bits. For a negative numerator,
// remove the extra 2^64*d introduced by conversion to unsigned.
func orderBW(x, y edgeBW) int {
	h, l := bits.Mul64(uint64(x.a), uint64(y.d))
	k, r := bits.Mul64(uint64(y.a), uint64(x.d))
	if x.a < 0 {
		h -= uint64(y.d)
	}
	if y.a < 0 {
		k -= uint64(x.d)
	}
	if int64(h) > int64(k) || (h == k && l > r) {
		return -1
	}
	if h == k && l == r {
		return 0
	}
	return 1
}

// Retain the numerator of the sum or difference of two lines.
// These cross products can reach 2*10^45. Reuse the scratch space.
type crossingBW struct{ a, b, m, n, t, z big.Int }

func (s *crossingBW) combineBW(x, y edgeBW, subtract bool) {
	s.m.SetInt64(y.d)
	s.n.SetInt64(x.d)
	if subtract {
		s.n.Neg(&s.n)
	}
	s.a.Mul(s.t.SetInt64(x.a), &s.m)
	s.a.Add(&s.a, s.z.Mul(s.t.SetInt64(y.a), &s.n))
	s.b.Mul(x.b, &s.m)
	s.b.Add(&s.b, s.z.Mul(y.b, &s.n))
}

func (s *crossingBW) signBW(x int64) int {
	s.z.Mul(&s.a, s.t.SetInt64(x))
	return s.z.Add(&s.z, &s.b).Sign()
}

// Keep the minimum at integer columns. A candidate of lower slope
// can take over at most once. Pop any piece it replaces in full.
func (s *crossingBW) hullBW(lines []edgeBW, lo, hi int64) []edgeBW {
	slices.SortFunc(lines, orderBW)
	hull := lines[:0]
	for _, e := range lines {
		e.start = lo
		for len(hull) > 0 {
			last := hull[len(hull)-1]
			s.combineBW(last, e, true)
			if s.signBW(last.start) >= 0 {
				hull = hull[:len(hull)-1]
				continue
			}
			if s.a.Sign() == 0 || s.signBW(hi) < 0 {
				e.start = hi + 1
			} else {
				// ceil(-b/a) lies between last.start+1 and hi.
				e.start = -s.t.Div(&s.b, &s.a).Int64()
			}
			break
		}
		if e.start <= hi {
			hull = append(hull, e)
		}
	}
	return hull
}

// If U bounds y and N bounds -y, real columns exist where U+N>=0.
// Every line pair gives a necessary condition. Jump to a violated
// pair's crossing, advancing at least one active piece if still outside.
// Convexity gives all intermediate real columns once both ends pass.
func (s *crossingBW) clipBW(up, down []edgeBW, lo, hi int64) (int64, int64) {
	i, j := 0, 0
	for {
		for i+1 < len(up) && up[i+1].start <= lo {
			i++
		}
		for j+1 < len(down) && down[j+1].start <= lo {
			j++
		}
		s.combineBW(up[i], down[j], false)
		if s.signBW(lo) >= 0 {
			break
		}
		if s.a.Sign() <= 0 || s.signBW(hi) < 0 {
			return 1, 0
		}
		lo = -s.t.Div(&s.b, &s.a).Int64()
	}
	i, j = len(up)-1, len(down)-1
	for {
		for up[i].start > hi {
			i--
		}
		for down[j].start > hi {
			j--
		}
		s.combineBW(up[i], down[j], false)
		if s.signBW(hi) >= 0 {
			return lo, hi
		}
		// This pair already passed at lo, so its slope is negative.
		hi = s.t.Div(&s.b, s.z.Neg(&s.a)).Int64()
	}
}

// Clip one axis by a*x <= rhs. Check very large quotients before
// narrowing or negating (including an exact minimum signed value).
func boundBW(a int64, rhs *big.Int, lo, hi *int64) bool {
	if a == 0 {
		return rhs.Sign() >= 0
	}
	var q, d big.Int
	q.Div(rhs, d.SetInt64(max(a, -a)))
	if !q.IsInt64() {
		return q.Sign() > 0
	}
	x := q.Int64()
	if a > 0 {
		*hi = min(*hi, x)
	} else if x < -*hi {
		return false
	} else {
		*lo = max(*lo, -x)
	}
	return *lo <= *hi
}

// F(x,t) = 12 times the sum of the charge over 0 <= y < t.
// The largest coefficient here is bounded by 20*10^6.
func primitiveBW(c [10]int64) (p [15]*big.Int) {
	raw := [15]int64{
		0, 0, 12*c[0] - 6*c[2] + 2*c[5],
		0, 12*c[1] - 6*c[4] + 2*c[8], 6*c[2] - 6*c[5] + 3*c[9],
		0, 12*c[3] - 6*c[7], 6*c[4] - 6*c[8], 4*c[5] - 6*c[9],
		0, 12 * c[6], 6 * c[7], 4 * c[8], 3 * c[9],
	}
	var values [15]big.Int
	for i, v := range raw {
		p[i] = values[i].SetInt64(v)
	}
	return
}

// Translate x to x+first, with at most three powers of first.
// Only six coefficients change, each staying below 10^54. Keep all
// supplied callback data independent of subsequent segment updates.
func shiftBW(p [15]*big.Int, first int64) [15]*big.Int {
	if first == 0 {
		return p
	}
	var v [6]big.Int
	for i, k := range [...]int{2, 4, 5, 7, 8, 9} {
		p[k] = v[i].Set(p[k])
	}
	var t, z big.Int
	t.SetInt64(first)
	for j := 1; j <= 3; j++ {
		for start := 3 - j; start >= 0; start-- {
			for m := j + start; m < 4; m++ {
				i := m*(m+1)/2 + j
				p[i].Add(p[i], z.Mul(&t, p[i+m+1]))
			}
		}
	}
	return p
}

// Integrate an affine endpoint t=base+step*x without a floor sum.
// Apply Horner's rule to F/t, a cubic. The remaining factor t turns
// the sum of x^i into base*S_i + step*S_(i+1).
func straightBW(n, base, step int64, p [15]*big.Int) *big.Int {
	var t, u, z, v big.Int
	t.SetInt64(base)
	out := new(big.Int)
	if n == 1 {
		for _, i := range [...]int{14, 9, 5, 2} {
			out.Mul(out.Add(out, p[i]), &t)
		}
		return out
	}
	u.SetInt64(step)
	var poly [4]big.Int
	for j := 4; j >= 1; j-- {
		for i := 4 - j; i >= 0; i-- {
			if i < 4-j {
				poly[i].Mul(&poly[i], &t)
			}
			if step != 0 && i > 0 {
				poly[i].Add(&poly[i], z.Mul(&u, &poly[i-1]))
			}
			poly[i].Add(&poly[i], p[(i+j)*(i+j+1)/2+j])
		}
	}
	var s [5]big.Int
	s[0].SetInt64(n)
	s[1].Mul(&s[0], z.SetInt64(n-1))
	s[1].Rsh(&s[1], 1)
	s[2].Mul(&s[1], z.SetInt64(2*n-1))
	s[2].Quo(&s[2], big.NewInt(3))
	s[3].Mul(&s[1], &s[1])
	if step != 0 {
		v.Sub(z.Mul(&s[1], big.NewInt(6)), big.NewInt(1))
		s[4].Quo(z.Mul(&s[2], &v), big.NewInt(5))
	}
	for i := range poly {
		if poly[i].Sign() == 0 {
			continue
		}
		v.Mul(&t, &s[i])
		if step != 0 {
			v.Add(&v, z.Mul(&u, &s[i+1]))
		}
		out.Add(out, z.Mul(&poly[i], &v))
	}
	return out
}

// A real-feasible column has integer endpoints -floor(N) inclusive
// and floor(U)+1 exclusive. They coincide when there is no lattice
// point. Thus the chains can be integrated independently, once per
// active edge, even when empty integer columns are scattered.
func integrateBW(chain []edgeBW, lo, hi int64, upper bool, p [15]*big.Int, fourth Quartic) *big.Int {
	total := new(big.Int)
	end := hi + 1
	var den, t, z, q big.Int
	for i := len(chain) - 1; i >= 0 && end > lo; i-- {
		e := chain[i]
		if e.start >= end {
			continue
		}
		first := max(lo, e.start)
		n := end - first
		end = first
		a, d := e.a, e.d
		den.SetInt64(d)
		var b big.Int
		if upper {
			b.Add(e.b, &den)
		} else {
			a = -a
			b.Sub(z.SetInt64(d-1), e.b)
		}
		if first != 0 {
			b.Add(&b, z.Mul(q.SetInt64(first), t.SetInt64(a)))
		}
		// The shifted intercept is at most 2*10^30+10^15. Actual
		// endpoint values are between zero and the grid height.
		step := a / d
		linear := a%d == 0 || n == 1
		if linear || n <= d {
			base := t.Div(&b, &den).Int64()
			if !linear {
				// An integral slope between rounded endpoints proves
				// the entire floor affine by interpolating the residual.
				z.Mul(t.SetInt64(a), q.SetInt64(n-1))
				z.Add(&z, &b)
				diff := t.Div(&z, &den).Int64() - base
				linear = diff%(n-1) == 0
				step = diff / (n - 1)
			}
			if linear {
				if base != 0 || (n > 1 && step != 0) {
					total.Add(total, straightBW(n, base, step, shiftBW(p, first)))
				}
				continue
			}
		}
		total.Add(total, fourth(n, a, &b, d, shiftBW(p, first)))
	}
	return total
}

func gridBW(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	zero := new(big.Int)
	if width == 0 || height == 0 || c == [10]int64{} {
		return zero
	}
	lo, hi, bottom, top := int64(0), width-1, int64(0), height-1
	balance := 0
	for _, r := range rules {
		if r.V == 0 {
			if !boundBW(r.U, r.W, &lo, &hi) {
				return zero
			}
		} else if r.U == 0 {
			if !boundBW(r.V, r.W, &bottom, &top) {
				return zero
			}
		} else {
			if r.V%r.U == 0 {
				balance++
			}
			if r.U%r.V == 0 {
				balance--
			}
		}
	}
	// Prefer more integral slopes, or a single column when possible.
	swap := lo < hi && (top == bottom || balance > 0)
	if swap {
		lo, hi, bottom, top = bottom, top, lo, hi
		c = [10]int64{c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6]}
	}
	var pos, neg [49]edgeBW
	up, down := pos[:0], neg[:0]
	var scratch crossingBW
	for _, r := range rules {
		u, v := r.U, r.V
		if u == 0 || v == 0 {
			continue
		}
		if swap {
			u, v = v, u
		}
		if lo == hi {
			w := scratch.z.Mul(scratch.m.SetInt64(u), scratch.n.SetInt64(lo))
			if !boundBW(v, w.Sub(r.W, w), &bottom, &top) {
				return zero
			}
			continue
		}
		// Check opposite corners before retaining a mixed constraint.
		x, X, y, Y := lo, hi, bottom, top
		if u < 0 {
			x, X = X, x
		}
		if v < 0 {
			y, Y = Y, y
		}
		scratch.a.SetInt64(u)
		scratch.b.SetInt64(v)
		corner := func(x, y int64) int {
			scratch.m.Mul(&scratch.a, scratch.t.SetInt64(x))
			scratch.n.Mul(&scratch.b, scratch.t.SetInt64(y))
			return scratch.z.Add(&scratch.m, &scratch.n).Cmp(r.W)
		}
		if corner(X, Y) <= 0 {
			continue
		}
		if corner(x, y) > 0 {
			return zero
		}
		if v > 0 {
			up = append(up, edgeBW{-u, v, lo, r.W})
		} else {
			down = append(down, edgeBW{-u, -v, lo, r.W})
		}
	}
	if len(up)+len(down) == 0 {
		p, n := shiftBW(primitiveBW(c), lo), hi-lo+1
		out := straightBW(n, top+1, 0, p)
		if bottom != 0 {
			out.Sub(out, straightBW(n, bottom, 0, p))
		}
		return out.Quo(out, big.NewInt(12))
	}
	up = scratch.hullBW(append(up, edgeBW{0, 1, lo, big.NewInt(top)}), lo, hi)
	down = scratch.hullBW(append(down, edgeBW{0, 1, lo, big.NewInt(-bottom)}), lo, hi)
	lo, hi = scratch.clipBW(up, down, lo, hi)
	if lo > hi {
		return zero
	}
	p := primitiveBW(c)
	out := integrateBW(up, lo, hi, true, p, fourth)
	if len(down) > 1 || down[0].a != 0 || bottom != 0 {
		out.Sub(out, integrateBW(down, lo, hi, false, p, fourth))
	}
	return out.Quo(out, big.NewInt(12))
}
