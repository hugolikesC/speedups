package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// A bound is y <= (w-u*x)/d, or the same inequality for -y.
// Store the first integer column on which this bound is active.
type lineCJ struct {
	u, d, start int64
	w           *big.Int
}

// The signed product u*d needs at most 101 bits. For negative u,
// the unsigned multiplication has an extra d in its high word.
func productCJ(u, d int64) (int64, uint64) {
	h, l := bits.Mul64(uint64(u), uint64(d))
	return int64(h) - (u >> 63 & d), l
}

func orderCJ(p, q lineCJ) int {
	h, l := productCJ(p.u, q.d)
	t, r := productCJ(q.u, p.d)
	if h < t || h == t && l < r {
		return -1
	}
	if h == t && l == r {
		return 0
	}
	return 1
}

// Reuse storage for an inequality m*x <= b or a crossing m*x >= b.
type clipCJ struct {
	m, b, l, r, z big.Int
	first, last   int64
}

func (s *clipCJ) pairCJ(p, q lineCJ, sign int64) {
	s.l.SetInt64(q.d)
	s.r.SetInt64(sign * p.d)
	s.m.Mul(&s.l, big.NewInt(p.u))
	s.m.Add(&s.m, s.z.Mul(&s.r, big.NewInt(q.u)))
	s.b.Mul(&s.l, p.w)
	s.b.Add(&s.b, s.z.Mul(&s.r, q.w))
}

// Clamp huge quotients before negation. Only comparisons with 0..10^15 matter.
func (s *clipCJ) floorCJ(n, d *big.Int) int64 {
	if n.BitLen() <= 51 && d.IsInt64() {
		a, b := n.Int64(), d.Int64()
		if a < 0 {
			return -1 - (-1-a)/b
		}
		return a / b
	}
	s.z.Div(n, d)
	if s.z.BitLen() > 51 {
		return int64(s.z.Sign()) << 51
	}
	return s.z.Int64()
}

func (s *clipCJ) restrictCJ(m, b *big.Int, lo, hi *int64) bool {
	if m.Sign() > 0 {
		*hi = min(*hi, s.floorCJ(b, m))
	} else if m.Sign() < 0 {
		*lo = max(*lo, -s.floorCJ(b, s.l.Neg(m)))
	} else if b.Sign() < 0 {
		return false
	}
	return *lo <= *hi
}

func (s *clipCJ) cornerCJ(x, y int64, r Rule) int {
	if x <= 4000 && y <= 4000 {
		// At most two products bounded by 4*10^18 each.
		return s.b.SetInt64(x*r.U + y*r.V).Cmp(r.W)
	}
	s.b.Mul(big.NewInt(x), big.NewInt(r.U))
	s.b.Add(&s.b, s.z.Mul(big.NewInt(y), big.NewInt(r.V)))
	return s.b.Cmp(r.W)
}

// Increasing u/d means a new bound replaces a suffix. Pop covered
// segments and write the envelope over the sorted private input.
func (s *clipCJ) hullCJ(lines []lineCJ, cap int64) []lineCJ {
	lines = append(lines, lineCJ{0, 1, s.first, big.NewInt(cap)})
	slices.SortFunc(lines, orderCJ)
	out := lines[:0]
next:
	for _, p := range lines {
		p.start = s.first
		for len(out) > 0 {
			q := out[len(out)-1]
			s.pairCJ(p, q, -1)
			if s.m.Sign() == 0 && s.b.Sign() > 0 {
				continue next
			}
			if s.m.Sign() != 0 {
				cut := -s.floorCJ(s.r.Neg(&s.b), &s.m)
				if cut > s.last {
					continue next
				}
				if cut > q.start {
					p.start = cut
					break
				}
			}
			out = out[:len(out)-1]
		}
		out = append(out, p)
	}
	return out
}

// Every pair bounds the feasible projection. Intersect only pairs
// active at an endpoint and jump past any pieces eliminated by the cut.
// When both endpoints pass, concavity gives feasibility in between.
func (s *clipCJ) trimCJ(edges *[2][]lineCJ, right bool, pin *lineCJ) bool {
	for {
		a, b := edges[0][0], edges[1][0]
		if right {
			a = edges[0][len(edges[0])-1]
			b = edges[1][len(edges[1])-1]
		}
		s.pairCJ(a, b, 1)
		if !s.restrictCJ(&s.m, &s.b, &s.first, &s.last) {
			return false
		}
		if s.m.Sign() == 0 && s.b.Sign() == 0 {
			*pin = a
		}
		moved := false
		for j, v := range edges {
			if right {
				for v[len(v)-1].start > s.last {
					v = v[:len(v)-1]
				}
			} else {
				for len(v) > 1 && v[1].start <= s.first {
					v = v[1:]
				}
			}
			moved = moved || len(v) != len(edges[j])
			edges[j] = v
		}
		if !moved {
			return true
		}
	}
}

// Moment k initially holds the sum of i^k. Multiplying the weight
// by a+b*i advances them in place, from low to high.
type powersCJ [5]big.Int

func (p *powersCJ) timesCJ(a, b int64, degree int, tmp *big.Int) {
	for i := 0; i <= degree; i++ {
		tmp.Mul(&p[i], big.NewInt(a))
		p[i].Mul(&p[i+1], big.NewInt(b))
		p[i].Add(&p[i], tmp)
	}
}

// Sum a polynomial on (x+dx*i,y+dy*i) by its mixed moments.
// This handles horizontal spans, integral slopes and pinned lines.
func linearCJ(n, x, dx, y, dy int64, c *[15]int64) *big.Int {
	var p, row powersCJ
	var z big.Int
	p[0].SetInt64(n)
	p[1].Mul(&p[0], big.NewInt(n-1))
	p[1].Rsh(&p[1], 1)
	p[2].Mul(&p[1], big.NewInt(2*n-1))
	p[2].Quo(&p[2], big.NewInt(3))
	p[3].Mul(&p[1], &p[1])
	z.Mul(&p[1], big.NewInt(6))
	z.Sub(&z, big.NewInt(1))
	p[4].Mul(&p[2], &z)
	p[4].Quo(&p[4], big.NewInt(5))
	sum := new(big.Int)
	for j := 0; j <= 4; j++ {
		if j > 0 {
			p.timesCJ(y, dy, 4-j, &z)
		}
		last := 4 - j
		for last >= 0 && c[(last+j)*(last+j+1)/2+j] == 0 {
			last--
		}
		if last < 0 {
			continue
		}
		if x != 0 || dx != 1 {
			for k := 0; k <= last; k++ {
				row[k].Set(&p[k])
			}
		}
		for i := 0; i <= last; i++ {
			val := &p[i]
			if x != 0 || dx != 1 {
				if i > 0 {
					row.timesCJ(x, dx, last-i, &z)
				}
				val = &row[0]
			}
			weight := c[(i+j)*(i+j+1)/2+j]
			if weight != 0 {
				sum.Add(sum, z.Mul(val, big.NewInt(weight)))
			}
		}
	}
	return sum
}

// If two opposing constraints coincide, solve u*x+d*y=w once.
// The first valid x plus multiples of d/g enumerates the line implicitly.
func onLineCJ(lo, hi int64, p lineCJ, c [10]int64) *big.Int {
	u, d := big.NewInt(p.u), big.NewInt(p.d)
	var inv, q, r big.Int
	g := q.GCD(&inv, nil, u, d).Int64()
	dx := p.d / g
	q.DivMod(p.w, big.NewInt(g), &r)
	if r.Sign() != 0 {
		return new(big.Int)
	}
	r.Mul(&q, &inv)
	r.Sub(&r, big.NewInt(lo))
	x := lo + r.Mod(&r, big.NewInt(dx)).Int64()
	if x > hi {
		return new(big.Int)
	}
	q.Mul(u, big.NewInt(x))
	q.Sub(p.w, &q)
	y := q.Div(&q, d).Int64()
	var w [15]int64
	copy(w[:], c[:])
	return linearCJ((hi-x)/dx+1, x, dx, y, -p.u/g, &w)
}

// F(x,t) is twelve times the sum of charges at 0 <= y < t.
type integralCJ struct {
	c    [15]int64
	base [15]*big.Int
}

// Changing x to s+i changes only six coefficients. They involve
// at most s^3 and are below 10^54. Shared values are immutable.
func (f *integralCJ) shiftCJ(s int64) [15]*big.Int {
	if f.base[0] == nil {
		var slots [15]big.Int
		for i, v := range f.c {
			f.base[i] = slots[i].SetInt64(v)
		}
	}
	w := f.base
	if s != 0 {
		x := big.NewInt(s)
		add := func(i int, b, c, d int64) {
			if b == 0 && c == 0 && d == 0 {
				return
			}
			v := new(big.Int).Mul(big.NewInt(d), x)
			v.Add(v, big.NewInt(c))
			v.Mul(v, x)
			v.Add(v, big.NewInt(b))
			v.Mul(v, x)
			w[i] = v.Add(v, w[i])
		}
		a := &f.c
		add(2, a[4], a[7], a[11])
		add(4, 2*a[7], 3*a[11], 0)
		add(5, a[8], a[12], 0)
		add(7, 3*a[11], 0, 0)
		add(8, 2*a[12], 0, 0)
		add(9, a[13], 0, 0)
	}
	return w
}

// The two limits for the primitive are floor(U)+1 and -floor(V).
// Real feasibility places both in [0,height]. Where the real interval
// contains no lattice point, the two limits coincide exactly.
func (f *integralCJ) runCJ(p lineCJ, start, n int64, lower bool, fourth Quartic) *big.Int {
	var b, y big.Int
	a, d := -p.u, p.d
	if lower {
		a = -a
		b.Sub(big.NewInt(d-1), p.w)
	} else {
		b.Add(p.w, big.NewInt(d))
	}
	b.Add(&b, y.Mul(big.NewInt(a), big.NewInt(start)))
	// Only two adjacent integer steps are possible. An integral
	// average forces all steps equal, impossible over d nonintegral steps.
	whole := a%d == 0
	if !whole && n > d {
		return fourth(n, a, &b, d, f.shiftCJ(start))
	}
	first := y.Div(&b, big.NewInt(d)).Int64()
	rise := a / d
	if !whole && n > 1 {
		y.Mul(big.NewInt(a), big.NewInt(n-1))
		y.Add(&y, &b)
		diff := y.Div(&y, big.NewInt(d)).Int64() - first
		if diff%(n-1) != 0 {
			return fourth(n, a, &b, d, f.shiftCJ(start))
		}
		rise = diff / (n - 1)
	}
	if first == 0 && rise == 0 {
		return new(big.Int)
	}
	return linearCJ(n, start, 1, first, rise, &f.c)
}

func gridCJ(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	result := new(big.Int)
	if width == 0 || height == 0 || c == [10]int64{} {
		return result
	}
	var g clipCJ
	g.last = width - 1
	bottom, top := int64(0), height-1
	var buf [2][49]lineCJ
	e := [2][]lineCJ{buf[0][:0], buf[1][:0]}
	for _, r := range rules {
		if r.V == 0 || r.U == 0 || width == 1 || height == 1 {
			low, high, scale := &g.first, &g.last, r.U
			if r.V != 0 && height > 1 {
				low, high, scale = &bottom, &top, r.V
			}
			if !g.restrictCJ(g.m.SetInt64(scale), r.W, low, high) {
				return result
			}
			continue
		}
		low, high, b, t := g.first, g.last, bottom, top
		if r.U < 0 {
			low, high = high, low
		}
		if r.V < 0 {
			b, t = t, b
		}
		if g.cornerCJ(low, b, r) > 0 {
			return result
		}
		if g.cornerCJ(high, t, r) <= 0 {
			continue
		}
		j, d := 0, r.V
		if d < 0 {
			j, d = 1, -d
		}
		e[j] = append(e[j], lineCJ{r.U, d, 0, r.W})
	}
	e[0] = g.hullCJ(e[0], top)
	e[1] = g.hullCJ(e[1], -bottom)
	var pin lineCJ
	if !g.trimCJ(&e, false, &pin) || len(e[0])+len(e[1]) > 2 && !g.trimCJ(&e, true, &pin) {
		return result
	}
	if pin.d != 0 {
		return onLineCJ(g.first, g.last, pin, c)
	}
	f := integralCJ{c: [15]int64{2: 12*c[0] - 6*c[2] + 2*c[5], 4: 12*c[1] - 6*c[4] + 2*c[8],
		5: 6*c[2] - 6*c[5] + 3*c[9], 7: 12*c[3] - 6*c[7], 8: 6 * (c[4] - c[8]), 9: 4*c[5] - 6*c[9],
		11: 12 * c[6], 12: 6 * c[7], 13: 4 * c[8], 14: 3 * c[9]}}
	for side, chain := range e {
		if side == 1 && len(chain) == 1 && chain[0].u == 0 && bottom == 0 {
			break
		}
		end := g.last + 1
		for k := len(chain) - 1; k >= 0; k-- {
			start := max(g.first, chain[k].start)
			v := f.runCJ(chain[k], start, end-start, side == 1, fourth)
			if side == 1 {
				result.Sub(result, v)
			} else {
				result.Add(result, v)
			}
			end = start
		}
	}
	return result.Quo(result, big.NewInt(12))
}
