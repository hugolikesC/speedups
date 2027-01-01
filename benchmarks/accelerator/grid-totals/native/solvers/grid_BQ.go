package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// Keep the upper bound and the NEGATIVE of the lower bound as minima of
// real lines (a*x+b)/d. A line wins at integer columns beginning at start.
// Only b is borrowed, and the two hulls use a private array of lines.
type edgeBQ struct {
	a, d, start int64
	b           *big.Int
}

type cutsBQ struct{ m, k, t, u, v, x big.Int }

// Restrict [lo,hi) to m*x+k >= 0. Keep the quotient wide until it is
// known to fit. The endpoints are nonnegative throughout.
func (w *cutsBQ) clipBQ(lo, hi int64) (int64, int64) {
	m, k := &w.m, &w.k
	if k.Sign() < 0 {
		if m.Sign() <= 0 {
			return hi, hi
		}
		k.Neg(k.Div(k, m))
		if !k.IsInt64() {
			return hi, hi
		}
		lo = max(lo, k.Int64())
	} else if m.Sign() < 0 {
		k.Quo(k, m.Neg(m))
		if k.IsInt64() && k.Int64() < hi {
			hi = k.Int64() + 1
		}
	}
	return lo, hi
}

// Signed cross products computed in two words. For a negative slope
// numerator the unsigned multiplication included an extra 2^64*d.
// The difference has magnitude at most 2*10^30, so its sign is exact.
func decreasingBQ(p, q edgeBQ) int {
	h, l := bits.Mul64(uint64(q.a), uint64(p.d))
	x, y := bits.Mul64(uint64(p.a), uint64(q.d))
	h -= uint64((q.a >> 63) & p.d)
	x -= uint64((p.a >> 63) & q.d)
	lo, borrow := bits.Sub64(l, y, 0)
	hi, _ := bits.Sub64(h, x, borrow)
	if int64(hi) < 0 {
		return -1
	}
	if hi|lo != 0 {
		return 1
	}
	return 0
}

// Restrict to p + sign*q >= 0. For magnitudes below 2^31, twice
// the largest cross product plus one fits. Otherwise use big integers.
func (w *cutsBQ) pairBQ(p, q edgeBQ, sign, lo, hi int64) (int64, int64) {
	const boundBQ = 1 << 31
	if p.d < boundBQ && q.d < boundBQ && -boundBQ < p.a && p.a < boundBQ &&
		-boundBQ < q.a && q.a < boundBQ && p.b.BitLen() <= 31 && q.b.BitLen() <= 31 {
		m := p.a*q.d + sign*q.a*p.d
		k := p.b.Int64()*q.d + sign*q.b.Int64()*p.d
		if k < 0 {
			if m <= 0 {
				return hi, hi
			}
			lo = max(lo, (-1-k)/m+1)
		} else if m < 0 {
			hi = min(hi, k/(-m)+1)
		}
		return lo, hi
	}
	w.u.SetInt64(q.d)
	w.v.SetInt64(sign * p.d)
	w.m.Mul(w.x.SetInt64(p.a), &w.u)
	w.m.Add(&w.m, w.t.Mul(w.x.SetInt64(q.a), &w.v))
	w.k.Mul(p.b, &w.u)
	w.k.Add(&w.k, w.t.Mul(q.b, &w.v))
	return w.clipBQ(lo, hi)
}

// In descending slope order the new minimum can only replace a suffix.
// Discard a line if its last winning column precedes its first.
func (w *cutsBQ) chainBQ(lines []edgeBQ, lo, hi int64) []edgeBQ {
	slices.SortFunc(lines, decreasingBQ)
	h := lines[:0]
	for _, q := range lines {
		q.start = lo
		for len(h) > 0 {
			p := h[len(h)-1]
			x, _ := w.pairBQ(p, q, -1, p.start, hi)
			if x > p.start {
				q.start = x
				break
			}
			h = h[:len(h)-1]
		}
		if q.start < hi {
			h = append(h, q)
		}
	}
	return h
}

// Sum t(x)=r+s*x+floor((a*x+b)/d), where a and b are residues.
// Each descent exchanges levels and columns in the residual staircase.
// Its height h is at most n, so the two-word division cannot overflow.
func countBQ(n, r, s, a, b, d int64) *big.Int {
	var sum, k, f big.Int
	for {
		// Initially both endpoint values of t are in [0,height], so
		// |s|*(n-1) <= height+n. Later (h-1)*floor(d/a) <= n.
		k.SetInt64(2*r + s*(n-1))
		sum.Add(&sum, k.Mul(&k, f.SetInt64(n)))
		if a == 0 {
			break
		}
		hi, lo := bits.Mul64(uint64(a), uint64(n))
		lo, carry := bits.Add64(lo, uint64(b), 0)
		h, z := bits.Div64(hi+carry, lo, uint64(d))
		if h == 0 {
			break
		}
		n, r, s = int64(h), int64(z)/a, d/a
		a, b, d = d%a, int64(z)%a, a
	}
	return sum.Rsh(&sum, 1)
}

func powersBQ(p *[5]big.Int, n int64, quartic bool) {
	p[0].SetInt64(n)
	// The largest product S2*(6*S1-1) is at most n^5 <= 2^60 here.
	if n <= 4096 {
		u := n * (n - 1) / 2
		v := u * (2*n - 1) / 3
		p[1].SetInt64(u)
		p[2].SetInt64(v)
		p[3].SetInt64(u * u)
		if quartic {
			p[4].SetInt64(v * (6*u - 1) / 5)
		}
		return
	}
	var t big.Int
	p[1].Mul(&p[0], t.SetInt64(n-1))
	p[1].Rsh(&p[1], 1)
	p[2].Mul(&p[1], t.SetInt64(2*n-1))
	p[2].Quo(&p[2], big.NewInt(3))
	p[3].Mul(&p[1], &p[1])
	if quartic {
		t.Mul(&p[1], big.NewInt(6))
		t.Sub(&t, big.NewInt(1))
		p[4].Mul(&t, &p[2])
		p[4].Quo(&p[4], big.NewInt(5))
	}
}

func rangeBQ(m *[5]big.Int, lo, hi int64, quartic bool) {
	powersBQ(m, hi, quartic)
	if lo != 0 {
		var prev [5]big.Int
		powersBQ(&prev, lo, quartic)
		for i := range m {
			m[i].Sub(&m[i], &prev[i])
		}
	}
}

// Independent axes need only two sets of power sums.
func boxBQ(left, right, bottom, top int64, c [10]int64) *big.Int {
	var sum, m, t big.Int
	if c == [10]int64{c[0]} {
		sum.Mul(m.SetInt64(right-left), t.SetInt64(top-bottom))
		return sum.Mul(&sum, t.SetInt64(c[0]))
	}
	var x, y [5]big.Int
	rangeBQ(&x, left, right, false)
	rangeBQ(&y, bottom, top, false)
	for k := 0; k <= 3; k++ {
		for j := 0; j <= k; j++ {
			if a := c[k*(k+1)/2+j]; a != 0 {
				m.Mul(&x[k-j], &y[j])
				sum.Add(&sum, m.Mul(&m, t.SetInt64(a)))
			}
		}
	}
	return &sum
}

// When t = r+s*(x-lo), form mixed moments directly. In ascending i,
// M(i,j+1) = (r-s*lo)*M(i,j) + s*M(i+1,j) can overwrite M(i,j).
func straightBQ(lo, hi, r, s int64, p *[10]int64) *big.Int {
	var moments [5]big.Int
	rangeBQ(&moments, lo, hi, s != 0)
	var sum, base, slope, t big.Int
	slope.SetInt64(s)
	base.Mul(&slope, t.SetInt64(lo))
	base.Sub(t.SetInt64(r), &base)
	k := 0
	for j := 1; j <= 4; j++ {
		for i := 0; i <= 4-j; i++ {
			z := &moments[i]
			z.Mul(z, &base)
			if s != 0 {
				z.Add(z, t.Mul(&moments[i+1], &slope))
			}
			if p[k] != 0 {
				t.SetInt64(p[k])
				sum.Add(&sum, t.Mul(&t, z))
			}
			k++
		}
	}
	return &sum
}

// Translate the x powers of each coefficient of t^j to the local
// coordinate x-lo by nested multiplication. Each original coefficient
// is at most 2*10^7, and shifting a cubic by lo <= 10^15 stays below 10^53.
func weightsBQ(p *[10]int64, lo int64) (out [15]*big.Int) {
	var coeff [15]big.Int
	for i := range out {
		out[i] = &coeff[i]
	}
	var row [4]*big.Int
	var shift, t big.Int
	shift.SetInt64(lo)
	k := 0
	for j := 1; j <= 4; j++ {
		for i := 0; i <= 4-j; i++ {
			row[i] = out[(i+j)*(i+j+1)/2+j]
			row[i].SetInt64(p[k])
			k++
		}
		if lo != 0 {
			for start := 3 - j; start >= 0; start-- {
				for i := start; i < 4-j; i++ {
					row[i].Add(row[i], t.Mul(row[i+1], &shift))
				}
			}
		}
	}
	return
}

// t is the exclusive top or the inclusive bottom. The shifted intercept
// has magnitude at most 2*10^30+10^15. Its quotient is a row boundary.
func spanBQ(e edgeBQ, lo, hi, flat int64, lower bool, p *[10]int64, fourth Quartic) *big.Int {
	n, a, d := hi-lo, e.a, e.d
	if a == 0 { // Horizontal caps already have the exact row boundary.
		if p == nil {
			return new(big.Int).Mul(big.NewInt(n), big.NewInt(flat))
		}
		return straightBQ(lo, hi, flat, 0, p)
	}
	var b, q, res big.Int
	b.Mul(q.SetInt64(a), res.SetInt64(lo))
	b.Add(&b, e.b)
	if lower {
		a = -a
		b.Neg(&b)
		b.Add(&b, q.SetInt64(d-1))
	} else {
		b.Add(&b, q.SetInt64(d))
	}
	q.DivMod(&b, big.NewInt(d), &res)
	r, z := q.Int64(), res.Int64()
	s, rem := a/d, a%d
	if rem < 0 {
		s--
		rem += d
	}
	if p == nil {
		return countBQ(n, r, s, rem, z, d)
	}

	// The residual increases by zero or one. If its steps are uniform
	// the whole span is affine. Divide before comparing to avoid n*d.
	if n == 1 {
		s = 0
	} else if rem != 0 && n-1 > (d-1-z)/rem {
		if n-1 > z/(d-rem) {
			return fourth(n, a, &b, d, weightsBQ(p, lo))
		}
		s++
	}
	if r == 0 && s == 0 {
		return new(big.Int)
	}
	return straightBQ(lo, hi, r, s, p)
}

func gridBQ(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	total := new(big.Int)
	if width == 0 || height == 0 || c == [10]int64{} {
		return total
	}
	var w cutsBQ
	var lines [50]edgeBQ // 48 inequalities plus two horizontal caps
	u, l := 0, len(lines)
	left, right, bottom, top := int64(0), width, int64(0), height
	for _, rule := range rules {
		a, v, b := -rule.U, rule.V, rule.W
		if v == 0 || a == 0 {
			w.k.Set(b)
			if v == 0 {
				w.m.SetInt64(a)
				left, right = w.clipBQ(left, right)
			} else {
				w.m.SetInt64(-v)
				bottom, top = w.clipBQ(bottom, top)
			}
			if left >= right || bottom >= top {
				return total
			}
		} else if v > 0 {
			lines[u] = edgeBQ{a, v, 0, b}
			u++
		} else {
			l--
			lines[l] = edgeBQ{a, -v, 0, b}
		}
	}

	if u == 0 && l == len(lines) {
		return boxBQ(left, right, bottom, top, c)
	}

	// A real column interval [L,U] is nonempty iff every upper line
	// plus every negated lower line is nonnegative. It suffices to cut
	// by the pairs encountered while merging the two envelopes. Empty
	// integer columns inside the resulting interval have ceil(L)=floor(U)+1.
	lines[u] = edgeBQ{0, 1, 0, big.NewInt(top - 1)}
	lines[l-1] = edgeBQ{0, 1, 0, big.NewInt(-bottom)}
	upper := w.chainBQ(lines[:u+1], left, right)
	lower := w.chainBQ(lines[l-1:], left, right)
	for i, j := 0, 0; i < len(upper) && j < len(lower); {
		left, right = w.pairBQ(upper[i], lower[j], 1, left, right)
		if left >= right {
			return total
		}
		// Equal starts can visit one extra pair. Its cut is also necessary.
		if i+1 == len(upper) || j+1 < len(lower) && lower[j+1].start < upper[i+1].start {
			j++
		} else {
			i++
		}
	}

	// Twelve times the discrete primitive sum over 0 <= y < t, in
	// rows t, t^2, t^3, t^4, each ordered by increasing power of x.
	var p *[10]int64
	if c != [10]int64{c[0]} {
		p = &[10]int64{
			12*c[0] - 6*c[2] + 2*c[5], 12*c[1] - 6*c[4] + 2*c[8], 12*c[3] - 6*c[7], 12 * c[6],
			6*c[2] - 6*c[5] + 3*c[9], 6*c[4] - 6*c[8], 6 * c[7],
			4*c[5] - 6*c[9], 4 * c[8], 3 * c[9],
		}
	}
	// Sum each entire winning span only once, regardless of any
	// changes on the opposite edge. A constant charge needs only counts.
	for side, h := range [2][]edgeBQ{upper, lower} {
		stop := right
		for i := len(h) - 1; i >= 0 && stop > left; i-- {
			e := h[i]
			start := max(left, e.start)
			if start >= stop {
				continue
			}
			if side == 0 {
				total.Add(total, spanBQ(e, start, stop, top, false, p, fourth))
			} else if e.a != 0 || bottom != 0 {
				total.Sub(total, spanBQ(e, start, stop, bottom, true, p, fourth))
			}
			stop = start
		}
	}
	if p == nil {
		return total.Mul(total, big.NewInt(c[0]))
	}
	return total.Quo(total, big.NewInt(12))
}
