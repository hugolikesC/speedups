package main

import (
	"math/big"
	"math/bits"
	"slices"
)

const extentCR int64 = 1000000000000000

// A cap is (w-u*x)/d, bounding either y or -y. Normalize on the
// integer lattice before intersecting. A multiple of g can be <= w
// only if it is <= g*floor(w/g).
type capCR struct {
	w          *big.Int
	u, d, from int64
	small      bool
}

func lineCR(u, d int64, w *big.Int) capCR {
	g, r := u, d
	if g < 0 {
		g = -g
	}
	for r != 0 {
		g, r = r, g%r
	}
	if g > 1 {
		u, d = u/g, d/g
		w = new(big.Int).Div(w, big.NewInt(g))
	}
	return capCR{w: w, u: u, d: d, small: w.BitLen() <= 30 && u > -(1<<30) && u < 1<<30 && d < 1<<30}
}

// Increasing u/d means decreasing cap slope. For a negative numerator
// the unsigned product includes an extra denominator times 2^64.
// Correct the high word, which has magnitude at most the denominator.
func orderCR(p, q capCR) int {
	a, b := bits.Mul64(uint64(p.u), uint64(q.d))
	c, d := bits.Mul64(uint64(q.u), uint64(p.d))
	left := int64(a) - (p.u >> 63 & q.d)
	right := int64(c) - (q.u >> 63 & p.d)
	if left < right || left == right && b < d {
		return -1
	}
	if left > right || left == right && b > d {
		return 1
	}
	return p.w.Cmp(q.w) // reduced slopes have identical denominators
}

type crossCR struct{ a, b, t big.Int }

// Solve p(x)+sign*q(x) >= 0 on the nonnegative column axis. Return
// half-open bounds. Only comparisons with [0,10^15) affect the result.
func (g *crossCR) intervalCR(p, q capCR, sign int64) (int64, int64) {
	var direction int
	var ratio int64
	if p.small && q.small {
		// Each product has at most 60 bits.
		a := p.u*q.d + sign*q.u*p.d
		b := p.w.Int64()*q.d + sign*q.w.Int64()*p.d
		direction = 1
		if a < 0 {
			a, direction = -a, -1
		}
		if a == 0 {
			direction, ratio = 0, b
		} else {
			ratio = b / a
			if b%a < 0 {
				ratio--
			}
		}
	} else {
		// Cross products involving the intercept may require 151 bits.
		left, right := big.NewInt(q.d), big.NewInt(sign*p.d)
		g.a.Mul(big.NewInt(p.u), left)
		g.a.Add(&g.a, g.t.Mul(big.NewInt(q.u), right))
		g.b.Mul(p.w, left)
		g.b.Add(&g.b, g.t.Mul(q.w, right))
		direction = g.a.Sign()
		if direction != 0 {
			g.b.Div(&g.b, g.a.Abs(&g.a))
		}
		if g.b.BitLen() > 50 {
			ratio = int64(g.b.Sign()) * extentCR
		} else {
			ratio = g.b.Int64()
		}
	}
	if direction < 0 {
		return -ratio, extentCR
	}
	if direction > 0 {
		return 0, ratio + 1
	}
	if ratio < 0 {
		return extentCR, 0
	}
	return 0, extentCR
}

// The minimum of the caps is concave. Record the first integer column
// of each active segment and discard segments shortened to zero length.
func (g *crossCR) hullCR(lines []capCR, start, end int64) []capCR {
	slices.SortFunc(lines, orderCR)
	result := lines[:0]
	for _, line := range lines {
		if k := len(result) - 1; k >= 0 && line.u == result[k].u && line.d == result[k].d {
			continue
		}
		line.from = start
		for len(result) > 0 {
			prev := result[len(result)-1]
			cross, _ := g.intervalCR(prev, line, -1)
			if cross > prev.from {
				line.from = cross
				break
			}
			result = result[:len(result)-1]
		}
		if line.from < end {
			result = append(result, line)
		}
	}
	return result
}

// Locate the first and last columns of real overlap. A pair violating
// its inequality at an endpoint rules out that whole prefix or suffix.
// Once both endpoints fit, concavity certifies every column between.
func (g *crossCR) projectCR(u, v []capCR, lo, hi int64) (int64, int64) {
	i, j := 0, 0
	for lo < hi {
		for i+1 < len(u) && u[i+1].from <= lo {
			i++
		}
		for j+1 < len(v) && v[j+1].from <= lo {
			j++
		}
		a, b := g.intervalCR(u[i], v[j], 1)
		hi = min(hi, b)
		if a <= lo {
			break
		}
		lo = a
	}
	k, m := len(u)-1, len(v)-1
	for lo < hi {
		for u[k].from >= hi {
			k--
		}
		for v[m].from >= hi {
			m--
		}
		if k == i && m == j {
			break
		}
		a, b := g.intervalCR(u[k], v[m], 1)
		lo = max(a, lo)
		if hi <= b {
			break
		}
		hi = b
	}
	return lo, hi
}

// Coefficients of F(x,t)=12*sum(P(x,y), 0<=y<t). All fit in 25
// magnitude bits. This form lets each edge contribute independently.
func primitiveCR(c [10]int64) [15]int64 {
	return [15]int64{2: 12*c[0] - 6*c[2] + 2*c[5], 4: 12*c[1] - 6*c[4] + 2*c[8],
		5: 6*c[2] - 6*c[5] + 3*c[9], 7: 12*c[3] - 6*c[7], 8: 6*c[4] - 6*c[8],
		9: 4*c[5] - 6*c[9], 11: 12 * c[6], 12: 6 * c[7], 13: 4 * c[8], 14: 3 * c[9]}
}

type integralCR struct {
	f                        [15]int64
	p                        [5]big.Int
	total, tmp, y, z, offset big.Int
}

// With a nonintegral edge, shift x by the start of the segment.
// At most three powers of a 10^15 offset occur in any coefficient,
// so even translated coefficients are below 10^54 in magnitude.
func (s *integralCR) fractionalCR(fourth Quartic, start, n, a, d, sign int64) {
	var store [15]big.Int
	var args [15]*big.Int
	for i, v := range s.f {
		args[i] = store[i].SetInt64(v)
	}
	if start != 0 {
		x := big.NewInt(start)
		for _, pair := range [...][2]int{{7, 11}, {4, 7}, {7, 11}, {2, 4}, {4, 7}, {7, 11},
			{8, 12}, {5, 8}, {8, 12}, {9, 13}} {
			i, j := pair[0], pair[1]
			args[i].Add(args[i], s.tmp.Mul(args[j], x))
		}
	}
	value := fourth(n, a, new(big.Int).Set(&s.offset), d, args)
	s.total.Add(&s.total, s.tmp.Mul(value, big.NewInt(60*sign)))
}

// Compute 60 times the polynomial sum on [0,t) using sums of powers.
// The common factor 60 postpones all divisions until the final answer.
func (s *integralCR) prefixCR(t, sign int64) {
	if t == 0 {
		return
	}
	p := &s.p
	w := big.NewInt(t - 1)
	z := s.z.Mul(&p[2], big.NewInt(10))
	if p[3].Sign() != 0 || p[4].Sign() != 0 {
		y := s.y.Mul(w, big.NewInt(t))
		if p[4].Sign() != 0 {
			s.tmp.Mul(y, big.NewInt(6))
			s.tmp.Sub(&s.tmp, big.NewInt(2))
			z.Add(z, s.tmp.Mul(&s.tmp, &p[4]))
		}
	}
	z.Mul(z, big.NewInt(2*t-1))
	if p[3].Sign() != 0 {
		s.tmp.Mul(&s.y, big.NewInt(15))
		z.Add(z, s.tmp.Mul(&s.tmp, &p[3]))
	}
	z.Add(z, s.tmp.Mul(&p[1], big.NewInt(30)))
	z.Mul(z, w)
	z.Add(z, s.tmp.Mul(&p[0], big.NewInt(60)))
	s.total.Add(&s.total, s.tmp.Mul(z, big.NewInt(sign*t)))
}

// Substitute t=a*x+offset directly into F using descending powers of t.
// Descending x indices keep the preceding coefficient live for the shear.
func (s *integralCR) straightCR(lo, hi, a, sign int64) {
	if a == 0 && s.offset.Sign() == 0 {
		return
	}
	// Constant cost uses only the sum of an arithmetic progression.
	if s.f == [15]int64{2: s.f[2]} {
		s.tmp.Mul(big.NewInt(a), big.NewInt(lo+hi-1))
		s.tmp.Add(&s.tmp, s.y.Lsh(&s.offset, 1))
		s.tmp.Mul(&s.tmp, big.NewInt(hi-lo))
		s.total.Add(&s.total, s.tmp.Mul(&s.tmp, big.NewInt(30*sign*s.f[2])))
		return
	}
	for j := 4; j >= 0; j-- {
		for i := 4 - j; i >= 0; i-- {
			p := &s.p[i]
			fij := s.f[(i+j)*(i+j+1)/2+j]
			if i == 4-j {
				p.SetInt64(fij)
			} else {
				p.Mul(p, &s.offset)
				if fij != 0 {
					p.Add(p, big.NewInt(fij))
				}
			}
			if i > 0 && a != 0 {
				p.Add(p, s.tmp.Mul(&s.p[i-1], big.NewInt(a)))
			}
		}
	}
	s.prefixCR(hi, sign)
	s.prefixCR(lo, -sign)
}

// If U and V bound y and -y, real overlap implies that floor(U)+1
// is at least -floor(V). Empty integer columns then cancel exactly.
func (s *integralCR) walkCR(chain []capCR, lo, hi, sign int64, fourth Quartic) {
	for i, e := range chain {
		start, end := max(e.from, lo), hi
		if i+1 < len(chain) {
			end = min(end, chain[i+1].from)
		}
		if start >= end {
			continue
		}
		a, d, n := -e.u, e.d, end-start
		if sign == 1 {
			s.offset.Add(e.w, big.NewInt(d))
		} else {
			a = -a
			s.offset.Sub(big.NewInt(d-1), e.w)
		}
		if d > 1 {
			s.offset.Add(&s.offset, s.tmp.Mul(big.NewInt(a), big.NewInt(start)))
			// With coprime numerator and denominator, d increments
			// span a noninteger average. For shorter runs compare
			// rounded endpoints. Each step has one of two values.
			if n > d {
				s.fractionalCR(fourth, start, n, a, d, sign)
				continue
			}
			den := big.NewInt(d)
			first := s.y.Div(&s.offset, den).Int64()
			if n == 1 {
				a = 0
			} else {
				s.tmp.Mul(big.NewInt(a), big.NewInt(n-1))
				s.tmp.Add(&s.tmp, &s.offset)
				diff := s.y.Div(&s.tmp, den).Int64() - first
				if diff%(n-1) != 0 {
					s.fractionalCR(fourth, start, n, a, d, sign)
					continue
				}
				a = diff / (n - 1)
			}
			s.offset.Sub(big.NewInt(first), s.tmp.Mul(big.NewInt(a), big.NewInt(start)))
		}
		s.straightCR(start, end, a, sign)
	}
}

func gridCR(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	zero := new(big.Int)
	if width == 0 || height == 0 || c == [10]int64{} {
		return zero
	}
	// Sweep along the axis with fewer fractional edges, breaking ties
	// in favor of shorter runs. Neither changes the lattice sum.
	score := 0
	for _, r := range rules {
		if r.V != 0 && r.U%r.V != 0 {
			score++
		}
		if r.U != 0 && r.V%r.U != 0 {
			score--
		}
	}
	flip := score > 0 || score == 0 && height < width
	if flip {
		width, height = height, width
		c = [10]int64{c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6]}
	}
	x0, x1, y0, y1 := int64(0), width, int64(0), height
	var g crossCR
	var data [50]capCR
	u, v := 0, len(data)
	flat := lineCR(0, 1, zero)
	for _, r := range rules {
		a, b := r.U, r.V
		if flip {
			a, b = b, a
		}
		if width == 1 {
			a = 0
		}
		if height == 1 {
			b = 0
		}
		if b == 0 {
			l, h := g.intervalCR(lineCR(a, 1, r.W), flat, 1)
			x0, x1 = max(l, x0), min(h, x1)
		} else if a == 0 {
			l, h := g.intervalCR(lineCR(b, 1, r.W), flat, 1)
			y0, y1 = max(l, y0), min(h, y1)
		} else if b > 0 {
			data[u] = lineCR(a, b, r.W)
			u++
		} else {
			v--
			data[v] = lineCR(a, -b, r.W)
		}
	}
	if x0 >= x1 || y0 >= y1 {
		return zero
	}
	s := integralCR{f: primitiveCR(c)}
	if u == 0 && v == len(data) {
		s.offset.SetInt64(y1)
		s.straightCR(x0, x1, 0, 1)
		s.offset.SetInt64(y0)
		s.straightCR(x0, x1, 0, -1)
	} else {
		data[u] = lineCR(0, 1, big.NewInt(y1-1))
		data[v-1] = lineCR(0, 1, big.NewInt(-y0))
		upper := g.hullCR(data[:u+1], x0, x1)
		lower := g.hullCR(data[v-1:], x0, x1)
		x0, x1 = g.projectCR(upper, lower, x0, x1)
		if x0 >= x1 {
			return zero
		}
		s.walkCR(upper, x0, x1, 1, fourth)
		s.walkCR(lower, x0, x1, -1, fourth)
	}
	return zero.Quo(&s.total, big.NewInt(720))
}
