package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// Each side is a minimum of (a*x+b)/d, bounding either y or -y.
// Only pointers to immutable intercepts move when sorting a side.
type edgeBU struct {
	a, d, first, last int64
	b                 *big.Int
}

const pastBU int64 = 1_000_000_000_000_000

// Integer x>=0 with m*x+b >= 0. Neither argument can be MinInt64.
func rangeBU(m, b int64) (int64, int64) {
	if b < 0 {
		if m <= 0 {
			return pastBU, -1
		}
		return 1 + (-b-1)/m, pastBU
	}
	if m < 0 {
		return 0, b / (-m)
	}
	return 0, pastBU
}

func wideBU(m, b *big.Int) (int64, int64) {
	var q big.Int
	if b.Sign() < 0 {
		if m.Sign() <= 0 {
			return pastBU, -1
		}
		q.Div(b, m)
		if !q.IsInt64() || q.Int64() <= -pastBU {
			return pastBU, -1
		}
		return -q.Int64(), pastBU
	}
	if m.Sign() < 0 {
		var den big.Int
		q.Quo(b, den.Neg(m))
		if q.IsInt64() {
			return 0, q.Int64()
		}
	}
	return 0, pastBU
}

func clipBU(lo, hi, u int64, w *big.Int) (int64, int64) {
	var left, right int64
	if w.BitLen() <= 63 {
		left, right = rangeBU(-u, w.Int64())
	} else {
		left, right = wideBU(big.NewInt(-u), w)
	}
	return max(lo, left), min(hi, right)
}

// Intersect p+q>=0 (opposite sides) or p-q>=0 (competing lines).
// With 31-bit magnitudes even the sum of two products fits in int64.
func meetBU(p, q edgeBU, plus, small bool) (int64, int64) {
	k := p.d
	if !plus {
		k = -k
	}
	if small {
		return rangeBU(p.a*q.d+q.a*k, p.b.Int64()*q.d+q.b.Int64()*k)
	}
	var m, b, t big.Int
	m.Mul(big.NewInt(p.a), big.NewInt(q.d))
	m.Add(&m, t.Mul(big.NewInt(q.a), big.NewInt(k)))
	b.Mul(p.b, big.NewInt(q.d))
	b.Add(&b, t.Mul(q.b, big.NewInt(k)))
	return wideBU(&m, &b)
}

// The high limb of uint64(a)*d includes an extra d for negative a.
// Subtract it in signed arithmetic. Both high limbs are below 10^15.
func orderBU(p, q edgeBU) int {
	h, l := bits.Mul64(uint64(p.a), uint64(q.d))
	j, k := bits.Mul64(uint64(q.a), uint64(p.d))
	u, v := int64(h)-(p.a>>63&q.d), int64(j)-(q.a>>63&p.d)
	if u > v || u == v && l > k {
		return -1
	}
	if u < v || u == v && l < k {
		return 1
	}
	return 0
}

// Each new line can win only a suffix of the columns. Remove a
// predecessor if it loses even its first column. On equal slopes the
// winning line takes everything, including all exact ties.
func chainBU(lines []edgeBU, lo, hi int64, small bool) []edgeBU {
	slices.SortFunc(lines, orderBU)
	used := 0
	for _, e := range lines {
		e.first, e.last = lo, hi
		for used > 0 {
			prev := lines[used-1]
			cut, _ := meetBU(prev, e, false, small)
			if cut > prev.first {
				e.first = cut
				break
			}
			used--
		}
		if e.first <= hi {
			if used > 0 {
				lines[used-1].last = e.first - 1
			}
			lines[used] = e
			used++
		}
	}
	return lines[:used]
}

// Power sums to degree three on the inclusive interval.
func momentsBU(lo, hi int64, s *[5]big.Int) {
	n := hi - lo + 1
	s[0].SetInt64(n)
	s[1].Mul(&s[0], big.NewInt(lo+hi)).Rsh(&s[1], 1)
	s[2].Mul(&s[0], big.NewInt(n-1))
	s[2].Mul(&s[2], big.NewInt(2*n-1)).Quo(&s[2], big.NewInt(6))
	var t big.Int
	if lo > 0 {
		t.Mul(big.NewInt(lo), big.NewInt(hi))
		s[2].Add(&s[2], t.Mul(&t, &s[0]))
	}
	t.Mul(big.NewInt(lo), big.NewInt(lo-1))
	s[3].Mul(big.NewInt(hi), big.NewInt(hi+1))
	t.Add(&t, &s[3])
	s[3].Mul(&s[1], &t).Rsh(&s[3], 1)
}

func rectangleBU(left, right, bottom, top int64, c [10]int64) *big.Int {
	if c == [10]int64{c[0]} {
		area := new(big.Int).Mul(big.NewInt(right-left+1), big.NewInt(top-bottom+1))
		return area.Mul(area, big.NewInt(c[0]))
	}
	var x, y [5]big.Int
	momentsBU(left, right, &x)
	momentsBU(bottom, top, &y)
	result := new(big.Int)
	var t big.Int
	k := 0
	for deg := 0; deg <= 3; deg++ {
		for j := 0; j <= deg; j++ {
			if c[k] != 0 {
				t.Mul(&x[deg-j], &y[j])
				t.Mul(&t, big.NewInt(c[k]))
				result.Add(result, &t)
			}
			k++
		}
	}
	return result
}

// Substitute x=start+i in the discrete primitive, whose constant
// in t is zero. Repeated descending additions implement the binomial
// coefficients. Each translated coefficient is below 10^53.
func shiftBU(base [15]*big.Int, start int64) [15]*big.Int {
	if start == 0 {
		return base
	}
	var moved [6]big.Int
	for j, k := range [...]int{2, 4, 7, 5, 8, 9} {
		base[k] = moved[j].Set(base[k])
	}
	x := big.NewInt(start)
	var z big.Int
	for _, pair := range [...][2]int{{7, 11}, {4, 7}, {2, 4}, {7, 11}, {4, 7}, {7, 11},
		{8, 12}, {5, 8}, {8, 12}, {9, 13}} {
		i, j := pair[0], pair[1]
		if base[j].Sign() != 0 {
			base[i].Add(base[i], z.Mul(x, base[j]))
		}
	}
	return base
}

// Integral slopes need only the ordinary moments. Each multiplication
// by a*x+b converts the current row into moments of the next power of t.
func affineBU(n, a int64, b *big.Int, c [15]*big.Int) *big.Int {
	var s [5]big.Int
	momentsBU(0, n-1, &s)
	var tmp big.Int
	tmp.Mul(&s[1], big.NewInt(6)).Sub(&tmp, big.NewInt(1))
	s[4].Mul(&tmp, &s[2]).Quo(&s[4], big.NewInt(5))
	out := new(big.Int)
	slope := big.NewInt(a)
	for j := 1; j <= 4; j++ {
		for i := 0; i <= 4-j; i++ {
			tmp.Mul(&s[i], b)
			s[i].Mul(&s[i+1], slope).Add(&s[i], &tmp)
			w := c[(i+j)*(i+j+1)/2+j]
			if w.Sign() != 0 {
				out.Add(out, tmp.Mul(w, &s[i]))
			}
		}
	}
	return out
}

// Sum one maximal edge without splitting it when the opposite side
// changes. For a bound on -y use -floor(z/d) = floor((d-1-z)/d).
func pieceBU(e edgeBU, lower bool, lo, hi int64, c [10]int64, base [15]*big.Int, fourth Quartic) *big.Int {
	a, d, n := e.a, e.d, hi-lo+1
	b := new(big.Int)
	if lower {
		a = -a
		b.Sub(big.NewInt(d-1), e.b)
	} else {
		b.Add(e.b, big.NewInt(d))
	}
	if lo != 0 && a != 0 {
		var shift big.Int
		b.Add(b, shift.Mul(big.NewInt(a), big.NewInt(lo)))
	}
	// Conditional multiplication here bounds the span by d-1.
	if n == 1 || absBU(a) <= (d-1)/(n-1) {
		var t, rem big.Int
		t.DivMod(b, big.NewInt(d), &rem)
		last := rem.Int64() + a*(n-1)
		if last >= 0 && last < d {
			// The grid clips both prefix lengths to [0,height].
			if t.Sign() == 0 {
				return new(big.Int)
			}
			z := rectangleBU(lo, hi, 0, t.Int64()-1, c)
			return z.Mul(z, big.NewInt(12))
		}
	}
	weights := shiftBU(base, lo)
	if a%d == 0 {
		b.Div(b, big.NewInt(d))
		return affineBU(n, a/d, b, weights)
	}
	return fourth(n, a, b, d, weights)
}

func absBU(x int64) int64 {
	if x < 0 {
		return -x
	}
	return x
}

// Sorting m mixed rules costs O(m log m). Each line enters its chain
// at most once and contributes at most one rounded sum.
func gridBU(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	out := new(big.Int)
	if width == 0 || height == 0 || c == [10]int64{} {
		return out
	}
	lo, hi, bot, top := int64(0), width-1, int64(0), height-1
	var buf [48]Rule
	mixed, bias := buf[:0], 0
	small := width <= 1<<31 && height <= 1<<31
	for _, r := range rules {
		u, v := r.U, r.V
		if v == 0 {
			lo, hi = clipBU(lo, hi, u, r.W)
		} else if u == 0 {
			bot, top = clipBU(bot, top, v, r.W)
		} else {
			mixed = append(mixed, r)
			small = small && absBU(u) < 1<<31 && absBU(v) < 1<<31 && r.W.BitLen() <= 31
			if v%u == 0 {
				bias++
			}
			if u%v == 0 {
				bias--
			}
		}
	}
	if lo > hi || bot > top {
		return out
	}
	if len(mixed) == 0 {
		return rectangleBU(lo, hi, bot, top, c)
	}

	// Prefer the direction with more integral slopes unless there are
	// at most four columns in one orientation.
	swap := bias > 0 || (bias == 0 && hi-lo > top-bot)
	if min(hi-lo, top-bot) < 4 {
		swap = hi-lo > top-bot
	}
	if swap {
		lo, hi, bot, top = bot, top, lo, hi
		for i, r := range mixed {
			mixed[i].U, mixed[i].V = r.V, r.U
		}
		c = [10]int64{c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6]}
	}
	if hi-lo < 4 {
		var w big.Int
		for x := lo; x <= hi; x++ {
			b, t := bot, top
			for _, r := range mixed {
				w.Mul(big.NewInt(x), big.NewInt(r.U))
				w.Sub(r.W, &w)
				b, t = clipBU(b, t, r.V, &w)
				if b > t {
					break
				}
			}
			if b <= t {
				out.Add(out, rectangleBU(x, x, b, t, c))
			}
		}
		return out
	}

	var pool [50]edgeBU
	up, down := 1, len(pool)-1
	pool[0] = edgeBU{0, 1, 0, 0, big.NewInt(top)}
	pool[down] = edgeBU{0, 1, 0, 0, big.NewInt(-bot)}
	for _, r := range mixed {
		u, v := r.U, r.V
		if v > 0 {
			pool[up] = edgeBU{-u, v, 0, 0, r.W}
			up++
		} else {
			down--
			pool[down] = edgeBU{-u, -v, 0, 0, r.W}
		}
	}
	upper := chainBU(pool[:up], lo, hi, small)
	lower := chainBU(pool[down:], lo, hi, small)
	if len(upper) == 1 && len(lower) == 1 && upper[0].a == 0 && lower[0].a == 0 {
		return rectangleBU(lo, hi, bot, top, c)
	}

	// Every upper/lower pair imposes a global nonnegative gap. Only
	// pairs active together can witness an infeasible column.
	for i, j := 0, 0; ; {
		left, right := meetBU(upper[i], lower[j], true, small)
		lo, hi = max(lo, left), min(hi, right)
		if lo > hi {
			return out
		}
		s, t := upper[i].last, lower[j].last
		if min(s, t) >= hi {
			break
		}
		if s <= t {
			i++
		}
		if t <= s {
			j++
		}
	}

	// Twelve times the inclusive cost up to y=t-1. A real section with
	// no integer points has equal prefix lengths, giving exactly zero.
	raw := [15]int64{2: 12*c[0] - 6*c[2] + 2*c[5], 4: 12*c[1] - 6*c[4] + 2*c[8],
		5: 6*(c[2]-c[5]) + 3*c[9], 7: 12*c[3] - 6*c[7], 8: 6 * (c[4] - c[8]), 9: 4*c[5] - 6*c[9],
		11: 12 * c[6], 12: 6 * c[7], 13: 4 * c[8], 14: 3 * c[9]}
	var cells [15]big.Int
	var base [15]*big.Int
	for i, k := range raw {
		base[i] = cells[i].SetInt64(k)
	}
	for side, chain := range [2][]edgeBU{upper, lower} {
		for _, e := range chain {
			left, right := max(e.first, lo), min(e.last, hi)
			if left > right || (side == 1 && e.a == 0 && bot == 0) {
				continue
			}
			z := pieceBU(e, side == 1, left, right, c, base, fourth)
			if side == 0 {
				out.Add(out, z)
			} else {
				out.Sub(out, z)
			}
		}
	}
	return out.Quo(out, big.NewInt(12))
}
