package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// An edge bounds either y or -y by (a*x+b)/d. Only the intercept is
// borrowed. The start of its winning span is measured in integer columns.
type edgeBO struct {
	a, d, start int64
	b           *big.Int
}

// Saturate before converting or negating a quotient. A larger displacement
// already crosses the entire box, even from the opposite extreme.
func clampBO(z *big.Int) int64 {
	const beyondBO int64 = 1_000_000_000_000_001
	if z.IsInt64() {
		return max(-beyondBO, min(beyondBO, z.Int64()))
	}
	return int64(z.Sign()) * beyondBO
}

// Intersect a nonnegative closed interval with a*x <= w.
func clipBO(lo, hi, a int64, w *big.Int) (int64, int64) {
	if a <= 0 && w.Sign() >= 0 {
		return lo, hi
	}
	if a >= 0 && w.Sign() < 0 {
		return 1, 0
	}
	var q big.Int
	if d := max(a, -a); d > 1 {
		w = q.Div(w, big.NewInt(d))
	}
	if a > 0 {
		return lo, min(hi, clampBO(w))
	}
	return max(lo, -clampBO(w)), hi
}

// Descending rational slopes. Magnitudes of the cross products are at
// most 10^30, so two unsigned words suffice.
func slopeBO(u, v edgeBO) int {
	if u.a < 0 {
		if v.a >= 0 {
			return 1
		}
		u, v = v, u
		u.a, v.a = -u.a, -v.a
	} else if v.a < 0 {
		return -1
	}
	h, l := bits.Mul64(uint64(u.a), uint64(v.d))
	r, s := bits.Mul64(uint64(v.a), uint64(u.d))
	if h > r || h == r && l > s {
		return -1
	}
	if h < r || h == r && l < s {
		return 1
	}
	return 0
}

// A new edge can only win a suffix. The two endpoint comparisons also
// dispose of equal slopes, so the division is strictly inside [lo,hi].
func hullBO(lines []edgeBO, lo, hi int64) []edgeBO {
	slices.SortFunc(lines, slopeBO)
	hull := lines[:0]
	var gap, drop, tmp big.Int
next:
	for _, e := range lines {
		e.start = lo
		for len(hull) > 0 {
			last := len(hull) - 1
			f := hull[last]
			d, r := big.NewInt(e.d), big.NewInt(f.d)
			drop.Mul(big.NewInt(f.a), d)
			drop.Sub(&drop, tmp.Mul(big.NewInt(e.a), r))
			gap.Mul(e.b, r)
			gap.Sub(&gap, tmp.Mul(f.b, d))
			if gap.Cmp(tmp.Mul(big.NewInt(hi), &drop)) >= 0 {
				continue next
			}
			if gap.Cmp(tmp.Mul(big.NewInt(f.start), &drop)) <= 0 {
				hull = hull[:last]
				continue
			}
			e.start = gap.Quo(&gap, &drop).Int64() + 1
			break
		}
		hull = append(hull, e)
	}
	return hull
}

func seekBO(h []edgeBO, i int, x int64) int {
	for i > 0 && h[i].start > x {
		i--
	}
	for i+1 < len(h) && h[i+1].start <= x {
		i++
	}
	return i
}

// The sum of the two lower envelopes is concave. Jump to the first x
// accepted by the current pair. Each unsuccessful jump changes at least
// one active edge and neither index backtracks.
func trimBO(top, bottom []edgeBO, x, limit, dir int64) int64 {
	i, j := 0, 0
	if dir < 0 {
		i, j = len(top)-1, len(bottom)-1
	}
	var gap, gain, tmp big.Int
	for {
		u, v := top[i], bottom[j]
		d, r := big.NewInt(u.d), big.NewInt(v.d)
		gain.Mul(big.NewInt(u.a), r)
		gain.Add(&gain, tmp.Mul(big.NewInt(v.a), d))
		gap.Mul(&gain, big.NewInt(x))
		gap.Add(&gap, tmp.Mul(u.b, r))
		gap.Add(&gap, tmp.Mul(v.b, d))
		if gap.Sign() >= 0 {
			return x
		}
		if dir < 0 {
			gain.Neg(&gain)
		}
		if gain.Sign() <= 0 {
			return limit + dir
		}
		x -= dir * clampBO(gap.Div(&gap, &gain))
		if dir*(x-limit) > 0 {
			return x
		}
		i, j = seekBO(top, i, x), seekBO(bottom, j, x)
	}
}

// Power sums for 0 <= x < n. Only the factors n-1 and 2*n-1 are
// evaluated at machine precision. Both have magnitude below 2*10^15.
func powersBO(m *[5]big.Int, n int64, degree int) {
	m[0].SetInt64(n)
	if degree >= 1 {
		m[1].Mul(&m[0], big.NewInt(n-1))
		m[1].Rsh(&m[1], 1)
	}
	if degree >= 2 {
		m[2].Mul(&m[1], big.NewInt(2*n-1))
		m[2].Quo(&m[2], big.NewInt(3))
	}
	if degree >= 3 {
		m[3].Mul(&m[1], &m[1])
	}
	if degree >= 4 {
		m[4].Mul(&m[1], big.NewInt(6))
		m[4].Sub(&m[4], big.NewInt(1))
		m[4].Mul(&m[4], &m[2])
		m[4].Quo(&m[4], big.NewInt(5))
	}
}

// Coefficients of t, t^2, t^3, t^4 in twelve times the cost summed
// for 0 <= y < t. Each has magnitude at most 20*10^6.
func primitiveBO(c [10]int64) [10]int64 {
	return [10]int64{
		12*c[0] - 6*c[2] + 2*c[5], 12*c[1] - 6*c[4] + 2*c[8], 12*c[3] - 6*c[7], 12 * c[6],
		6*(c[2]-c[5]) + 3*c[9], 6 * (c[4] - c[8]), 6 * c[7],
		4*c[5] - 6*c[9], 4 * c[8], 3 * c[9],
	}
}

// Translate the four coefficient rows from x to x+k by nested synthetic
// division. At degree <= 3 and 0 <= k < 10^15 the results are below 10^54.
func shiftBO(s *[10]big.Int, base *[10]int64, k int64) {
	for j, v := range base {
		s[j].SetInt64(v)
	}
	if k == 0 {
		return
	}
	z := big.NewInt(k)
	var tmp big.Int
	for _, span := range [3][2]int{{0, 3}, {4, 6}, {7, 8}} {
		for start := span[0]; start < span[1]; start++ {
			for j := span[1] - 1; j >= start; j-- {
				s[j].Add(&s[j], tmp.Mul(z, &s[j+1]))
			}
		}
	}
}

// Contract the rows of F/t by Horner's rule with t=q+p*x. The last
// factor t is absorbed into the moments instead of expanding F.
func affineBO(out *big.Int, n, p int64, q *big.Int, s *[10]big.Int, m *[5]big.Int) {
	slope := big.NewInt(p)
	var tmp big.Int
	for _, row := range [3][3]int{{7, 9, 1}, {4, 7, 2}, {0, 4, 3}} {
		for j := 0; j < row[2]; j++ {
			z := &s[row[1]+j]
			if z.Sign() == 0 {
				continue
			}
			i := row[0] + j
			s[i].Add(&s[i], tmp.Mul(z, q))
			if p != 0 {
				s[i+1].Add(&s[i+1], tmp.Mul(z, slope))
			}
		}
	}
	deg := 3
	for deg > 0 && (n == 1 || s[deg].Sign() == 0) {
		deg--
	}
	if p != 0 {
		powersBO(m, n, deg+1)
	} else {
		powersBO(m, n, deg)
	}
	var weight big.Int
	for j := 0; j <= deg; j++ {
		if s[j].Sign() == 0 {
			continue
		}
		weight.Mul(q, &m[j])
		if p != 0 {
			weight.Add(&weight, tmp.Mul(slope, &m[j+1]))
		}
		out.Add(out, tmp.Mul(&weight, &s[j]))
	}
}

// A slope between two integers can round to either integer throughout
// a short span. Check the available remainder in both directions without
// forming a product of the slope and the span length.
func straightBO(n, a, d, rem int64) (int64, bool) {
	if n == 1 {
		return 0, true
	}
	p, r := a/d, a%d
	if r < 0 {
		p--
		r += d
	}
	if r <= (d-1-rem)/(n-1) {
		return p, true
	}
	return p + 1, d-r <= rem/(n-1)
}

// Integrate one boundary independently. A corner on the opposite side
// never splits a call. Each fractional span gets its own immutable inputs.
func integrateBO(h []edgeBO, lower bool, lo, hi int64, base *[10]int64, fourth Quartic) *big.Int {
	out := new(big.Int)
	var local [10]big.Int
	var moments [5]big.Int
	var b, q, rem big.Int
	end := hi + 1
	for i := len(h) - 1; i >= 0 && end > lo; i-- {
		e := h[i]
		if e.start >= end {
			continue
		}
		k := max(lo, e.start)
		n, a, d := end-k, e.a, e.d
		// The shifted numerator has magnitude at most 2*10^30+10^15.
		b.Mul(big.NewInt(k), big.NewInt(a))
		b.Add(&b, e.b)
		if lower {
			a = -a
			b.Sub(big.NewInt(d-1), &b)
		} else {
			b.Add(&b, big.NewInt(d))
		}
		q.DivMod(&b, big.NewInt(d), &rem)
		if p, ok := straightBO(n, a, d, rem.Int64()); ok {
			if p != 0 || q.Sign() != 0 {
				shiftBO(&local, base, k)
				affineBO(out, n, p, &q, &local, &moments)
			}
		} else {
			var s [10]big.Int
			shiftBO(&s, base, k)
			z := new(big.Int)
			weights := [15]*big.Int{z, z, &s[0], z, &s[1], &s[4], z, &s[2], &s[5], &s[7], z, &s[3], &s[6], &s[8], &s[9]}
			out.Add(out, fourth(n, a, new(big.Int).Set(&b), d, weights))
		}
		end = k
	}
	return out
}

func gridBO(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	if width == 0 || height == 0 || c == [10]int64{} {
		return new(big.Int)
	}
	lo, hi, low, high := int64(0), width-1, int64(0), height-1
	for _, r := range rules {
		if r.V == 0 {
			lo, hi = clipBO(lo, hi, r.U, r.W)
		} else if r.U == 0 {
			low, high = clipBO(low, high, r.V, r.W)
		}
		if lo > hi || low > high {
			return new(big.Int)
		}
	}

	// Use the shorter axis for the outer sum.
	swap := high-low < hi-lo
	if swap {
		lo, hi, low, high = low, high, lo, hi
		c = [10]int64{c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6]}
	}
	var buf [50]edgeBO
	left, right := 1, len(buf)-1
	var x, y, z big.Int
	for _, r := range rules {
		u, v := r.U, r.V
		if u == 0 || v == 0 {
			continue
		}
		if swap {
			u, v = v, u
		}
		// Ignore constraints satisfied even at the worst corner. The
		// best possible y gives a necessary condition on x alone.
		worst := hi
		if u < 0 {
			worst = lo
		}
		bestY, worstY := low, high
		if v < 0 {
			bestY, worstY = high, low
		}
		x.Mul(big.NewInt(u), big.NewInt(worst))
		y.Mul(big.NewInt(v), big.NewInt(worstY))
		if z.Add(&x, &y).Cmp(r.W) <= 0 {
			continue
		}
		y.Mul(big.NewInt(v), big.NewInt(bestY))
		z.Sub(r.W, &y)
		if x.Cmp(&z) > 0 {
			lo, hi = clipBO(lo, hi, u, &z)
			if lo > hi {
				return new(big.Int)
			}
		}
		if v > 0 {
			buf[left] = edgeBO{-u, v, lo, r.W}
			left++
		} else {
			right--
			buf[right] = edgeBO{-u, -v, lo, r.W}
		}
	}
	if left == 1 && right == len(buf)-1 && c == [10]int64{c[0]} {
		area := new(big.Int).Mul(big.NewInt(hi-lo+1), big.NewInt(high-low+1))
		return area.Mul(area, big.NewInt(c[0]))
	}
	buf[0] = edgeBO{0, 1, lo, big.NewInt(high)}
	buf[len(buf)-1] = edgeBO{0, 1, lo, big.NewInt(-low)}
	top, bottom := hullBO(buf[:left], lo, hi), hullBO(buf[right:], lo, hi)
	if left > 1 && right < len(buf)-1 {
		lo = trimBO(top, bottom, lo, hi, 1)
		if lo > hi {
			return new(big.Int)
		}
		hi = trimBO(top, bottom, hi, lo, -1)
		if lo > hi {
			return new(big.Int)
		}
	}

	// For U limiting y and V limiting -y, U+V >= 0 leaves precisely
	// [-floor(V), 1+floor(U)). An empty column has equal endpoints.
	base := primitiveBO(c)
	ans := integrateBO(top, false, lo, hi, &base, fourth)
	if len(bottom) > 1 || bottom[0].a != 0 || low != 0 {
		ans.Sub(ans, integrateBO(bottom, true, lo, hi, &base, fourth))
	}
	return ans.Quo(ans, big.NewInt(12))
}
