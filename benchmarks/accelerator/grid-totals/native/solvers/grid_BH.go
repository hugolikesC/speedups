package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// Each edge is an upper bound (a*x+b)/d on y or on -y. The first
// active integer column is start. Copying an edge shares only read-only b.
type edgeBH struct {
	a, d, start int64
	b           *big.Int
}

// Intersect [l,r) with a*x+b >= 0. Use a positive divisor for either
// orientation. Clamp the quotient before negating it or adding one.
func smallBH(l, r, a, b int64) (int64, int64) {
	if a == 0 {
		if b < 0 {
			return r, r
		}
		return l, r
	}
	d := max(a, -a)
	q := b / d
	if b%d < 0 {
		q--
	}
	if a > 0 {
		return max(l, -max(q, -r)), r
	}
	return l, max(l, min(q, r-1)+1)
}

// Two products per coordinate. Reuse the four large temporaries for
// every pair, even when the quotients themselves are out of int64 range.
type clipBH struct{ a, b, k, t big.Int }

func (s *clipBH) largeBH(l, r int64) (int64, int64) {
	dir := s.a.Sign()
	if dir != 0 {
		s.b.Div(&s.b, s.a.Abs(&s.a))
		if s.b.IsInt64() {
			return smallBH(l, r, int64(dir), s.b.Int64())
		}
	}
	return smallBH(l, r, 0, int64(s.b.Sign()))
}

func (s *clipBH) axisBH(l, r, u int64, w *big.Int) (int64, int64) {
	if w.IsInt64() {
		return smallBH(l, r, -u, w.Int64())
	}
	s.a.SetInt64(-u)
	s.b.Set(w)
	return s.largeBH(l, r)
}

// Intersect with p+sign*q >= 0, using -1 for two lines on one side.
func (s *clipBH) pairBH(l, r int64, p, q edgeBH, sign int64) (int64, int64) {
	v := p.d * sign
	// Each product has magnitude strictly below 2^62 on this path.
	if max(p.d, q.d) <= 4096 && p.b.BitLen() <= 50 && q.b.BitLen() <= 50 {
		return smallBH(l, r, p.a*q.d+q.a*v, p.b.Int64()*q.d+q.b.Int64()*v)
	}
	s.k.SetInt64(q.d)
	s.a.SetInt64(p.a).Mul(&s.a, &s.k)
	s.b.Mul(p.b, &s.k)
	s.k.SetInt64(v)
	s.a.Add(&s.a, s.t.SetInt64(q.a).Mul(&s.t, &s.k))
	s.b.Add(&s.b, s.t.Mul(q.b, &s.k))
	return s.largeBH(l, r)
}

// Compare rational slopes in descending order. Correct the high limb
// for a negative numerator before comparing signed 128-bit products.
func orderBH(p, q edgeBH) int {
	h, x := bits.Mul64(uint64(p.a), uint64(q.d))
	k, y := bits.Mul64(uint64(q.a), uint64(p.d))
	if p.a < 0 {
		h -= uint64(q.d)
	}
	if q.a < 0 {
		k -= uint64(p.d)
	}
	if int64(h) > int64(k) || h == k && x > y {
		return -1
	}
	if h == k && x == y {
		return 0
	}
	return 1
}

// In descending slope order the next line can take only a suffix.
// Pop lines that lose even their first integer column, including ties.
func (s *clipBH) chainBH(lines []edgeBH, l, r int64) []edgeBH {
	slices.SortFunc(lines, orderBH)
	hull := lines[:0]
	for _, e := range lines {
		e.start = l
		for len(hull) > 0 {
			i := len(hull) - 1
			prev := hull[i]
			cut, _ := s.pairBH(prev.start, r, prev, e, -1)
			if cut > prev.start {
				e.start = cut
				break
			}
			hull = hull[:i]
		}
		if e.start < r {
			hull = append(hull, e)
		}
	}
	return hull
}

// Project the real feasible strip onto integer columns. Every pair of
// opposite lines must have nonnegative sum. The pairs attaining the
// minima cover the domain, so one merge suffices to impose this test.
func (s *clipBH) projectBH(l, r int64, up, down []edgeBH) (int64, int64) {
	for i, j := 0, 0; l < r; {
		l, r = s.pairBH(l, r, up[i], down[j], 1)
		a, b := r, r
		if i+1 < len(up) {
			a = up[i+1].start
		}
		if j+1 < len(down) {
			b = down[j+1].start
		}
		if min(a, b) >= r {
			break
		}
		if a <= b {
			i++
		}
		if b <= a {
			j++
		}
	}
	return l, r
}

// For n <= 4096 even the numerator of the fourth power sum is
// strictly below n^5 <= 2^60 when n is positive.
func prefixBH(n int64) [5]int64 {
	a := n * (n - 1) / 2
	b := a * (2*n - 1) / 3
	return [5]int64{n, a, b, a * a, b * (6*a - 1) / 5}
}

// Power sums on [l,r). The largest int64 expression outside the
// small-grid path is 2*r-1, below 2^51.
func momentsBH(m *[5]big.Int, l, r int64, fourth bool) {
	if r <= 4096 {
		hi, lo := prefixBH(r), prefixBH(l)
		for i := range m {
			m[i].SetInt64(hi[i] - lo[i])
		}
		return
	}
	var a, b, u, v, k big.Int
	m[0].SetInt64(r - l)
	a.SetInt64(l).Mul(&a, k.SetInt64(l-1)).Rsh(&a, 1)
	b.SetInt64(r).Mul(&b, k.SetInt64(r-1)).Rsh(&b, 1)
	m[1].Sub(&b, &a)
	m[3].Add(&b, &a).Mul(&m[3], &m[1])
	u.Mul(&a, k.SetInt64(2*l-1)).Quo(&u, k.SetInt64(3))
	v.Mul(&b, k.SetInt64(2*r-1)).Quo(&v, k.SetInt64(3))
	m[2].Sub(&v, &u)
	if fourth {
		a.Mul(&a, k.SetInt64(6)).Sub(&a, k.SetInt64(1))
		b.Mul(&b, k.SetInt64(6)).Sub(&b, k.SetInt64(1))
		m[4].Mul(&b, &v).Sub(&m[4], u.Mul(&u, &a)).Quo(&m[4], k.SetInt64(5))
	}
}

func boxBH(l, r, b, t int64, c [10]int64) *big.Int {
	out := new(big.Int)
	rows := [4][4]int{{0, 2, 5, 9}, {1, 4, 8}, {3, 7}, {6}}
	if max(r, t) <= 128 {
		// Even absolute terms together are at most 10*10^6*128^5.
		x0, x1, y0, y1 := prefixBH(l), prefixBH(r), prefixBH(b), prefixBH(t)
		var total int64
		for i, row := range rows {
			for j, index := range row[:4-i] {
				total += c[index] * (x1[i] - x0[i]) * (y1[j] - y0[j])
			}
		}
		return out.SetInt64(total)
	}
	var x, y [5]big.Int
	var w, k big.Int
	momentsBH(&x, l, r, false)
	momentsBH(&y, b, t, false)
	for i, row := range rows {
		w.SetInt64(0)
		for j, index := range row[:4-i] {
			if c[index] != 0 {
				k.SetInt64(c[index]).Mul(&k, &y[j])
				w.Add(&w, &k)
			}
		}
		if w.Sign() != 0 {
			out.Add(out, w.Mul(&w, &x[i]))
		}
	}
	return out
}

// For integral t=a*x+b, substitute into the cubic multiplying t by
// Horner's rule. Multiply each resulting term by t via adjacent moments.
func affineBH(l, r, a int64, b *big.Int, w *[15]int64) *big.Int {
	out := new(big.Int)
	if a == 0 && b.Sign() == 0 {
		return out
	}
	var m [5]big.Int
	var p [4]big.Int
	var slope, k big.Int
	slope.SetInt64(a)
	p[0].SetInt64(w[14])
	for i, row := range [3][4]int{{9, 13}, {5, 8, 12}, {2, 4, 7, 11}} {
		for j := i + 1; j >= 0; j-- {
			p[j].Mul(&p[j], b).Add(&p[j], k.SetInt64(w[row[j]]))
			if a != 0 && j != 0 {
				p[j].Add(&p[j], k.Mul(&p[j-1], &slope))
			}
		}
	}
	momentsBH(&m, l, r, a != 0 && p[3].Sign() != 0)
	for i := range p {
		if p[i].Sign() != 0 {
			m[i].Mul(&m[i], b)
			if a != 0 {
				m[i].Add(&m[i], k.Mul(&m[i+1], &slope))
			}
			out.Add(out, k.Mul(&p[i], &m[i]))
		}
	}
	return out
}

// Translate x to x+l in each coefficient of t^j separately. The
// largest shift degree is three, so all magnitudes are below 10^54.
func shiftedBH(l int64, w *[15]int64) (c [15]*big.Int) {
	var terms [15]big.Int
	for i, v := range w {
		c[i] = terms[i].SetInt64(v)
	}
	if l != 0 {
		var x, k big.Int
		x.SetInt64(l)
		for i, row := range [3][4]int{{2, 4, 7, 11}, {5, 8, 12}, {9, 13}} {
			for first := 2 - i; first >= 0; first-- {
				for j := first; j < 3-i; j++ {
					c[row[j]].Add(c[row[j]], k.Mul(&x, c[row[j+1]]))
				}
			}
		}
	}
	return
}

// Pay for each active edge once, even if the opposing side changes
// often. The exclusive top is floor(U)+1, the bottom is -floor(V).
func sideBH(l, r int64, hull []edgeBH, lower bool, w *[15]int64, fourth Quartic) *big.Int {
	out := new(big.Int)
	var k big.Int
	for i := len(hull) - 1; i >= 0 && l < r; i-- {
		e := hull[i]
		start := max(l, e.start)
		if start >= r {
			continue
		}
		a, d := e.a, e.d
		b := new(big.Int)
		if lower {
			a = -a
			b.SetInt64(d-1).Sub(b, e.b)
		} else {
			b.SetInt64(d).Add(b, e.b)
		}
		n, end := r-start, r
		r = start
		u, z := a/d, a%d
		if z == 0 {
			if d != 1 {
				b.Div(b, k.SetInt64(d))
			}
			out.Add(out, affineBH(start, end, u, b, w))
			continue
		}
		// Translate to x-start. The offset is at most 2*10^30+10^15.
		var x big.Int
		b.Add(b, x.SetInt64(start).Mul(&x, k.SetInt64(a)))
		// Round the slope to the nearest integer. The floor of the
		// residual is constant if its endpoints stay in the same cell.
		if 2*z > d {
			u++
			z -= d
		} else if 2*z < -d {
			u--
			z += d
		}
		if n-1 <= (d-1)/max(z, -z) {
			var origin, rem big.Int
			origin.DivMod(b, k.SetInt64(d), &rem)
			last := rem.Int64() + z*(n-1)
			// Two samples always fit a line. Here -d < last < 2*d.
			if n == 2 {
				u += (last+d)/d - 1
			}
			if n == 2 || last >= 0 && last < d {
				origin.Sub(&origin, x.SetInt64(start).Mul(&x, k.SetInt64(u)))
				out.Add(out, affineBH(start, end, u, &origin, w))
				continue
			}
		}
		out.Add(out, fourth(n, a, b, d, shiftedBH(start, w)))
	}
	return out
}

func gridBH(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	if width == 0 || height == 0 || c == [10]int64{} {
		return new(big.Int)
	}
	var s clipBH
	l, r, b, t := int64(0), width, int64(0), height
	upper, lower := 1, 1
	for _, e := range rules {
		switch {
		case e.V == 0 || height == 1:
			l, r = s.axisBH(l, r, e.U, e.W)
		case e.U == 0 || width == 1:
			b, t = s.axisBH(b, t, e.V, e.W)
		case e.V > 0:
			upper++
		default:
			lower++
		}
		if l >= r || b >= t {
			return new(big.Int)
		}
	}
	if upper+lower == 2 {
		return boxBH(l, r, b, t, c)
	}
	edges := make([]edgeBH, upper+lower)
	up, down := edges[:1:upper], edges[upper:upper+1]
	up[0] = edgeBH{0, 1, l, big.NewInt(t - 1)}
	down[0] = edgeBH{0, 1, l, big.NewInt(-b)}
	for _, e := range rules {
		if e.U == 0 || e.V == 0 {
			continue
		}
		if e.V > 0 {
			up = append(up, edgeBH{-e.U, e.V, l, e.W})
		} else {
			down = append(down, edgeBH{-e.U, -e.V, l, e.W})
		}
	}
	up, down = s.chainBH(up, l, r), s.chainBH(down, l, r)
	if len(up) == 1 && up[0].a == 0 && len(down) == 1 && down[0].a == 0 {
		return boxBH(l, r, b, t, c)
	}
	l, r = s.projectBH(l, r, up, down)
	if l >= r {
		return new(big.Int)
	}

	// A discrete primitive in y, multiplied by 12 to clear denominators.
	// Where U+V>=0, floor(U)+1 >= -floor(V), so thin empty columns
	// contribute zero without needing to locate individual grid points.
	w := [15]int64{
		2: 12*c[0] - 6*c[2] + 2*c[5], 4: 12*c[1] - 6*c[4] + 2*c[8],
		5: 6*c[2] - 6*c[5] + 3*c[9], 7: 12*c[3] - 6*c[7],
		8: 6*c[4] - 6*c[8], 9: 4*c[5] - 6*c[9],
		11: 12 * c[6], 12: 6 * c[7], 13: 4 * c[8], 14: 3 * c[9],
	}
	ans := sideBH(l, r, up, false, &w, fourth)
	if len(down) > 1 || down[0].a != 0 || b != 0 {
		ans.Sub(ans, sideBH(l, r, down, true, &w, fourth))
	}
	return ans.Quo(ans, big.NewInt(12))
}
