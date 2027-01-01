package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// Both sides are lower envelopes of (w-u*x)/d. The upper side bounds y,
// the other bounds -y. Each run starts at an integer column.
type edgeAS struct {
	u, d, start int64
	w           *big.Int
}

type intervalAS struct{ lo, hi int64 }

// Intersect a nonnegative inclusive interval with u*x <= w. A quotient
// outside int64 either removes everything or changes neither endpoint.
func (s *intervalAS) trimAS(u, w *big.Int) {
	if w.Sign() >= 0 && u.Sign() <= 0 {
		return
	}
	if w.Sign() < 0 && u.Sign() >= 0 {
		s.hi = -1
		return
	}
	// For negative w,u use ceil(w/u)=1+(w+1)/u. Increment
	// before division and cap before addition to avoid overflow.
	q := s.hi
	if u.IsInt64() && w.IsInt64() {
		z := w.Int64()
		if z < 0 {
			z++
		}
		q = z / u.Int64()
	} else {
		var z big.Int
		if w.Sign() < 0 {
			w = z.Add(w, big.NewInt(1))
		}
		z.Quo(w, u)
		if z.IsInt64() {
			q = z.Int64()
		}
	}
	if u.Sign() > 0 {
		s.hi = min(s.hi, q)
	} else {
		s.lo = max(s.lo, min(q, s.hi)+1)
	}
}

// Signed 128-bit products. A negative first factor was interpreted
// modulo 2^64, so subtract the other factor from the high limb.
func compareAS(a, b edgeAS) int {
	h, l := bits.Mul64(uint64(a.u), uint64(b.d))
	k, m := bits.Mul64(uint64(b.u), uint64(a.d))
	h -= uint64(a.u>>63) & uint64(b.d)
	k -= uint64(b.u>>63) & uint64(a.d)
	if int64(h) < int64(k) || h == k && l < m {
		return -1
	}
	if h == k && l == m {
		return 0
	}
	return 1
}

// Cross multiply without bounding a product by a machine word.
type pairAS struct{ u, w, t big.Int }

func (p *pairAS) combineAS(a, b edgeAS, sign int64) {
	x, y := big.NewInt(b.d), big.NewInt(sign*a.d)
	p.u.Mul(big.NewInt(a.u), x)
	p.u.Add(&p.u, p.t.Mul(big.NewInt(b.u), y))
	p.w.Mul(a.w, x)
	p.w.Add(&p.w, p.t.Mul(b.w, y))
}

func hullAS(lines []edgeAS, span intervalAS) []edgeAS {
	slices.SortFunc(lines, compareAS)
	out := lines[:0]
	var p pairAS
outer:
	for _, e := range lines {
		e.start = span.lo
		for len(out) > 0 {
			prev := out[len(out)-1]
			p.combineAS(e, prev, -1)
			// The new line is lower when p.u*x > p.w.
			if p.t.Mul(&p.u, big.NewInt(prev.start)).Cmp(&p.w) >= 0 {
				out = out[:len(out)-1]
				continue
			}
			if p.u.Sign() == 0 {
				continue outer
			}
			p.t.Quo(&p.w, &p.u)
			if !p.t.IsInt64() || p.t.Int64() >= span.hi {
				continue outer
			}
			e.start = p.t.Int64() + 1
			break
		}
		out = append(out, e)
	}
	return out
}

// The two minima must sum to at least zero. Every pair gives a
// necessary inequality on the whole projection. Checking only pairs
// that attain the minimum on some column is sufficient.
func projectAS(x *intervalAS, up, down []edgeAS) {
	var p pairAS
	for i, j := 0, 0; ; {
		p.combineAS(up[i], down[j], 1)
		x.trimAS(&p.u, &p.w)
		if x.lo > x.hi {
			return
		}
		a, b := x.hi+1, x.hi+1
		if i+1 < len(up) {
			a = up[i+1].start
		}
		if j+1 < len(down) {
			b = down[j+1].start
		}
		if a > x.hi && b > x.hi {
			return
		}
		if a <= b {
			i++
		}
		if b <= a {
			j++
		}
	}
}

func powersAS(n int64, s *[5]big.Int, fourth bool) {
	var z big.Int
	s[0].SetInt64(n)
	if n <= 4096 { // All products are bounded by n^5 <= 2^60.
		t := n * (n - 1) / 2
		q := t * (2*n - 1) / 3
		s[1].SetInt64(t)
		s[2].SetInt64(q)
		s[3].SetInt64(t * t)
		s[4].SetInt64(q * (6*t - 1) / 5)
		return
	}
	s[1].Mul(&s[0], big.NewInt(n-1))
	s[1].Rsh(&s[1], 1)
	s[2].Mul(&s[1], big.NewInt(2*n-1))
	s[2].Quo(&s[2], big.NewInt(3))
	s[3].Mul(&s[1], &s[1])
	if fourth {
		z.Mul(&s[1], big.NewInt(6))
		z.Sub(&z, big.NewInt(1))
		s[4].Mul(&s[2], &z)
		s[4].Quo(&s[4], big.NewInt(5))
	}
}

func (x intervalAS) momentsAS(s *[5]big.Int, fourth bool) {
	powersAS(x.hi+1, s, fourth)
	if x.lo == 0 {
		return
	}
	var low [5]big.Int
	powersAS(x.lo, &low, fourth)
	for i := range s {
		s[i].Sub(&s[i], &low[i])
	}
}

func rectangleAS(x, y intervalAS, c [10]int64) *big.Int {
	total := new(big.Int)
	if c == [10]int64{c[0]} {
		total.Mul(big.NewInt(x.hi-x.lo+1), big.NewInt(y.hi-y.lo+1))
		return total.Mul(total, big.NewInt(c[0]))
	}
	var sx, sy [5]big.Int
	x.momentsAS(&sx, false)
	y.momentsAS(&sy, false)
	var t, p big.Int
	for degree := 0; degree <= 3; degree++ {
		for j := 0; j <= degree; j++ {
			k := c[degree*(degree+1)/2+j]
			if k != 0 {
				t.Mul(&sx[degree-j], &sy[j])
				total.Add(total, p.Mul(&t, big.NewInt(k)))
			}
		}
	}
	return total
}

// Integral t=a*x+b. Substitute by Horner in t, leaving a quartic in
// the original x. Descending order keeps the previous row available.
func affineAS(span intervalAS, a int64, b *big.Int, weights *[15]int64) *big.Int {
	var q, s [5]big.Int
	var tmp big.Int
	slope := big.NewInt(a)
	for j := 4; j >= 0; j-- {
		for i := 4 - j; i >= 0; i-- {
			k := weights[(i+j)*(i+j+1)/2+j]
			if q[i].Sign() != 0 {
				q[i].Mul(&q[i], b)
			}
			if i > 0 && a != 0 {
				q[i].Add(&q[i], tmp.Mul(&q[i-1], slope))
			}
			if k != 0 {
				q[i].Add(&q[i], big.NewInt(k))
			}
		}
	}
	span.momentsAS(&s, q[4].Sign() != 0)
	total := new(big.Int)
	for i := range q {
		if q[i].Sign() != 0 {
			total.Add(total, tmp.Mul(&q[i], &s[i]))
		}
	}
	return total
}

// Translate x by start using repeated Horner shifts for each power of
// t. Only t-dependent terms occur. Original coefficients are <=2*10^7,
// so even a cubic shift by 10^15 leaves magnitudes below 10^54.
func translateAS(start int64, base *[15]int64) (args [15]*big.Int) {
	var local [15]big.Int
	for i, k := range base {
		args[i] = local[i].SetInt64(k)
	}
	if start != 0 {
		h := big.NewInt(start)
		var tmp big.Int
		for j := 1; j <= 3; j++ {
			for pass := 1; pass <= 4-j; pass++ {
				for degree := 4; degree >= pass+j; degree-- {
					index := degree*(degree+1)/2 + j
					lower := args[index-degree]
					lower.Add(lower, tmp.Mul(args[index], h))
				}
			}
		}
	}
	return
}

func integrateAS(x intervalAS, lines []edgeAS, lower bool, w *[15]int64, fourth Quartic) *big.Int {
	total := new(big.Int)
	var tmp big.Int
	for i, e := range lines {
		var b big.Int
		start, end := max(x.lo, e.start), x.hi
		if i+1 < len(lines) {
			end = min(end, lines[i+1].start-1)
		}
		if start > end {
			continue
		}
		// Exclusive upper = floor(U)+1, first lower = -floor(V).
		a := -e.u
		if lower {
			a = e.u
			b.Sub(big.NewInt(e.d-1), e.w)
		} else {
			b.Add(e.w, big.NewInt(e.d))
		}
		if e.d != 1 {
			// The shifted intercept is bounded by 2*10^30+10^15.
			b.Add(&b, tmp.Mul(big.NewInt(a), big.NewInt(start)))
			if start != end {
				args := translateAS(start, w)
				total.Add(total, fourth(end-start+1, a, &b, e.d, args))
				continue
			}
			b.Div(&b, big.NewInt(e.d))
			a = 0
		}
		if a != 0 || b.Sign() != 0 {
			total.Add(total, affineAS(intervalAS{start, end}, a, &b, w))
		}
	}
	return total
}

func gridAS(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	zero := new(big.Int)
	if width == 0 || height == 0 || c == [10]int64{} {
		return zero
	}
	x, y := intervalAS{0, width - 1}, intervalAS{0, height - 1}
	balance, mixed := 0, 0
	for _, r := range rules {
		switch {
		case r.V == 0:
			x.trimAS(big.NewInt(r.U), r.W)
		case r.U == 0:
			y.trimAS(big.NewInt(r.V), r.W)
		default:
			mixed++
			if r.V%r.U == 0 {
				balance++
			}
			if r.U%r.V == 0 {
				balance--
			}
		}
	}
	if x.lo > x.hi || y.lo > y.hi {
		return zero
	}
	if mixed == 0 {
		return rectangleAS(x, y, c)
	}
	// Prefer integral slopes, breaking ties in favor of fewer columns.
	swap := x.lo == x.hi || y.lo != y.hi && (balance > 0 || balance == 0 && y.hi-y.lo < x.hi-x.lo)
	if swap {
		x, y = y, x
		c = [10]int64{c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6]}
	}
	up, down := make([]edgeAS, 1, mixed+1), make([]edgeAS, 1, mixed+1)
	up[0], down[0] = edgeAS{0, 1, x.lo, big.NewInt(y.hi)}, edgeAS{0, 1, x.lo, big.NewInt(-y.lo)}
	var p, q big.Int
	for _, r := range rules {
		u, v, w := r.U, r.V, r.W
		if u == 0 || v == 0 {
			continue
		}
		if swap {
			u, v = v, u
		}
		easy, hard, d := y.lo, y.hi, v
		if v < 0 {
			easy, hard, d = y.hi, y.lo, -v
		}
		// A column must pass at its easiest row. Drop a condition
		// that passes even at the hardest remaining corner.
		p.Mul(big.NewInt(v), big.NewInt(easy))
		x.trimAS(big.NewInt(u), q.Sub(w, &p))
		if x.lo > x.hi {
			return zero
		}
		worst := x.hi
		if u < 0 {
			worst = x.lo
		}
		p.Mul(big.NewInt(u), big.NewInt(worst))
		q.Mul(big.NewInt(v), big.NewInt(hard))
		if p.Add(&p, &q).Cmp(w) <= 0 {
			continue
		}
		if d > 1 && u%d == 0 {
			w = new(big.Int).Div(w, big.NewInt(d))
			u, d = u/d, 1
		}
		edge := edgeAS{u, d, x.lo, w}
		if v > 0 {
			up = append(up, edge)
		} else {
			down = append(down, edge)
		}
	}
	if len(up)+len(down) == 2 {
		return rectangleAS(x, y, c)
	}
	up, down = hullAS(up, x), hullAS(down, x)
	if (len(up) > 1 || up[0].u != 0) && (len(down) > 1 || down[0].u != 0) {
		projectAS(&x, up, down)
	}
	if x.lo > x.hi {
		return zero
	}
	// F(x,t) = 12 times the sum over y in [0,t). On the real
	// projection an empty integer column has equal limits. Independent
	// integration avoids splitting one edge at switches of its opposite.
	weights := [15]int64{0, 0, 12*c[0] - 6*c[2] + 2*c[5], 0, 12*c[1] - 6*c[4] + 2*c[8],
		6*c[2] - 6*c[5] + 3*c[9], 0, 12*c[3] - 6*c[7], 6*c[4] - 6*c[8], 4*c[5] - 6*c[9],
		0, 12 * c[6], 6 * c[7], 4 * c[8], 3 * c[9]}
	result := integrateAS(x, up, false, &weights, fourth)
	result.Sub(result, integrateAS(x, down, true, &weights, fourth))
	return result.Quo(result, big.NewInt(12))
}
