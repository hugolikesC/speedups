package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// Each chain bounds either y or -y from above by the minimum of lines
// (a*x+b)/d. A segment starts at the first integer where its line wins.
type edgeAM struct {
	a, d, start int64
	b           *big.Int
}

// Signed 128-bit product of a possibly negative slope numerator and a
// positive denominator. The correction removes the extra 2^64*d.
func mulAM(a, d int64) (int64, uint64) {
	hi, lo := bits.Mul64(uint64(a), uint64(d))
	if a < 0 {
		// hi < d <= 10^15, so the signed subtraction fits.
		return int64(hi) - d, lo
	}
	return int64(hi), lo
}

func compareAM(p, q edgeAM) int {
	h, k := mulAM(p.a, q.d)
	g, j := mulAM(q.a, p.d)
	if h > g || h == g && k > j {
		return -1
	}
	if h < g || h == g && k < j {
		return 1
	}
	return 0
}

// Only comparisons against coordinates matter. Saturate exact quotients
// beyond either end before any int64 conversion or sign change.
func clipAM(x *big.Int) int64 {
	if x.IsInt64() {
		return max(-1e15, min(int64(1e15), x.Int64()))
	}
	return int64(x.Sign()) * 1e15
}

type geometryAM struct {
	slope, offset, tmp big.Int
}

// Numerators of the sum or difference over a common positive denominator.
// W*d can reach 10^45, even though the positions themselves fit int64.
func (g *geometryAM) combineAM(p, q edgeAM, minus bool) {
	d := p.d
	if minus {
		d = -d
	}
	g.slope.Mul(big.NewInt(p.a), big.NewInt(q.d))
	g.slope.Add(&g.slope, g.tmp.Mul(big.NewInt(q.a), big.NewInt(d)))
	g.offset.Mul(p.b, big.NewInt(q.d))
	g.offset.Add(&g.offset, g.tmp.Mul(q.b, big.NewInt(d)))
}

func (g *geometryAM) chainAM(lines []edgeAM, lo, hi int64) []edgeAM {
	slices.SortFunc(lines, compareAM)
	out := lines[:0]
	for _, line := range lines {
		line.start = lo
		for len(out) > 0 {
			last := out[len(out)-1]
			g.combineAM(last, line, true)
			// Last minus new is nondecreasing. Keep the new line
			// from the first integer where the difference is >= 0.
			if g.slope.Sign() == 0 {
				if g.offset.Sign() < 0 {
					line.start = hi + 1
					break
				}
			} else {
				cut := -clipAM(g.tmp.Div(&g.offset, &g.slope))
				if cut > last.start {
					line.start = cut
					break
				}
			}
			out = out[:len(out)-1]
		}
		if line.start <= hi {
			out = append(out, line)
		}
	}
	return out
}

// An integer column has real overlap iff the two minima sum to >= 0.
// Every pair gives a global necessary inequality, and considering just
// pairs active together suffices since they attain the smallest sums.
func (g *geometryAM) projectAM(upper, lower []edgeAM, lo, hi int64) (int64, int64) {
	i, j := len(upper)-1, len(lower)-1
	for {
		p, q := upper[i], lower[j]
		g.combineAM(p, q, false)
		switch g.slope.Sign() {
		case -1:
			g.slope.Neg(&g.slope)
			hi = min(hi, clipAM(g.tmp.Div(&g.offset, &g.slope)))
		case 1:
			lo = max(lo, -clipAM(g.tmp.Div(&g.offset, &g.slope)))
		default:
			if g.offset.Sign() < 0 {
				return 1, 0
			}
		}
		if lo > hi || max(p.start, q.start) <= lo {
			return lo, hi
		}
		if p.start >= q.start {
			i--
		}
		if q.start >= p.start {
			j--
		}
	}
}

// For a column x, the scaled primitive is 12 times the sum over y<t
// starting at zero. Group its coefficients in ascending powers of x
// within each row t, t², t³, t⁴. Their magnitudes are at most 2*10^7.
func primitiveAM(c [10]int64) [10]int64 {
	return [10]int64{
		12*c[0] - 6*c[2] + 2*c[5], 12*c[1] - 6*c[4] + 2*c[8], 12*c[3] - 6*c[7], 12 * c[6],
		6*c[2] - 6*c[5] + 3*c[9], 6*c[4] - 6*c[8], 6 * c[7],
		4*c[5] - 6*c[9], 4 * c[8], 3 * c[9],
	}
}

type sumAM struct {
	w                       [10]int64
	constant                bool
	q                       [10]big.Int
	moments                 [5]big.Int
	offset, tmp, term, prod big.Int
}

func (s *sumAM) addAM(dst, src *big.Int, k int64) {
	if k != 0 && src.Sign() != 0 {
		dst.Add(dst, s.prod.Mul(src, big.NewInt(k)))
	}
}

// Shift x to lo+i by triangular additions. The largest translated
// coefficient is below 10^54 even at lo=10^15.
func (s *sumAM) shiftAM(q *[10]big.Int, lo int64) {
	for i, v := range s.w {
		q[i].SetInt64(v)
	}
	if lo == 0 {
		return
	}
	base := 0
	for degree := 3; degree > 0; degree-- {
		for j := degree - 1; j >= 0; j-- {
			for k := j; k < degree; k++ {
				s.addAM(&q[base+k], &q[base+k+1], lo)
			}
		}
		base += degree + 1
	}
}

// Only a truly fractional staircase goes to the callback. Its arguments
// have their own storage and remain untouched for the rest of the call.
func (s *sumAM) stairsAM(fourth Quartic, lo, n, a, d int64) *big.Int {
	var p [10]big.Int
	s.shiftAM(&p, lo)
	z := new(big.Int)
	c := [15]*big.Int{z, z, &p[0], z, &p[1], &p[4], z, &p[2], &p[5], &p[7],
		z, &p[3], &p[6], &p[8], &p[9]}
	return fourth(n, a, new(big.Int).Set(&s.offset), d, c)
}

// Sum the primitive on t=first+k*i. Its first-order factor t stays
// outside the Horner substitution, leaving only four coefficients.
func (s *sumAM) affineAM(total *big.Int, lo, n, first, k, sign int64) {
	if first == 0 && k == 0 {
		return
	}
	if s.constant {
		// Both endpoint values belong to [0,height], bounding the
		// increment over the whole segment and the endpoint sum.
		ends := 2*first + (n-1)*k
		s.term.Mul(big.NewInt(n), big.NewInt(ends))
		s.addAM(total, &s.term, sign*(s.w[0]/2))
		return
	}
	q := &s.q
	s.shiftAM(q, lo)
	base := 9
	for length := 1; length <= 3; length++ {
		next := base - length - 1
		for i := 0; i < length; i++ {
			s.addAM(&q[next+i], &q[base+i], first)
			s.addAM(&q[next+i+1], &q[base+i], k)
		}
		base = next
	}
	if n == 1 {
		s.addAM(total, &q[0], sign*first)
		return
	}
	m := &s.moments
	m[0].SetInt64(n)
	m[1].Mul(&m[0], big.NewInt(n-1))
	m[1].Rsh(&m[1], 1)
	m[2].Mul(&m[1], big.NewInt(2*n-1))
	m[2].Quo(&m[2], big.NewInt(3))
	m[3].Mul(&m[1], &m[1])
	if k != 0 && q[3].Sign() != 0 {
		s.tmp.Mul(&m[1], big.NewInt(6))
		s.tmp.Sub(&s.tmp, big.NewInt(1))
		m[4].Mul(&m[2], &s.tmp)
		m[4].Quo(&m[4], big.NewInt(5))
	}
	for i := 0; i < 4; i++ {
		if q[i].Sign() != 0 {
			s.term.Mul(&m[i], big.NewInt(sign*first))
			s.addAM(&s.term, &m[i+1], sign*k)
			total.Add(total, s.prod.Mul(&q[i], &s.term))
		}
	}
}

// Real overlap ensures ceil(lower) <= floor(upper)+1, so even an empty
// integer column gives a zero difference. Each chain can be summed on
// its own segments without splitting at all the other chain's vertices.
func (s *sumAM) walkAM(total *big.Int, edges []edgeAM, lo, hi, sign int64, fourth Quartic) {
	for i := len(edges) - 1; i >= 0 && hi >= lo; i-- {
		e := edges[i]
		if e.start > hi {
			continue
		}
		start := max(lo, e.start)
		n := hi - start + 1
		hi = start - 1
		a, d := e.a, e.d
		s.offset.Mul(big.NewInt(a), big.NewInt(start))
		s.offset.Add(&s.offset, e.b)
		if sign > 0 {
			s.offset.Add(&s.offset, big.NewInt(d))
		} else {
			// -floor(z/d) = floor((d-1-z)/d).
			s.offset.Sub(big.NewInt(d-1), &s.offset)
			a = -a
		}
		// The box and projected range guarantee that both endpoints
		// are between zero and height, including the exclusive top.
		var first, k int64
		if d == 1 {
			first, k = s.offset.Int64(), a
		} else {
			s.tmp.DivMod(&s.offset, big.NewInt(d), &s.term)
			first = s.tmp.Int64()
			if a != 0 && n > 1 {
				s.tmp.Mul(big.NewInt(a), big.NewInt(n-1))
				s.tmp.Add(&s.tmp, &s.offset)
				delta := s.tmp.Div(&s.tmp, big.NewInt(d)).Int64() - first
				// Floor increments are two consecutive integers.
				// An integral mean forces every increment to agree.
				k = delta / (n - 1)
				extra := delta % (n - 1)
				if extra < 0 {
					k--
					extra += n - 1
				}
				if extra == 1 || extra > 0 && extra == n-2 {
					// Exactly one exceptional increment. Here k=floor(a/d)
					// and k*d=a-r for 0<r<d. Split at the one change,
					// using the steeper base slope if only one step is low.
					r, b := a-k*d, s.term.Int64()
					cut, jump := (d-1-b)/r+1, int64(1)
					if extra != 1 {
						cut, jump = b/(d-r)+1, -1
						k++
					}
					// k*cut is the difference of two grid endpoints
					// minus the unit jump, so it fits in int64.
					s.affineAM(total, start, cut, first, k, sign)
					s.affineAM(total, start+cut, n-cut, first+k*cut+jump, k, sign)
					continue
				}
				if extra != 0 {
					val := s.stairsAM(fourth, start, n, a, d)
					if sign > 0 {
						total.Add(total, val)
					} else {
						total.Sub(total, val)
					}
					continue
				}
			}
		}
		s.affineAM(total, start, n, first, k, sign)
	}
}

func gridAM(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	total := new(big.Int)
	if width == 0 || height == 0 || c == ([10]int64{}) {
		return total
	}
	// Sweep in the direction yielding more integral slopes. Break ties
	// in favor of shorter segments, which can avoid more floor sums.
	balance := 0
	for _, r := range rules {
		if r.U != 0 && r.V != 0 {
			if r.V%r.U == 0 {
				balance++
			}
			if r.U%r.V == 0 {
				balance--
			}
		}
	}
	swap := balance > 0 || balance == 0 && width > height
	if swap {
		width, height = height, width
		c[1], c[2] = c[2], c[1]
		c[3], c[5] = c[5], c[3]
		c[6], c[9] = c[9], c[6]
		c[7], c[8] = c[8], c[7]
	}
	lo, hi, top, bottom := int64(0), width-1, height-1, int64(0)
	var g geometryAM
	// At most 48 input lines and the two horizontal box edges.
	// Fill from opposite ends, keeping both sorts on private storage.
	var lines [50]edgeAM
	i, j := 0, len(lines)
	for _, r := range rules {
		u, v := r.U, r.V
		if swap {
			u, v = v, u
		}
		switch {
		case u == 0 && v == 0:
			if r.W.Sign() < 0 {
				return total
			}
		case v == 0 && u > 0:
			hi = min(hi, clipAM(g.tmp.Div(r.W, big.NewInt(u))))
		case v == 0:
			lo = max(lo, -clipAM(g.tmp.Div(r.W, big.NewInt(-u))))
		case u == 0 && v > 0:
			top = min(top, clipAM(g.tmp.Div(r.W, big.NewInt(v))))
		case u == 0:
			bottom = min(bottom, clipAM(g.tmp.Div(r.W, big.NewInt(-v))))
		case v > 0:
			lines[i] = edgeAM{a: -u, b: r.W, d: v}
			i++
		default:
			j--
			lines[j] = edgeAM{a: -u, b: r.W, d: -v}
		}
	}
	if lo > hi || -bottom > top {
		return total
	}
	s := sumAM{w: primitiveAM(c), constant: c == [10]int64{c[0]}}
	if i == 0 && j == len(lines) {
		s.affineAM(total, lo, hi-lo+1, top+1, 0, 1)
		s.affineAM(total, lo, hi-lo+1, -bottom, 0, -1)
		return total.Quo(total, big.NewInt(12))
	}
	lines[i] = edgeAM{d: 1, b: big.NewInt(top)}
	lines[j-1] = edgeAM{d: 1, b: big.NewInt(bottom)}
	up := g.chainAM(lines[:i+1], lo, hi)
	down := g.chainAM(lines[j-1:], lo, hi)
	lo, hi = g.projectAM(up, down, lo, hi)
	if lo > hi {
		return total
	}
	s.walkAM(total, up, lo, hi, 1, fourth)
	s.walkAM(total, down, lo, hi, -1, fourth)
	return total.Quo(total, big.NewInt(12))
}
