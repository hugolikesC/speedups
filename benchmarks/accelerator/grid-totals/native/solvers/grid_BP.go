package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// Each edge bounds y (upper hull) or -y (lower hull) by (w-u*x)/d.
// Its span starts at the first integer column where it wins.
type edgeBP struct {
	u, d  int64
	w     *big.Int
	start int64
}

// Floor with a positive denominator. Only coordinates within the grid
// matter, so clamp faraway bounds before negating or adding one.
// The grid sides are below 2^50. No such clamp is used for costs.
func floorBP(b, d *big.Int) int64 {
	if b.IsInt64() && d.IsInt64() {
		v, t := b.Int64(), d.Int64()
		q := v / t
		if v%t < 0 {
			q--
		}
		return max(-1<<50, min(1<<50, q))
	}
	var q big.Int
	q.Div(b, d)
	if q.BitLen() > 50 {
		return int64(q.Sign()) << 50
	}
	return q.Int64()
}

// Intersect [l,r) with a*x <= b, including the case of a constant rule.
func clipBP(l, r int64, a, b *big.Int) (int64, int64) {
	switch a.Sign() {
	case 1:
		r = min(r, 1+floorBP(b, a))
	case -1:
		var d big.Int
		l = max(l, -floorBP(b, d.Neg(a)))
	default:
		if b.Sign() < 0 {
			return 0, 0
		}
	}
	return l, r
}

// Compare u/d exactly. For negative u the unsigned product includes
// an extra 2^64*d, so subtract d from its high word. Products are at
// most 10^30 in magnitude and fit in signed 128 bits.
func orderBP(a, b edgeBP) int {
	h, l := bits.Mul64(uint64(a.u), uint64(b.d))
	k, m := bits.Mul64(uint64(b.u), uint64(a.d))
	if a.u < 0 {
		h -= uint64(b.d)
	}
	if b.u < 0 {
		k -= uint64(a.d)
	}
	if h == k && l == m {
		return 0
	}
	if int64(h) < int64(k) || h == k && l < m {
		return -1
	}
	return 1
}

// Cross-multiply the slope and intercept of two edges. The denominators
// are positive, and w*d can require more than 128 bits.
func pairBP(a, b edgeBP, subtract bool, slope, gap, tmp *big.Int) {
	x, y := big.NewInt(a.d), big.NewInt(b.d)
	if subtract {
		x.Neg(x)
	}
	slope.Mul(big.NewInt(a.u), y)
	slope.Add(slope, tmp.Mul(big.NewInt(b.u), x))
	gap.Mul(a.w, y)
	gap.Add(gap, tmp.Mul(b.w, x))
}

// Slopes arrive in decreasing order of -u/d. A new edge can only
// displace a suffix of the old hull. Each edge is popped at most once.
func hullBP(lines []edgeBP, capY, l, r int64) []edgeBP {
	lines = append(lines, edgeBP{0, 1, big.NewInt(capY), l})
	slices.SortFunc(lines, orderBP)
	stack := lines[:0]
	var slope, gap, tmp big.Int
outer:
	for _, e := range lines {
		for len(stack) > 0 {
			p := stack[len(stack)-1]
			pairBP(e, p, true, &slope, &gap, &tmp)
			// e wins exactly when slope*x >= gap.
			if slope.Sign() == 0 {
				if gap.Sign() >= 0 {
					continue outer
				}
			} else {
				e.start = -floorBP(gap.Neg(&gap), &slope)
				if e.start >= r {
					continue outer
				}
				if e.start > p.start {
					break
				}
			}
			stack = stack[:len(stack)-1]
		}
		if len(stack) == 0 {
			e.start = l
		}
		stack = append(stack, e)
	}
	return append(stack, edgeBP{start: r})
}

// A real vertical slice is possible exactly when min(high)+min(low)>=0.
// Each active pair gives a necessary half-line everywhere and a sufficient
// one on its overlap. The projection therefore stays a single interval.
// On a real slice containing no integer, the two rounded prefixes agree.
func projectBP(high, low []edgeBP, l, r int64) (int64, int64) {
	var slope, gap, tmp big.Int
	for i, j := 0, 0; l < r; {
		pairBP(high[i], low[j], false, &slope, &gap, &tmp)
		l, r = clipBP(l, r, &slope, &gap)
		p, q := high[i+1].start, low[j+1].start
		if r <= min(p, q) {
			break
		}
		if p <= q {
			i++
		}
		if q <= p {
			j++
		}
	}
	return l, r
}

// Ordinary sums of powers 0 through 3 on [l,r).
func powersBP(m *[4]big.Int, l, r int64) {
	if l+1 == r {
		m[0].SetInt64(1)
		m[1].SetInt64(l)
		m[2].Mul(&m[1], &m[1])
		m[3].Mul(&m[2], &m[1])
		return
	}
	var a, b, t, z big.Int
	a.Mul(t.SetInt64(l), z.SetInt64(l-1))
	a.Rsh(&a, 1)
	b.Mul(t.SetInt64(r), z.SetInt64(r-1))
	b.Rsh(&b, 1)
	m[0].SetInt64(r - l)
	m[1].Sub(&b, &a)
	m[2].Mul(&b, t.SetInt64(2*r-1))
	m[2].Sub(&m[2], t.Mul(&a, z.SetInt64(2*l-1)))
	m[2].Quo(&m[2], t.SetInt64(3))
	m[3].Mul(&m[1], t.Add(&b, &a))
}

func shortBP(l, r int64) [4]int64 {
	a, b := l*(l-1)/2, r*(r-1)/2
	return [4]int64{r - l, b - a, (b*(2*r-1) - a*(2*l-1)) / 3, (b - a) * (b + a)}
}

// Rectangles, constant prefixes and very thin grids need no callback.
func rectBP(out *big.Int, l, r, b, t int64, c *[10]int64, subtract bool) {
	if l >= r || b >= t {
		return
	}
	// At most 128^2 points, 10 terms each bounded by 10^6*128^3.
	if r <= 128 && t <= 128 {
		x, y := shortBP(l, r), shortBP(b, t)
		var total int64
		for i := 0; i <= 3; i++ {
			for j := 0; i+j <= 3; j++ {
				total += c[(i+j)*(i+j+1)/2+j] * x[i] * y[j]
			}
		}
		if subtract {
			total = -total
		}
		out.Add(out, big.NewInt(total))
		return
	}
	var x, y [4]big.Int
	powersBP(&x, l, r)
	powersBP(&y, b, t)
	var term, k big.Int
	for i := 0; i <= 3; i++ {
		for j := 0; j+i <= 3; j++ {
			v := c[(i+j)*(i+j+1)/2+j]
			if v == 0 {
				continue
			}
			if subtract {
				v = -v
			}
			term.Mul(&x[i], &y[j])
			out.Add(out, term.Mul(&term, k.SetInt64(v)))
		}
	}
}

// Twelve times the discrete primitive in y, summed over 0 <= y < t.
// Shift x by start with repeated synthetic division in each t column.
// The initial coefficients are at most 20*10^6. After a shift <=10^15
// even the cubic column stays below 10^53.
func primitiveBP(c *[10]int64, start int64) [15]*big.Int {
	a, b, e, f, g, h, j, k, m, p := c[0], c[1], c[2], c[3], c[4], c[5], c[6], c[7], c[8], c[9]
	raw := [15]int64{0, 0, 12*a - 6*e + 2*h, 0, 12*b - 6*g + 2*m, 6*e - 6*h + 3*p, 0,
		12*f - 6*k, 6*g - 6*m, 4*h - 6*p, 0, 12 * j, 6 * k, 4 * m, 3 * p}
	var data [15]big.Int
	var q [15]*big.Int
	for i, v := range raw {
		q[i] = data[i].SetInt64(v)
	}
	if start != 0 {
		s := big.NewInt(start)
		var term big.Int
		for j := 1; j <= 3; j++ {
			for low := j; low <= 3; low++ {
				for degree := 3; degree >= low; degree-- {
					pos := degree*(degree+1)/2 + j
					q[pos].Add(q[pos], term.Mul(s, q[pos+degree+1]))
				}
			}
		}
	}
	return q
}

// Integrate each surviving span independently of the opposite hull's
// breakpoints. Each nonconstant span needs just one quartic sum.
func sumBP(out, scaled *big.Int, hull []edgeBP, l, r int64, lower bool, c *[10]int64, fourth Quartic) {
	for i := 0; i+1 < len(hull); i++ {
		e := hull[i]
		start, stop := max(l, e.start), min(r, hull[i+1].start)
		if start >= stop {
			continue
		}
		if e.u == 0 { // Only the two integer box edges are horizontal.
			level := 1 + e.w.Int64()
			if lower {
				level = -e.w.Int64()
			}
			rectBP(out, start, stop, 0, level, c, lower)
			continue
		}
		// Upper prefix ends at floor((w-u*x)/d)+1. The lower one ends
		// at -floor((w-u*x)/d). Both endpoints are exclusive.
		a := -e.u
		b := new(big.Int)
		if lower {
			a = e.u
			b.Sub(big.NewInt(e.d-1), e.w)
		} else {
			b.Add(e.w, big.NewInt(e.d))
		}
		if start != 0 {
			b.Add(b, new(big.Int).Mul(big.NewInt(start), big.NewInt(a)))
		}
		// |b| <= 2*10^30 + 10^15 after shifting. The edges are monotone.
		n := stop - start
		if n == 1 || max(a, -a) <= (e.d-1)/(n-1) {
			d := big.NewInt(e.d)
			level := floorBP(b, d)
			// The previous test bounds the product by d-1.
			last := big.NewInt(a * (n - 1))
			if n == 1 || level == floorBP(last.Add(last, b), d) {
				rectBP(out, start, stop, 0, level, c, lower)
				continue
			}
		}
		v := fourth(n, a, b, e.d, primitiveBP(c, start))
		if lower {
			scaled.Sub(scaled, v)
		} else {
			scaled.Add(scaled, v)
		}
	}
}

// gridBP uses O(m log m) comparisons for m rules and at most one
// quartic call per sloping rule, regardless of the area of the grid.
func gridBP(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	out := new(big.Int)
	if width == 0 || height == 0 || c == [10]int64{} {
		return out
	}
	l, r, b, t := int64(0), width, int64(0), height
	mixed := 0
	for _, e := range rules {
		switch {
		case e.V == 0:
			l, r = clipBP(l, r, big.NewInt(e.U), e.W)
		case e.U == 0:
			b, t = clipBP(b, t, big.NewInt(e.V), e.W)
		default:
			mixed++
		}
		if l >= r || b >= t {
			return out
		}
	}
	if mixed == 0 {
		rectBP(out, l, r, b, t, &c, false)
		return out
	}

	// Sweep the shorter side. Transpose only local values.
	flip := t-b < r-l
	if flip {
		l, r, b, t = b, t, l, r
		c = [10]int64{c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6]}
	}
	var z, tmp big.Int
	if r-l <= 3 {
		for x := l; x < r; x++ {
			lo, hi := b, t
			for _, e := range rules {
				if e.U == 0 || e.V == 0 {
					continue
				}
				if flip {
					e.U, e.V = e.V, e.U
				}
				z.Mul(big.NewInt(e.U), tmp.SetInt64(x))
				z.Sub(e.W, &z)
				lo, hi = clipBP(lo, hi, big.NewInt(e.V), &z)
				if lo >= hi {
					break
				}
			}
			rectBP(out, x, x+1, lo, hi, &c, false)
		}
		return out
	}

	high, low := make([]edgeBP, 0, mixed+2), make([]edgeBP, 0, mixed+2)
	for _, e := range rules {
		if e.U == 0 || e.V == 0 {
			continue
		}
		if flip {
			e.U, e.V = e.V, e.U
		}
		// If the maximizing corner passes, this rule cannot cut the box.
		x, y := r-1, t-1
		if e.U < 0 {
			x = l
		}
		if e.V < 0 {
			y = b
		}
		z.Mul(big.NewInt(e.U), big.NewInt(x))
		z.Add(&z, tmp.Mul(big.NewInt(e.V), big.NewInt(y)))
		if z.Cmp(e.W) <= 0 {
			continue
		}
		if e.V > 0 {
			high = append(high, edgeBP{e.U, e.V, e.W, l})
		} else {
			low = append(low, edgeBP{e.U, -e.V, e.W, l})
		}
	}
	if len(high)+len(low) == 0 {
		rectBP(out, l, r, b, t, &c, false)
		return out
	}
	high = hullBP(high, t-1, l, r)
	low = hullBP(low, -b, l, r)
	l, r = projectBP(high, low, l, r)
	if l >= r {
		return out
	}
	var scaled big.Int
	sumBP(out, &scaled, high, l, r, false, &c, fourth)
	sumBP(out, &scaled, low, l, r, true, &c, fourth)
	return out.Add(out, scaled.Quo(&scaled, big.NewInt(12)))
}
