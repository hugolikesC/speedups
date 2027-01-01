package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// A line bounds y or -y above by (a*x+b)/d, d positive. Only the
// integer columns starting at start belong to its piece of the minimum.
type lineAN struct {
	a, d, start int64
	b           *big.Int
}

// Signed 128-bit product, with positive multiplier. The unsigned high
// word is below d, so correcting a negative factor fits in int64.
func productAN(a, d int64) (int64, uint64) {
	h, l := bits.Mul64(uint64(a), uint64(d))
	if a < 0 {
		return int64(h) - d, l
	}
	return int64(h), l
}

func slopeAN(p, q lineAN) int {
	h, l := productAN(p.a, q.d)
	k, m := productAN(q.a, p.d)
	if h > k || h == k && l > m {
		return -1
	}
	if h < k || h == k && l < m {
		return 1
	}
	return 0
}

// Only used to clip coordinates. Both saturated endpoints lie outside
// the grid, including after a negation to turn floor into ceiling.
func floorAN(b, d *big.Int) int64 {
	const limitAN = 1_000_000_000_000_000
	var q big.Int
	q.Div(b, d)
	if !q.IsInt64() {
		return int64(q.Sign()) * limitAN
	}
	return min(limitAN, max(-limitAN, q.Int64()))
}

type pairAN struct{ m, k, tmp big.Int }

// Numerator of p+q for feasibility or p-q for an intersection.
func (s *pairAN) setAN(p, q lineAN, sum bool) {
	if p.d == q.d {
		if sum {
			s.m.SetInt64(p.a + q.a)
			s.k.Add(p.b, q.b)
		} else {
			s.m.SetInt64(p.a - q.a)
			s.k.Sub(p.b, q.b)
		}
		return
	}
	d := p.d
	if !sum {
		d = -d
	}
	r, t := big.NewInt(q.d), big.NewInt(d)
	s.m.Mul(big.NewInt(p.a), r)
	s.m.Add(&s.m, s.tmp.Mul(big.NewInt(q.a), t))
	s.k.Mul(p.b, r)
	s.k.Add(&s.k, s.tmp.Mul(q.b, t))
}

func (s *pairAN) signAN(x int64) int {
	s.tmp.Mul(&s.m, big.NewInt(x))
	return s.tmp.Add(&s.tmp, &s.k).Sign()
}

// Descending slopes make a new line competitive on a suffix. Reuse
// the private input slice as a stack, keeping strictly increasing starts.
func hullAN(lines []lineAN, lo, hi int64) []lineAN {
	slices.SortFunc(lines, slopeAN)
	stack := lines[:0]
	var s pairAN
	for _, p := range lines {
		p.start = lo
		for len(stack) > 0 {
			last := stack[len(stack)-1]
			s.setAN(last, p, false)
			if s.signAN(last.start) >= 0 {
				stack = stack[:len(stack)-1]
				continue
			}
			if s.signAN(hi) < 0 {
				p.start = hi + 1
			} else {
				// Last loses somewhere after its start, so m > 0.
				p.start = -floorAN(&s.k, &s.m)
			}
			break
		}
		if p.start <= hi {
			stack = append(stack, p)
		}
	}
	return stack
}

// A column is feasible over the reals iff all upper/reflected-lower
// pairs have nonnegative sum. Each failed endpoint supplies a violated
// pair. Jump to its first legal column, advancing a chain or finishing.
// Once both endpoints pass, every affine inequality holds in between.
func clipAN(up, down []lineAN, lo, hi int64) (int64, int64) {
	var s pairAN
	for {
		for len(up) > 1 && up[1].start <= lo {
			up = up[1:]
		}
		for len(down) > 1 && down[1].start <= lo {
			down = down[1:]
		}
		s.setAN(up[0], down[0], true)
		if s.signAN(lo) >= 0 {
			break
		}
		if s.m.Sign() <= 0 {
			return 1, 0
		}
		lo = -floorAN(&s.k, &s.m)
		if lo > hi {
			return 1, 0
		}
	}
	for {
		for up[len(up)-1].start > hi {
			up = up[:len(up)-1]
		}
		for down[len(down)-1].start > hi {
			down = down[:len(down)-1]
		}
		s.setAN(up[len(up)-1], down[len(down)-1], true)
		if s.signAN(hi) >= 0 {
			return lo, hi
		}
		// The pair holds at lo, hence its slope is strictly negative.
		hi = floorAN(&s.k, s.m.Neg(&s.m))
	}
}

// Sums of x^0 through x^4 on [0,n). For n <= 4096 even the
// undivided numerator for the fourth power is bounded by n^5.
func powersAN(m *[5]big.Int, n int64) {
	m[0].SetInt64(n)
	if n <= 4096 {
		t := n * (n - 1) / 2
		q := t * (2*n - 1) / 3
		m[1].SetInt64(t)
		m[2].SetInt64(q)
		m[3].SetInt64(t * t)
		m[4].SetInt64(q * (6*t - 1) / 5)
		return
	}
	m[1].Rsh(m[1].Mul(&m[0], big.NewInt(n-1)), 1)
	m[2].Quo(m[2].Mul(&m[1], big.NewInt(2*n-1)), big.NewInt(3))
	m[3].Mul(&m[1], &m[1])
	m[4].Sub(m[4].Mul(&m[1], big.NewInt(6)), big.NewInt(1))
	m[4].Quo(m[4].Mul(&m[4], &m[2]), big.NewInt(5))
}

func momentsAN(m *[5]big.Int, l, r int64) {
	powersAN(m, r)
	if l != 0 {
		var left [5]big.Int
		powersAN(&left, l)
		for i := range m {
			m[i].Sub(&m[i], &left[i])
		}
	}
}

func boxAN(lo, hi, bottom, top int64, c [10]int64) *big.Int {
	if c == [10]int64{c[0]} {
		count := new(big.Int).Mul(big.NewInt(hi-lo+1), big.NewInt(top-bottom+1))
		return count.Mul(count, big.NewInt(c[0]))
	}
	var x, y [5]big.Int
	momentsAN(&x, lo, hi+1)
	momentsAN(&y, bottom, top+1)
	total := new(big.Int)
	var prod big.Int
	for k := 0; k <= 3; k++ {
		for j := 0; j <= k; j++ {
			if v := c[k*(k+1)/2+j]; v != 0 {
				prod.Mul(&x[k-j], &y[j])
				total.Add(total, prod.Mul(&prod, big.NewInt(v)))
			}
		}
	}
	return total
}

// With t=a*x+b update sum x^i*t^(j-1) to sum x^i*t^j in place.
// Ascending i retains both moments needed for each update.
func affineAN(start, end, a int64, b *big.Int, p *[15]int64) *big.Int {
	var m [5]big.Int
	momentsAN(&m, start, end)
	var tmp big.Int
	out := new(big.Int)
	slope := big.NewInt(a)
	for j := 1; j <= 4; j++ {
		for i := 0; i <= 4-j; i++ {
			m[i].Mul(&m[i], b)
			m[i].Add(&m[i], tmp.Mul(&m[i+1], slope))
			k := i + j
			if v := p[k*(k+1)/2+j]; v != 0 {
				out.Add(out, tmp.Mul(&m[i], big.NewInt(v)))
			}
		}
	}
	return out
}

// Translate x by start for a single callback on the edge. Each power
// of t has x-degree at most three. Shifted coefficients stay below 1e54.
func translateAN(start int64, p *[15]int64) (z [15]*big.Int) {
	var storage [15]big.Int
	for i, v := range p {
		z[i] = storage[i].SetInt64(v)
	}
	if start != 0 {
		x := big.NewInt(start)
		var tmp big.Int
		for j := 1; j <= 3; j++ {
			for k := 3; k >= j; k-- {
				for r := k; r <= 3; r++ {
					i := r*(r+1)/2 + j
					z[i].Add(z[i], tmp.Mul(z[i+r+1], x))
				}
			}
		}
	}
	return z
}

// The half-open integer section is [-floor(down), floor(up)+1).
// It can be empty but never reversed on the clipped interval. Sum the
// two primitives independently, even when their breakpoints differ.
func integrateAN(chain []lineAN, lower bool, lo, hi int64, p *[15]int64, fourth Quartic) *big.Int {
	total := new(big.Int)
	end := hi + 1
	for i := len(chain) - 1; i >= 0 && end > lo; i-- {
		line := chain[i]
		start := max(lo, line.start)
		if start >= end {
			continue
		}
		a, d := line.a, line.d
		var b big.Int
		if lower {
			a = -a
			b.Sub(big.NewInt(d-1), line.b)
		} else {
			b.Add(line.b, big.NewInt(d))
		}
		n := end - start
		if d != 1 {
			// The local intercept has magnitude <= 2*10^30+10^15.
			offset := new(big.Int).Mul(big.NewInt(a), big.NewInt(start))
			offset.Add(offset, &b)
			if n <= d {
				// Floor increments are two consecutive integers. An
				// integer average implies they are all equal. Both
				// endpoint values lie in [0,10^15] after clipping.
				var t big.Int
				div := big.NewInt(d)
				first := t.Div(offset, div).Int64()
				t.Mul(big.NewInt(a), big.NewInt(n-1))
				t.Add(&t, offset)
				diff := t.Div(&t, div).Int64() - first
				steps := max(int64(1), n-1)
				if diff%steps == 0 {
					a, d = diff/steps, 1
					b.Mul(big.NewInt(-a), big.NewInt(start))
					b.Add(&b, big.NewInt(first))
				}
			}
			if d != 1 {
				total.Add(total, fourth(n, a, offset, d, translateAN(start, p)))
			}
		}
		if d == 1 && (a != 0 || b.Sign() != 0) {
			total.Add(total, affineAN(start, end, a, &b, p))
		}
		end = start
	}
	return total
}

func gridAN(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	if width == 0 || height == 0 || c == [10]int64{} {
		return new(big.Int)
	}
	lo, hi, bottom, top := int64(0), width-1, int64(0), height-1
	balance, mixed := 0, 0
	for _, r := range rules {
		switch {
		case r.U != 0 && r.V != 0:
			mixed++
			if r.U%r.V != 0 {
				balance++
			}
			if r.V%r.U != 0 {
				balance--
			}
		case r.U > 0:
			hi = min(hi, floorAN(r.W, big.NewInt(r.U)))
		case r.U < 0:
			lo = max(lo, -floorAN(r.W, big.NewInt(-r.U)))
		case r.V > 0:
			top = min(top, floorAN(r.W, big.NewInt(r.V)))
		case r.V < 0:
			bottom = max(bottom, -floorAN(r.W, big.NewInt(-r.V)))
		case r.W.Sign() < 0:
			return new(big.Int)
		}
	}
	if lo > hi || bottom > top {
		return new(big.Int)
	}
	if mixed == 0 {
		return boxAN(lo, hi, bottom, top, c)
	}

	// Prefer more integral slopes. On a tie, shorter spans offer more
	// chances to certify a fractional edge as affine on its active columns.
	swap := balance > 0 || balance == 0 && hi-lo > top-bottom
	if swap {
		lo, hi, bottom, top = bottom, top, lo, hi
		c = [10]int64{c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6]}
	}
	// Grow from opposite ends. At most 48 rules plus the two caps.
	var lines [50]lineAN
	upEnd, downStart := 1, len(lines)-1
	lines[0] = lineAN{d: 1, b: big.NewInt(top)}
	lines[downStart] = lineAN{d: 1, b: big.NewInt(-bottom)}
	for _, r := range rules {
		u, v := r.U, r.V
		if u == 0 || v == 0 {
			continue
		}
		if swap {
			u, v = v, u
		}
		a, b, d := -u, r.W, max(v, -v)
		if d > 1 && a%d == 0 {
			// An integral slope permits rounding the offset once.
			a, b, d = a/d, new(big.Int).Div(b, big.NewInt(d)), 1
		}
		line := lineAN{a: a, b: b, d: d}
		if v > 0 {
			lines[upEnd] = line
			upEnd++
		} else {
			downStart--
			lines[downStart] = line
		}
	}
	up := hullAN(lines[:upEnd], lo, hi)
	down := hullAN(lines[downStart:], lo, hi)
	if len(up) == 1 && len(down) == 1 && up[0].a == 0 && down[0].a == 0 {
		return boxAN(lo, hi, bottom, top, c)
	}
	lo, hi = clipAN(up, down, lo, hi)
	if lo > hi {
		return new(big.Int)
	}

	// Twelve times the discrete primitive in y, each coefficient <= 2*10^7.
	p := [15]int64{
		2: 12*c[0] - 6*c[2] + 2*c[5],
		4: 12*c[1] - 6*c[4] + 2*c[8], 5: 6*c[2] - 6*c[5] + 3*c[9],
		7: 12*c[3] - 6*c[7], 8: 6*c[4] - 6*c[8], 9: 4*c[5] - 6*c[9],
		11: 12 * c[6], 12: 6 * c[7], 13: 4 * c[8], 14: 3 * c[9],
	}
	total := integrateAN(up, false, lo, hi, &p, fourth)
	total.Sub(total, integrateAN(down, true, lo, hi, &p, fourth))
	return total.Quo(total, big.NewInt(12))
}
