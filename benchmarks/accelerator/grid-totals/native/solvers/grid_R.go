package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// An edge bounds y or -y above by (a*x+b)/d, starting at column start.
// The rational intercept is borrowed read-only.
type edgeR struct {
	a, d, start int64
	b           *big.Int
}

// Sort slopes descending. For signed a times positive d, the unsigned
// product's high word is below d. Subtract d there when a is negative.
func slopeR(l, r edgeR) int {
	hi, lo := bits.Mul64(uint64(l.a), uint64(r.d))
	hj, lj := bits.Mul64(uint64(r.a), uint64(l.d))
	i := int64(hi) - ((l.a >> 63) & r.d)
	j := int64(hj) - ((r.a >> 63) & l.d)
	if i > j || i == j && lo > lj {
		return -1
	}
	if i < j || i == j && lo < lj {
		return 1
	}
	return 0
}

// Reuse wide registers for intersections. The difference of scaled
// intercepts can have magnitude 2*10^45, requiring 151 bits.
type geometryR struct {
	slope, base, s, t, p, q, r big.Int
}

// Form the numerator of l-r for insertion or l+r for feasibility.
func (w *geometryR) pairR(l, r edgeR, plus bool) {
	w.s.SetInt64(r.d)
	w.t.SetInt64(l.d)
	if !plus {
		w.t.Neg(&w.t)
	}
	w.slope.Mul(w.p.SetInt64(l.a), &w.s)
	w.slope.Add(&w.slope, w.q.Mul(w.p.SetInt64(r.a), &w.t))
	w.base.Mul(l.b, &w.s)
	w.base.Add(&w.base, w.r.Mul(r.b, &w.t))
}

// Only the position relative to [0,10^15) matters. Saturate distant
// crossings before converting to int64 or negating the quotient.
func (w *geometryR) crossR() int64 {
	w.base.Div(&w.base, &w.slope)
	if w.base.BitLen() > 50 {
		return int64(w.base.Sign()) << 51
	}
	return w.base.Int64()
}

// Clip by slope*x + base >= 0.
func (w *geometryR) clipR(lo, hi int64) (int64, int64) {
	switch w.slope.Sign() {
	case 0:
		if w.base.Sign() < 0 {
			return 1, 0
		}
	case 1:
		if w.base.Sign() < 0 {
			lo = max(lo, -w.crossR())
		}
	case -1:
		w.slope.Neg(&w.slope)
		hi = min(hi, w.crossR())
	}
	return lo, hi
}

// As slopes decrease, a new line takes a suffix of the integer
// envelope. Pop lines it covers completely. Equal slopes keep only
// the tighter bound. Each line is pushed and popped at most once.
func (w *geometryR) hullR(lines []edgeR, lo, hi int64) []edgeR {
	slices.SortFunc(lines, slopeR)
	hull := lines[:0]
next:
	for _, e := range lines {
		e.start = lo
		for len(hull) > 0 {
			j := len(hull) - 1
			last := hull[j]
			w.pairR(last, e, false)
			if w.slope.Sign() == 0 {
				if w.base.Sign() <= 0 {
					continue next
				}
			} else {
				start := -w.crossR()
				if start > hi {
					continue next
				}
				if start > last.start {
					e.start = start
					break
				}
			}
			hull = hull[:j]
		}
		hull = append(hull, e)
	}
	return hull
}

func activeR(h []edgeR, x int64) edgeR {
	l, r := 0, len(h)
	for l+1 < r {
		mid := (l + r) / 2
		if h[mid].start <= x {
			l = mid
		} else {
			r = mid
		}
	}
	return h[l]
}

// Index of x^i * t^j in the supplied order.
func indexR(i, j int) int { return (i+j)*(i+j+1)/2 + j }

// A box needs only the products of four one-dimensional moments.
// Here a and b are the triangular numbers at r and l-1, so the
// first moment is a-b and the third is (a-b)*(a+b).
func boxR(lo, hi, low, high int64, c [10]int64) *big.Int {
	var sums [2][4]big.Int
	var a, b, k, t big.Int
	for i, bounds := range [2][2]int64{{lo, hi}, {low, high}} {
		l, r := bounds[0], bounds[1]
		s := &sums[i]
		s[0].SetInt64(r - l + 1)
		a.Mul(a.SetInt64(r), k.SetInt64(r+1))
		a.Rsh(&a, 1)
		b.Mul(b.SetInt64(l), k.SetInt64(l-1))
		b.Rsh(&b, 1)
		s[1].Sub(&a, &b)
		s[2].Mul(&a, k.SetInt64(2*r+1))
		s[2].Sub(&s[2], t.Mul(&b, k.SetInt64(2*l-1)))
		s[2].Quo(&s[2], k.SetInt64(3))
		s[3].Mul(&s[1], t.Add(&a, &b))
	}
	out := new(big.Int)
	for i := 0; i <= 3; i++ {
		for j := 0; j <= 3-i; j++ {
			if v := c[indexR(i, j)]; v != 0 {
				a.Mul(&sums[0][i], &sums[1][j])
				out.Add(out, t.Mul(&a, k.SetInt64(v)))
			}
		}
	}
	return out
}

// Translate the column primitive to x=start+local using triangular
// Horner shifts within each t power. Largest initial coefficient is
// at most 20*10^6, so even a cubic shift by 10^15 stays below 10^60.
func translateR(c *[15]big.Int, raw *[15]int64, start int64) {
	for i, v := range raw {
		if v != 0 {
			c[i].SetInt64(v)
		}
	}
	if start == 0 {
		return
	}
	s := big.NewInt(start)
	var tmp big.Int
	for j := 1; j < 4; j++ {
		for pass := 0; pass < 4-j; pass++ {
			for i := 3 - j; i >= pass; i-- {
				high := &c[indexR(i+1, j)]
				if high.Sign() != 0 {
					low := &c[indexR(i, j)]
					low.Add(low, tmp.Mul(s, high))
				}
			}
		}
	}
}

// For an integral progression t=u*x+v, evaluate the primitive divided
// by t as a cubic in x. Multiply its four coefficients by the totals
// of t, x*t, x²*t and x³*t using ordinary power sums.
func affineR(n, u int64, v *big.Int, c *[15]big.Int) *big.Int {
	result := new(big.Int)
	if n == 1 {
		result.Set(&c[14])
		for _, i := range [...]int{9, 5, 2} {
			result.Mul(result, v)
			result.Add(result, &c[i])
		}
		return result.Mul(result, v)
	}
	U := big.NewInt(u)
	var p [4]big.Int
	var temp, weight, k big.Int
	p[0].Set(&c[14])
	for j := 3; j >= 1; j-- {
		for i := 4 - j; i >= 0; i-- {
			z := &p[i]
			z.Mul(z, v)
			if i > 0 && u != 0 {
				z.Add(z, temp.Mul(U, &p[i-1]))
			}
			z.Add(z, &c[indexR(i, j)])
		}
	}
	var powers [5]big.Int
	powers[0].SetInt64(n)
	powers[1].Mul(&powers[0], k.SetInt64(n-1))
	powers[1].Rsh(&powers[1], 1)
	powers[2].Mul(&powers[1], k.SetInt64(2*n-1))
	powers[2].Quo(&powers[2], k.SetInt64(3))
	powers[3].Mul(&powers[1], &powers[1])
	if u != 0 {
		temp.Mul(&powers[1], k.SetInt64(6))
		temp.Sub(&temp, k.SetInt64(1))
		powers[4].Mul(&powers[2], &temp)
		powers[4].Quo(&powers[4], k.SetInt64(5))
	}
	for i := range p {
		if p[i].Sign() == 0 {
			continue
		}
		weight.Mul(v, &powers[i])
		if u != 0 {
			weight.Add(&weight, temp.Mul(U, &powers[i+1]))
		}
		result.Add(result, temp.Mul(&weight, &p[i]))
	}
	return result
}

// Charge a single edge on [start,start+n). The top prefix includes
// floor(U), while the subtracted prefix has length -floor(N) when N
// bounds -y. Recenter the line to make one callback cover the segment.
func costR(e edgeR, start, n int64, upper bool, raw *[15]int64, fourth Quartic) *big.Int {
	a, d := e.a, e.d
	var k, v, phase big.Int
	b := big.NewInt(start)
	b.Mul(b, k.SetInt64(a))
	b.Add(b, e.b)
	if upper {
		b.Add(b, k.SetInt64(d))
	} else {
		a = -a
		b.Sub(k.SetInt64(d-1), b)
	}
	// The shifted numerator has magnitude at most 2*10^30+10^15.
	v.DivMod(b, k.SetInt64(d), &phase)
	u, r := a/d, a%d
	if r < 0 {
		u--
		r += d
	}
	// The residual floor rises by 0 or 1 on every step. Check whether
	// it always stays put or always rises. Dividing avoids r*(n-1).
	m := phase.Int64()
	affine := true
	if r != 0 && n-1 > (d-1-m)/r {
		if n-1 <= m/(d-r) {
			u++
		} else {
			affine = false
		}
	}
	if affine && v.Sign() == 0 && (u == 0 || n == 1) {
		return nil
	}
	if affine {
		var c [15]big.Int
		translateR(&c, raw, start)
		return affineR(n, u, &v, &c)
	}
	var c [15]big.Int
	translateR(&c, raw, start)
	var coef [15]*big.Int
	for i := range c {
		coef[i] = &c[i]
	}
	return fourth(n, a, b, d, coef)
}

// Integrate the two outlines independently. A bend on one side never
// splits a long edge on the other side.
func addChainR(total *big.Int, chain []edgeR, lo, end int64, upper bool, raw *[15]int64, fourth Quartic) {
	for i := len(chain) - 1; i >= 0 && end > lo; i-- {
		e := chain[i]
		if e.start >= end {
			continue
		}
		start := max(lo, e.start)
		if upper || e.a != 0 || e.b.Sign() != 0 {
			part := costR(e, start, end-start, upper, raw, fourth)
			if part != nil {
				if upper {
					total.Add(total, part)
				} else {
					total.Sub(total, part)
				}
			}
		}
		end = start
	}
}

func gridR(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	total := new(big.Int)
	if width == 0 || height == 0 || c == ([10]int64{}) {
		return total
	}
	lo, hi := int64(0), width-1
	low, high := int64(0), height-1
	if len(rules) == 0 {
		return boxR(lo, hi, low, high, c)
	}
	lines := make([]edgeR, len(rules)+2)
	topEnd, bottomStart := 1, len(lines)-1
	var work geometryR
	for _, r := range rules {
		switch {
		case r.U == 0:
			work.slope.SetInt64(-r.V)
			work.base.Set(r.W)
			low, high = work.clipR(low, high)
		case r.V > 0:
			lines[topEnd] = edgeR{a: -r.U, d: r.V, b: r.W}
			topEnd++
		case r.V < 0:
			bottomStart--
			lines[bottomStart] = edgeR{a: -r.U, d: -r.V, b: r.W}
		default:
			work.slope.SetInt64(-r.U)
			work.base.Set(r.W)
			lo, hi = work.clipR(lo, hi)
		}
		if lo > hi || low > high {
			return total
		}
	}
	if topEnd == 1 && bottomStart == len(lines)-1 {
		return boxR(lo, hi, low, high, c)
	}
	lines[0] = edgeR{d: 1, b: big.NewInt(high)}
	lines[len(lines)-1] = edgeR{d: 1, b: big.NewInt(-low)}
	top := work.hullR(lines[:topEnd], lo, hi)
	bottom := work.hullR(lines[bottomStart:], lo, hi)

	// Each pair of upper bounds must have nonnegative sum. A failing
	// endpoint jumps to the first column permitted by the active pair.
	// Each jump ends the search or passes at least one edge boundary.
	// Feasibility between successful endpoints follows from concavity.
	for side := 0; side < 2; side++ {
		for {
			x := lo
			if side == 1 {
				x = hi
			}
			work.pairR(activeR(top, x), activeR(bottom, x), true)
			lo, hi = work.clipR(lo, hi)
			if lo > hi {
				return total
			}
			if lo <= x && x <= hi {
				break
			}
		}
	}

	// Twelve times the discrete prefix for 0 <= y < t. If the real
	// interval contains no integer, the two prefix lengths coincide.
	raw := [15]int64{
		2: 12*c[0] - 6*c[2] + 2*c[5], 4: 12*c[1] - 6*c[4] + 2*c[8],
		5: 6*c[2] - 6*c[5] + 3*c[9], 7: 12*c[3] - 6*c[7],
		8: 6*c[4] - 6*c[8], 9: 4*c[5] - 6*c[9],
		11: 12 * c[6], 12: 6 * c[7], 13: 4 * c[8], 14: 3 * c[9],
	}
	addChainR(total, top, lo, hi+1, true, &raw, fourth)
	addChainR(total, bottom, lo, hi+1, false, &raw, fourth)
	return total.Quo(total, big.NewInt(12))
}
