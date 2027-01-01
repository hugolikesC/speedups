package main

import "math/big"

// Each surviving boundary y=(a*x+b)/d has a single inclusive interval of
// integer columns. Opposing boundaries also clip the shared x projection.
// The numerator pointer is read-only, including when it aliases a rule.
type edgeBJ struct {
	a, d, lo, hi int64
	b            *big.Int
	top          bool
}

func absBJ(x int64) int64 {
	if x < 0 {
		return -x
	}
	return x
}

func gcdBJ(a, b int64) int64 {
	a, b = absBJ(a), absBJ(b)
	for b != 0 {
		a, b = b, a%b
	}
	return a
}

// Solve m*x <= r. Return direction and an inclusive endpoint. A zero
// direction instead returns the sign of r. All relevant x are below
// 10^15, so a more distant cut may safely saturate before conversion.
func boundBJ(m, r *big.Int) (int, int64) {
	dir := m.Sign()
	if dir == 0 {
		return 0, int64(r.Sign())
	}
	var q, positive big.Int
	if dir < 0 {
		m = positive.Neg(m)
	}
	q.Div(r, m)
	if q.BitLen() > 60 {
		return dir, int64(dir*q.Sign()) * (1 << 60)
	}
	return dir, int64(dir) * q.Int64()
}

// On an existing edge, u*x+v*y<=w becomes
// (u*d+v*a)*x <= w*d-v*b. Use machine arithmetic only where both
// products in each sum have magnitude below 2^61.
func crossBJ(e *edgeBJ, u, v int64, w *big.Int, buf *[5]big.Int) (int, int64) {
	if (absBJ(u)|absBJ(v)|absBJ(e.a)|e.d) < 1<<20 && w.BitLen() <= 41 && e.b.BitLen() <= 41 {
		m, r := u*e.d+v*e.a, w.Int64()*e.d-v*e.b.Int64()
		if m == 0 {
			return 0, r
		}
		z := absBJ(m)
		q := r / z
		if r%z < 0 {
			q--
		}
		if m < 0 {
			return -1, -q
		}
		return 1, q
	}
	m, r, t, den, vert := &buf[0], &buf[1], &buf[2], &buf[3], &buf[4]
	den.SetInt64(e.d)
	vert.SetInt64(v)
	m.SetInt64(u).Mul(m, den).Add(m, t.SetInt64(e.a).Mul(t, vert))
	r.Mul(w, den).Sub(r, t.Mul(e.b, vert))
	return boundBJ(m, r)
}

// Subtract two prefixes to obtain sums of 1,x,...,x^4 on [lo,hi].
func spanBJ(lo, hi int64, p *[5]big.Int, fourth bool) {
	if hi < 4096 {
		// Even before division by five, the fourth-power numerator
		// is bounded by (hi+1)^5 <= 2^60.
		l, r := lo*(lo-1)/2, hi*(hi+1)/2
		sl, sr := l*(2*lo-1)/3, r*(2*hi+1)/3
		p[0].SetInt64(hi - lo + 1)
		p[1].SetInt64(r - l)
		p[2].SetInt64(sr - sl)
		p[3].SetInt64(r*r - l*l)
		if fourth {
			p[4].SetInt64((sr*(6*r-1) - sl*(6*l-1)) / 5)
		}
		return
	}
	var n, t, s, z big.Int
	for _, end := range [...]int64{hi + 1, lo} {
		if end == 0 {
			break
		}
		n.SetInt64(end)
		t.Mul(&n, z.SetInt64(end-1)).Rsh(&t, 1)
		s.Mul(&t, z.SetInt64(2*end-1)).Quo(&s, big.NewInt(3))
		if end == lo {
			n.Neg(&n)
			s.Neg(&s)
		}
		p[0].Add(&p[0], &n)
		p[2].Add(&p[2], &s)
		if fourth {
			z.Mul(&t, big.NewInt(6)).Sub(&z, big.NewInt(1))
			z.Mul(&z, &s).Quo(&z, big.NewInt(5))
			p[4].Add(&p[4], &z)
		}
		z.Mul(&t, &t)
		if end == lo {
			p[1].Sub(&p[1], &t)
			p[3].Sub(&p[3], &z)
			break
		}
		p[1].Set(&t)
		p[3].Set(&z)
	}
}

func boxBJ(xl, xr, yl, yr int64, c [10]int64) *big.Int {
	var x, y [5]big.Int
	spanBJ(xl, xr, &x, false)
	spanBJ(yl, yr, &y, false)
	out := new(big.Int)
	var t big.Int
	pos := 0
	for degree := 0; degree <= 3; degree++ {
		for j := 0; j <= degree; j++ {
			if c[pos] != 0 {
				t.Mul(&x[degree-j], &y[j]).Mul(&t, big.NewInt(c[pos]))
				out.Add(out, &t)
			}
			pos++
		}
	}
	return out
}

// F(x,t)=12*sum(P(x,y),0<=y<t), grouped by t,t^2,t^3,t^4 and
// increasing x exponent within a group. Magnitudes are <= 20*10^6.
func primitiveBJ(c [10]int64) [10]int64 {
	return [10]int64{
		12*c[0] - 6*c[2] + 2*c[5], 12*c[1] - 6*c[4] + 2*c[8],
		12*c[3] - 6*c[7], 12 * c[6],
		6*(c[2]-c[5]) + 3*c[9], 6 * (c[4] - c[8]), 6 * c[7],
		4*c[5] - 6*c[9], 4 * c[8], 3 * c[9],
	}
}

// An integral progression t=m*x+b needs no callback. Form moments
// sum(x^i*t^j) in place, each from two neighbors of the preceding row.
func affineBJ(lo, hi, m int64, b *big.Int, f *[10]int64) *big.Int {
	out := new(big.Int)
	if m == 0 && b.Sign() == 0 {
		return out
	}
	var p [5]big.Int
	spanBJ(lo, hi, &p, m != 0)
	var tmp big.Int
	slope := big.NewInt(m)
	k := 0
	for size := 4; size > 0; size-- {
		for i := 0; i < size; i++ {
			p[i].Mul(&p[i], b)
			if m != 0 {
				p[i].Add(&p[i], tmp.Mul(slope, &p[i+1]))
			}
			if f[k] != 0 {
				out.Add(out, tmp.Mul(&p[i], big.NewInt(f[k])))
			}
			k++
		}
	}
	return out
}

// Translate F(x,t) to F(lo+i,t) by repeated addition within each row.
// Even the largest constant is bounded by 20*10^6*(1+lo)^3 < 10^60.
func shiftBJ(lo int64, f *[10]int64) (weights [15]*big.Int) {
	if lo > 0 && lo <= 4096 {
		// The cubic translation stays below 20*10^6*4097^3.
		g := *f
		g[0] += lo * (f[1] + lo*(f[2]+lo*f[3]))
		g[1] += lo * (2*f[2] + 3*lo*f[3])
		g[2] += 3 * lo * f[3]
		g[4] += lo * (f[5] + lo*f[6])
		g[5] += 2 * lo * f[6]
		g[7] += lo * f[8]
		f, lo = &g, 0
	}
	var values [15]big.Int
	for i := range values {
		weights[i] = &values[i]
	}
	index := [10]int{2, 4, 7, 11, 5, 8, 12, 9, 13, 14}
	for j, k := range index {
		weights[k].SetInt64(f[j])
	}
	if lo != 0 {
		var t big.Int
		offset := big.NewInt(lo)
		for size, base := 4, 0; size >= 2; size, base = size-1, base+size {
			row := index[base : base+size]
			for start := size - 2; start >= 0; start-- {
				for i := start; i < size-1; i++ {
					dst := weights[row[i]]
					dst.Add(dst, t.Mul(offset, weights[row[i+1]]))
				}
			}
		}
	}
	return
}

func sumEdgeBJ(e *edgeBJ, lo, hi int64, f *[10]int64, fourth Quartic) *big.Int {
	n := hi - lo + 1
	// Upper endpoints use floor(y)+1, lower endpoints use ceil(y).
	add := e.d
	if !e.top {
		add--
	}
	b := new(big.Int).Add(e.b, big.NewInt(add))
	if e.d == 1 {
		return affineBJ(lo, hi, e.a, b, f)
	}
	var t big.Int
	b.Add(b, t.Mul(big.NewInt(lo), big.NewInt(e.a)))
	// After removing the integer slope every step is zero or one.
	// The initial phase alone tells whether all steps are identical.
	if n <= e.d {
		m, r := e.a/e.d, e.a%e.d
		if r < 0 {
			r += e.d
			m--
		}
		var first, phase big.Int
		first.DivMod(b, big.NewInt(e.d), &phase)
		p := phase.Int64()
		if r == 0 || n-1 <= (e.d-1-p)/r || n-1 <= p/(e.d-r) {
			if r != 0 && n-1 > (e.d-1-p)/r {
				m++
			}
			first.Sub(&first, t.Mul(big.NewInt(lo), big.NewInt(m)))
			return affineBJ(lo, hi, m, &first, f)
		}
	}
	// |b| <= 2*10^30+10^15 after the shift. The callback sees fresh
	// immutable arguments and never needs an unbounded x prefix.
	return fourth(n, e.a, b, e.d, shiftBJ(lo, f))
}

func gridBJ(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	out := new(big.Int)
	if width == 0 || height == 0 || c == [10]int64{} {
		return out
	}
	xl, xr, yl, yr := int64(0), width-1, int64(0), height-1
	mixed := make([]Rule, 0, 48)
	preference := 0
	for _, r := range rules {
		if r.U == 0 || r.V == 0 {
			low, high := &xl, &xr
			if r.U == 0 {
				low, high = &yl, &yr
			}
			sign, end := boundBJ(big.NewInt(r.U+r.V), r.W)
			if sign > 0 {
				*high = min(*high, end)
			} else if sign < 0 {
				*low = max(*low, end)
			} else if end < 0 {
				return out
			}
			if *low > *high {
				return out
			}
			continue
		}
		// The left side is a multiple of g at every lattice point.
		if g := gcdBJ(r.U, r.V); g > 1 {
			r.U /= g
			r.V /= g
			r.W = new(big.Int).Div(r.W, big.NewInt(g))
		}
		if absBJ(r.U) == 1 {
			preference++
		}
		if absBJ(r.V) == 1 {
			preference--
		}
		mixed = append(mixed, r)
	}
	if len(mixed) == 0 {
		return boxBJ(xl, xr, yl, yr, c)
	}
	swap := xr-xl > 1 && (yr-yl <= 1 || preference > 0)
	if swap {
		xl, xr, yl, yr = yl, yr, xl, xr
		c[1], c[2], c[3], c[5] = c[2], c[1], c[5], c[3]
		c[6], c[7], c[8], c[9] = c[9], c[8], c[7], c[6]
	}
	edges := make([]edgeBJ, 2, 50)
	edges[0] = edgeBJ{0, 1, xl, xr, big.NewInt(yr), true}
	edges[1] = edgeBJ{0, 1, xl, xr, big.NewInt(yl), false}
	var buf [5]big.Int
	for _, rule := range mixed {
		u, v, w := rule.U, rule.V, rule.W
		if swap {
			u, v = v, u
		}
		top := v > 0
		lo, hi := xl, xr
		for i := range edges {
			old := &edges[i]
			if old.lo > old.hi || old.lo > xr || old.hi < xl {
				continue
			}
			dir, cut := crossBJ(old, u, v, w, &buf)
			if old.top == top {
				// The old support owns equality. Only a strict improvement
				// can take a column from it.
				switch {
				case dir > 0:
					old.hi = min(old.hi, cut)
					lo = max(lo, cut+1)
				case dir < 0:
					old.lo = max(old.lo, cut)
					hi = min(hi, cut-1)
				case cut < 0:
					old.hi = -1
				default:
					hi = -1
				}
			} else {
				// If the opposite bound fails the new constraint, every
				// point in that column fails it too.
				switch {
				case dir > 0:
					xr = min(xr, cut)
				case dir < 0:
					xl = max(xl, cut)
				case cut < 0:
					return out
				}
				if xl > xr {
					return out
				}
				lo, hi = max(lo, xl), min(hi, xr)
			}
			if lo > hi {
				break
			}
		}
		if lo <= hi {
			next := edgeBJ{-u, v, lo, hi, w, true}
			if !top {
				next = edgeBJ{u, -v, lo, hi, new(big.Int).Neg(w), false}
			}
			edges = append(edges, next)
		}
	}
	if len(edges) == 2 {
		return boxBJ(xl, xr, yl, yr, c)
	}
	f := primitiveBJ(c)
	for i := range edges {
		e := &edges[i]
		lo, hi := max(e.lo, xl), min(e.hi, xr)
		if lo <= hi {
			value := sumEdgeBJ(e, lo, hi, &f, fourth)
			if e.top {
				out.Add(out, value)
			} else {
				out.Sub(out, value)
			}
		}
	}
	// A thin column may contain no integer y. In that case its two
	// endpoints coincide and its signed contributions cancel exactly.
	return out.Quo(out, big.NewInt(12))
}
