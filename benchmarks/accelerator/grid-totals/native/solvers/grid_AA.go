package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// Each chain is a minimum of (a*x+b)/d, bounding y or -y from above.
// Only our own slice is reordered. All pointed-to intercepts are read-only.
type edgeAA struct {
	a, d, start int64
	b           *big.Int
}

// Intersect an inclusive nonnegative integer interval with k*x <= w.
func clipAA(lo, hi int64, k, w *big.Int) (int64, int64) {
	var q big.Int
	if k.Sign() > 0 {
		if w.Sign() < 0 {
			return 1, 0
		}
		q.Div(w, k)
		if q.IsInt64() {
			hi = min(hi, q.Int64())
		}
	} else if w.Sign() < 0 {
		if k.Sign() == 0 {
			return 1, 0
		}
		q.Neg(k)
		q.Div(w, &q).Neg(&q)
		if !q.IsInt64() {
			return 1, 0
		}
		lo = max(lo, q.Int64())
	}
	return lo, hi
}

// Signed product a*d where d is positive. An unsigned conversion of
// negative a adds 2^64, so subtract d from the high word (always < d).
func productAA(a, d int64) (int64, uint64) {
	h, l := bits.Mul64(uint64(a), uint64(d))
	top := int64(h)
	if a < 0 {
		top -= d
	}
	return top, l
}

func slopesAA(x, y edgeAA) int {
	h, l := productAA(x.a, y.d)
	k, r := productAA(y.a, x.d)
	if h > k || h == k && l > r {
		return -1
	}
	if h < k || l < r {
		return 1
	}
	return 0
}

type pairAA struct{ slope, base, t, u big.Int }

// Numerator of a sum or difference of lines over a positive denominator.
func (p *pairAA) formAA(v, w edgeAA, sign int64) {
	p.slope.Mul(p.t.SetInt64(v.a), p.u.SetInt64(w.d))
	p.base.Mul(v.b, &p.u)
	p.u.SetInt64(sign * v.d)
	p.t.SetInt64(w.a).Mul(&p.t, &p.u)
	p.slope.Add(&p.slope, &p.t)
	p.base.Add(&p.base, p.t.Mul(w.b, &p.u))
}

func hullAA(lines []edgeAA, capValue, lo, hi int64) []edgeAA {
	lines = append(lines, edgeAA{0, 1, lo, big.NewInt(capValue)})
	slices.SortFunc(lines, slopesAA)
	hull := lines[:0]
	var p pairAA
next:
	for _, e := range lines {
		e.start = lo
		for len(hull) > 0 {
			prev := hull[len(hull)-1]
			p.formAA(prev, e, -1)
			// The difference is nondecreasing. First x with prev >= e
			// is -floor(base/slope). Parallel lines need no division.
			if p.base.Sign() < 0 {
				if p.slope.Sign() == 0 {
					continue next
				}
				p.t.Div(&p.base, &p.slope).Neg(&p.t)
				if !p.t.IsInt64() || p.t.Int64() > hi {
					continue next
				}
				if p.t.Int64() == hi && p.u.Mul(&p.slope, &p.t).CmpAbs(&p.base) == 0 {
					continue next // A tie at the final column needs no new piece.
				}
				if at := p.t.Int64(); at > prev.start {
					e.start = at
					break
				}
			}
			hull = hull[:len(hull)-1]
		}
		hull = append(hull, e)
	}
	return hull
}

// Clip against only the active pair at each endpoint. A rejected endpoint
// removes the entire failing prefix or suffix for that pair. Once both
// ends pass, every pair has nonnegative sum throughout the interval.
func projectAA(sides *[2][]edgeAA, lo, hi int64) (int64, int64) {
	var p pairAA
	for pass := 0; pass < 2; pass++ {
		for {
			var pair [2]edgeAA
			for i, s := range sides {
				if pass == 0 {
					for len(s) > 1 && s[1].start <= lo {
						s = s[1:]
					}
					pair[i] = s[0]
				} else {
					for s[len(s)-1].start > hi {
						s = s[:len(s)-1]
					}
					pair[i] = s[len(s)-1]
				}
				sides[i] = s
			}
			p.formAA(pair[0], pair[1], 1)
			l, r := clipAA(lo, hi, p.slope.Neg(&p.slope), &p.base)
			if l > r {
				return l, r
			}
			if l == lo && r == hi {
				break
			}
			lo, hi = l, r
		}
	}
	return lo, hi
}

// Consecutive powers via the midpoint and variance. All native lengths
// and endpoint sums are at most 2*10^15.
func powersAA(lo, hi int64, m *[4]big.Int) {
	var s, t, u, v big.Int
	m[0].SetInt64(hi - lo + 1)
	s.SetInt64(lo + hi)
	m[1].Mul(&m[0], &s).Rsh(&m[1], 1)
	s.Mul(&s, &s)
	t.Mul(&m[0], &m[0]).Sub(&t, u.SetInt64(1))
	v.Add(&s, &t)
	m[3].Mul(&m[1], &v).Rsh(&m[3], 2)
	v.Add(&v, &s).Add(&v, &s)
	m[2].Mul(&m[0], &v).Quo(&m[2], u.SetInt64(12))
}

func boxAA(l, r, b, t int64, c [10]int64) *big.Int {
	ans := new(big.Int)
	if l > r || b > t {
		return ans
	}
	var a, q big.Int
	if c == [10]int64{c[0]} {
		ans.SetInt64(c[0])
		return ans.Mul(ans, a.SetInt64(r-l+1)).Mul(ans, a.SetInt64(t-b+1))
	}
	var x, y [4]big.Int
	powersAA(l, r, &x)
	powersAA(b, t, &y)
	for k := 0; k <= 3; k++ {
		for j := 0; j <= k; j++ {
			if value := c[k*(k+1)/2+j]; value != 0 {
				a.Mul(&x[k-j], &y[j]).Mul(&a, q.SetInt64(value))
				ans.Add(ans, &a)
			}
		}
	}
	return ans
}

// Opposite parallel limits sometimes leave a single integer level of
// d*y-a*x after reducing the slope. Find the first point on this level
// with Bezout's identity, then sum the cubic along the progression.
func narrowAA(l, r int64, u, v edgeAA, c [10]int64) *big.Int {
	v.a = -v.a
	if u.a == 0 || slopesAA(u, v) != 0 {
		return nil
	}
	var g, coef, level, span, t, k big.Int
	g.GCD(&coef, nil, big.NewInt(u.a), big.NewInt(u.d))
	a, d := u.a/g.Int64(), u.d/g.Int64()
	level.Div(u.b, &g)
	span.Div(v.b, k.SetInt64(v.d/d)).Add(&span, &level)
	if span.Sign() > 0 {
		return nil
	}
	sum := new(big.Int)
	if span.Sign() < 0 {
		return sum
	}
	// a*coef equals one modulo d. Select the first x >= l.
	t.Mul(&coef, &level).Neg(&t).Sub(&t, k.SetInt64(l))
	x := l + t.Mod(&t, k.SetInt64(d)).Int64()
	if x > r {
		return sum
	}
	t.Mul(k.SetInt64(a), big.NewInt(x)).Add(&t, &level)
	y := t.Quo(&t, k.SetInt64(d)).Int64()
	n := (r-x)/d + 1
	if c == [10]int64{c[0]} {
		return sum.Mul(k.SetInt64(n), big.NewInt(c[0]))
	}
	// Four initial values determine all forward differences. Summing
	// binomial(i,j) on 0 <= i < n gives binomial(n,j+1).
	var values [4]*big.Int
	count := min(n, int64(4))
	for i := int64(0); i < count; i++ {
		p, q := x+i*d, y+i*a
		values[i] = boxAA(p, p, q, q, c)
	}
	for j := int64(0); j < count; j++ {
		sum.Add(sum, t.Mul(values[0], k.Binomial(n, j+1)))
		for i := int64(1); i < count-j; i++ {
			values[i-1].Sub(values[i], values[i-1])
		}
	}
	return sum
}

// The discrete primitive F(x,t) is 12 times the sum on 0 <= y < t.
// Translate x by the start of this edge. For each fixed t exponent,
// synthetic division shifts a cubic with at most six multiply-adds.
// The native coefficients here are at most 20*10^6 in magnitude.
// Even 8 times this bound times (10^15)^3 fits below 10^60.
func primitiveAA(c [10]int64, start int64) (out [15]*big.Int) {
	coeff := [15]int64{
		2: 12*c[0] - 6*c[2] + 2*c[5], 4: 12*c[1] - 6*c[4] + 2*c[8], 5: 6*c[2] - 6*c[5] + 3*c[9],
		7: 12*c[3] - 6*c[7], 8: 6*c[4] - 6*c[8], 9: 4*c[5] - 6*c[9],
		11: 12 * c[6], 12: 6 * c[7], 13: 4 * c[8], 14: 3 * c[9],
	}
	var vals [15]big.Int
	for i, v := range coeff {
		out[i] = vals[i].SetInt64(v)
	}
	if start != 0 {
		var prod, shift big.Int
		shift.SetInt64(start)
		for j := 1; j <= 3; j++ {
			for pass := j; pass <= 3; pass++ {
				for k := 3; k >= pass; k-- {
					idx := k*(k+1)/2 + j
					out[idx].Add(out[idx], prod.Mul(&shift, out[idx+k+1]))
				}
			}
		}
	}
	return
}

// Each upper edge uses t=floor(U)+1. For a bound V on -y the lower
// edge uses t=-floor(V). Constant t needs just a rectangle.
// Translation changes the intercept by at most 10^30 + 10^15.
func edgeSumAA(l, r int64, e edgeAA, lower bool, c [10]int64, fourth Quartic) *big.Int {
	var b, d, tmp big.Int
	d.SetInt64(e.d)
	b.Mul(tmp.SetInt64(l), big.NewInt(e.a)).Add(&b, e.b)
	if lower {
		e.a = -e.a
		b.Sub(tmp.SetInt64(e.d-1), &b)
	} else {
		b.Add(&b, &d)
	}
	// A change smaller than d crosses at most one integer boundary.
	// This test also bounds the product in native arithmetic.
	if l == r || e.a >= -(e.d-1)/(r-l) && e.a <= (e.d-1)/(r-l) {
		var rem big.Int
		tmp.DivMod(&b, &d, &rem)
		last := rem.Int64() + e.a*(r-l)
		t := tmp.Int64()
		v := boxAA(l, r, 0, t-1, c)
		if last < 0 {
			v.Sub(v, boxAA(l+1+rem.Int64()/(-e.a), r, t-1, t-1, c))
		} else if last >= e.d {
			v.Add(v, boxAA(l+1+(e.d-1-rem.Int64())/e.a, r, t, t, c))
		}
		return v.Mul(v, tmp.SetInt64(12))
	}
	return fourth(r-l+1, e.a, &b, e.d, primitiveAA(c, l))
}

func gridAA(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	if width == 0 || height == 0 || c == [10]int64{} {
		return new(big.Int)
	}
	lo, hi, bot, top := int64(0), width-1, int64(0), height-1
	var k, room, tmp big.Int
	for _, r := range rules {
		if r.V == 0 {
			lo, hi = clipAA(lo, hi, k.SetInt64(r.U), r.W)
		} else if r.U == 0 {
			bot, top = clipAA(bot, top, k.SetInt64(r.V), r.W)
		}
		if lo > hi || bot > top {
			return new(big.Int)
		}
	}
	var sides [2][]edgeAA
	// Drop a rule if its worst corner passes. Otherwise the best y
	// for this rule still gives a necessary bound on x.
	for _, rule := range rules {
		u, v, b := rule.U, rule.V, rule.W
		if u == 0 || v == 0 {
			continue
		}
		near, far, side, d := bot, top, 0, v
		if v < 0 {
			near, far, side, d = top, bot, 1, -v
		}
		worst := hi
		if u < 0 {
			worst = lo
		}
		room.Mul(k.SetInt64(u), tmp.SetInt64(worst))
		room.Sub(b, &room)
		k.SetInt64(v)
		if room.Cmp(tmp.SetInt64(far).Mul(&tmp, &k)) >= 0 {
			continue
		}
		if room.Cmp(tmp.SetInt64(near).Mul(&tmp, &k)) < 0 {
			lo, hi = clipAA(lo, hi, k.SetInt64(u), room.Sub(b, &tmp))
			if lo > hi {
				return new(big.Int)
			}
		}
		if bot != top {
			sides[side] = append(sides[side], edgeAA{-u, d, lo, b})
		}
	}
	if len(sides[0])+len(sides[1]) == 0 {
		return boxAA(lo, hi, bot, top, c)
	}
	if lo == hi {
		for _, r := range rules {
			room.Mul(k.SetInt64(r.U), tmp.SetInt64(lo))
			bot, top = clipAA(bot, top, k.SetInt64(r.V), room.Sub(r.W, &room))
		}
		return boxAA(lo, hi, bot, top, c)
	}
	both := len(sides[0]) != 0 && len(sides[1]) != 0
	sides[0] = hullAA(sides[0], top, lo, hi)
	sides[1] = hullAA(sides[1], -bot, lo, hi)
	if both {
		lo, hi = projectAA(&sides, lo, hi)
		if lo > hi {
			return new(big.Int)
		}
		if len(sides[0]) == 1 && len(sides[1]) == 1 {
			if result := narrowAA(lo, hi, sides[0][0], sides[1][0], c); result != nil {
				return result
			}
		}
	}
	// U+V >= 0 implies floor(U)+floor(V) >= -1, so adjacent reversed
	// bounds automatically give zero. Sum each side independently.
	answer := new(big.Int)
	for side, chain := range sides {
		end := hi
		for j := len(chain) - 1; j >= 0; j-- {
			e := chain[j]
			start := max(lo, e.start)
			v := edgeSumAA(start, end, e, side == 1, c, fourth)
			if side == 0 {
				answer.Add(answer, v)
			} else {
				answer.Sub(answer, v)
			}
			end = start - 1
		}
	}
	return answer.Quo(answer, k.SetInt64(12))
}
