package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// For t=0..height use F(x,t)=12*sum_{0<=y<t} cost(x,y).
// Group coefficients by increasing powers of t, then powers of x.
func primitiveAY(c [10]int64) [10]int64 {
	return [10]int64{
		12*c[0] - 6*c[2] + 2*c[5], 12*c[1] - 6*c[4] + 2*c[8], 12*c[3] - 6*c[7], 12 * c[6],
		6*c[2] - 6*c[5] + 3*c[9], 6*c[4] - 6*c[8], 6 * c[7],
		4*c[5] - 6*c[9], 4 * c[8], 3 * c[9],
	}
}

// Up to 64 by 64, intersect columns with integer arithmetic. Corner
// values have magnitude at most 126*10^15. After handling larger bounds
// separately, the remaining differences fit int64. The 128 primitive
// evaluations together are bounded by 128*10*20000000*64^4 < 2^59.
func tinyAY(width, height int64, rules []Rule, p [10]int64) *big.Int {
	var low, stop [64]int64
	for x := int64(0); x < width; x++ {
		stop[x] = height
	}
	const capAY int64 = 126000000000000000
	for _, r := range rules {
		if !r.W.IsInt64() {
			if r.W.Sign() < 0 {
				return new(big.Int)
			}
			continue
		}
		b := r.W.Int64()
		if b < -capAY {
			return new(big.Int)
		}
		if b > capAY {
			continue
		}
		for x := int64(0); x < width; x++ {
			if r.V > 0 && b >= 0 {
				stop[x] = min(stop[x], b/r.V+1)
			} else if b < 0 {
				if r.V < 0 {
					low[x] = max(low[x], (-b-r.V-1)/(-r.V))
				} else {
					stop[x] = 0
				}
			}
			b -= r.U
		}
	}
	var z int64
	for x := int64(0); x < width; x++ {
		if low[x] >= stop[x] {
			continue
		}
		a := p[0] + x*(p[1]+x*(p[2]+x*p[3]))
		b := p[4] + x*(p[5]+x*p[6])
		c := p[7] + x*p[8]
		l, h := low[x], stop[x]
		z += h*(a+h*(b+h*(c+h*p[9]))) - l*(a+l*(b+l*(c+l*p[9])))
	}
	return big.NewInt(z / 12)
}

// Each chain is the minimum of (a*x+b)/d on integer x.
// The first chain bounds y, the second bounds -y.
type lineAY struct {
	a, d, start int64
	b           *big.Int
}

// Descending slope order. Products have up to 100 bits. Multiplication
// of a negative numerator as uint64 adds d to the high word.
func compareAY(p, q lineAY) int {
	ph, pl := bits.Mul64(uint64(p.a), uint64(q.d))
	qh, ql := bits.Mul64(uint64(q.a), uint64(p.d))
	m := int64(ph) - ((p.a >> 63) & q.d)
	n := int64(qh) - ((q.a >> 63) & p.d)
	if m > n || m == n && pl > ql {
		return -1
	}
	if m < n || m == n && pl < ql {
		return 1
	}
	return 0
}

type clipAY struct{ slope, base, k, t big.Int }

// Trim one interval by u*x<=w. Divide before narrowing any large bound.
func (g *clipAY) axisAY(lo, hi *int64, u int64, w *big.Int) bool {
	if u <= 0 && w.Sign() >= 0 {
		return true
	}
	if u >= 0 && w.Sign() < 0 {
		return false
	}
	if u > 0 {
		q := g.t.Div(w, g.k.SetInt64(u))
		if q.IsInt64() {
			*hi = min(*hi, q.Int64())
		}
	} else {
		q := g.t.Div(w, g.k.SetInt64(-u))
		q.Neg(q)
		if !q.IsInt64() {
			return false
		}
		*lo = max(*lo, q.Int64())
	}
	return *lo <= *hi
}

// Clear the two positive denominators of p +/- q.
func (g *clipAY) pairAY(p, q lineAY, sign int64) {
	g.k.SetInt64(q.d)
	g.slope.Mul(g.t.SetInt64(p.a), &g.k)
	g.base.Mul(p.b, &g.k)
	g.k.SetInt64(sign * p.d)
	g.t.SetInt64(q.a)
	g.slope.Add(&g.slope, g.t.Mul(&g.t, &g.k))
	g.base.Add(&g.base, g.t.Mul(q.b, &g.k))
}

func (g *clipAY) signAY(x int64) int {
	g.t.Mul(&g.slope, g.k.SetInt64(x))
	return g.t.Add(&g.t, &g.base).Sign()
}

func (g *clipAY) chainAY(lines []lineAY, lo, hi int64) []lineAY {
	slices.SortFunc(lines, compareAY)
	hull := lines[:0]
next:
	for _, line := range lines {
		line.start = lo
		for len(hull) > 0 {
			back := hull[len(hull)-1]
			g.pairAY(back, line, -1)
			if g.signAY(hi) <= 0 {
				continue next
			}
			if g.signAY(back.start) < 0 {
				// The difference changes sign inside [back.start,hi].
				// Its slope is positive, and its integer crossing fits.
				g.base.Neg(&g.base)
				line.start = g.base.Div(&g.base, &g.slope).Int64() + 1
				break
			}
			hull = hull[:len(hull)-1]
		}
		hull = append(hull, line)
	}
	return hull
}

// Real feasibility means top+bottom>=0. This is an interval since
// each possible pair imposes a linear inequality. Jump over the part
// excluded by the current pair. Each further jump retires an edge.
func (g *clipAY) boundAY(top, bottom []lineAY, x, end int64, forward bool) (int64, bool) {
	i, j := 0, 0
	if !forward {
		i, j = len(top)-1, len(bottom)-1
	}
	for {
		g.pairAY(top[i], bottom[j], 1)
		if g.signAY(x) >= 0 {
			return x, true
		}
		if g.signAY(end) < 0 {
			return 0, false
		}
		// The signs bracket the zero, so either rounded cut is in
		// the current interval before conversion to int64.
		if forward {
			x = -g.base.Div(&g.base, &g.slope).Int64()
			for i+1 < len(top) && top[i+1].start <= x {
				i++
			}
			for j+1 < len(bottom) && bottom[j+1].start <= x {
				j++
			}
		} else {
			g.slope.Neg(&g.slope)
			x = g.base.Div(&g.base, &g.slope).Int64()
			for top[i].start > x {
				i--
			}
			for bottom[j].start > x {
				j--
			}
		}
	}
}

// Translate the primitive from x to start+x. Synthetic division
// extracts its successive Taylor coefficients, without any fractions.
// Each output is bounded by 20*10^6*(1+start)^3, below 10^60.
func weightsAY(p [10]int64, start int64) [15]*big.Int {
	var q [11]big.Int
	for i, v := range p {
		q[i].SetInt64(v)
	}
	if start != 0 {
		var k, t big.Int
		k.SetInt64(start)
		offset := 0
		for size := 4; size >= 2; size-- {
			for j := offset + size - 2; j >= offset; j-- {
				for i := j; i < offset+size-1; i++ {
					if q[i+1].Sign() != 0 {
						q[i].Add(&q[i], t.Mul(&k, &q[i+1]))
					}
				}
			}
			offset += size
		}
	}
	z := &q[10]
	return [15]*big.Int{z, z, &q[0], z, &q[1], &q[4], z, &q[2], &q[5], &q[7], z, &q[3], &q[6], &q[8], &q[9]}
}

type accountAY struct {
	p             [10]int64
	n, center2    int64
	m             [4]big.Int
	k, t, v, stop big.Int
}

// Flat stops and single columns need only the first four power sums.
// With s=first+last the mean of x is s/2 and its variance (n²-1)/12.
func (w *accountAY) flatAY(out *big.Int, l, r, y int64, lower bool) {
	if y == 0 {
		return
	}
	n, s := r-l, l+r-1
	if n != w.n || s != w.center2 {
		w.n, w.center2 = n, s
		m := &w.m
		m[0].SetInt64(n)
		m[1].Mul(&m[0], w.k.SetInt64(s)).Rsh(&m[1], 1)
		w.t.Mul(&w.k, &w.k)
		w.v.Mul(&m[0], &m[0])
		w.v.Sub(&w.v, w.k.SetInt64(1))
		m[2].Mul(&w.t, w.k.SetInt64(3)).Add(&m[2], &w.v)
		m[2].Mul(&m[2], &m[0]).Quo(&m[2], w.k.SetInt64(12))
		m[3].Add(&w.t, &w.v).Mul(&m[3], &m[1]).Rsh(&m[3], 2)
	}
	w.stop.SetInt64(y)
	w.v.SetInt64(0)
	end := 10
	for count := 1; count <= 4; count++ {
		w.v.Mul(&w.v, &w.stop)
		end -= count
		for i, c := range w.p[end : end+count] {
			if c != 0 {
				w.v.Add(&w.v, w.t.Mul(&w.m[i], w.k.SetInt64(c)))
			}
		}
	}
	w.v.Mul(&w.v, &w.stop)
	if lower {
		out.Sub(out, &w.v)
	} else {
		out.Add(out, &w.v)
	}
}

// Sum each chain separately. A switch of the opposite boundary never
// splits this run. The integral stops are floor(top)+1 and -floor(bottom).
func (w *accountAY) sumAY(out *big.Int, chain []lineAY, lo, hi int64, lower bool, fourth Quartic) {
	stop := hi + 1
	for i := len(chain) - 1; i >= 0 && stop > lo; i-- {
		edge := chain[i]
		l := max(edge.start, lo)
		if l >= stop {
			continue
		}
		r := stop
		stop = l
		if edge.a == 0 {
			y := edge.b.Int64() + 1
			if lower {
				y = -edge.b.Int64()
			}
			w.flatAY(out, l, r, y, lower)
			continue
		}
		a, d, n := edge.a, edge.d, r-l
		// |b| <= 2*10^30 + 10^15 after the change of origin.
		b := new(big.Int).Mul(w.k.SetInt64(a), w.t.SetInt64(l))
		b.Add(b, edge.b)
		if lower {
			a = -a
			b.Sub(w.k.SetInt64(d-1), b)
		} else {
			b.Add(b, w.k.SetInt64(d))
		}
		// Test a plateau only if the entire change is less than d.
		// On the feasible projection each stop lies in [0,height].
		if n == 1 || max(a, -a) <= (d-1)/(n-1) {
			w.v.DivMod(b, w.k.SetInt64(d), &w.t)
			end := w.t.Int64() + a*(n-1)
			if end >= 0 && end < d {
				w.flatAY(out, l, r, w.v.Int64(), lower)
				continue
			}
		}
		value := fourth(n, a, b, d, weightsAY(w.p, l))
		if lower {
			out.Sub(out, value)
		} else {
			out.Add(out, value)
		}
	}
}

func gridAY(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	if width == 0 || height == 0 || c == [10]int64{} {
		return new(big.Int)
	}
	p := primitiveAY(c)
	if width <= 64 && height <= 64 {
		return tinyAY(width, height, rules, p)
	}
	lo, hi, low, high := int64(0), width-1, int64(0), height-1
	var g clipAY
	var buf [50]lineAY
	i, j := 0, len(buf)
	for _, r := range rules {
		switch {
		case r.U <= 0 && r.V <= 0 && r.W.Sign() >= 0:
			continue
		case r.U >= 0 && r.V >= 0 && r.W.Sign() < 0:
			return new(big.Int)
		case r.V == 0:
			if !g.axisAY(&lo, &hi, r.U, r.W) {
				return new(big.Int)
			}
		case r.U == 0:
			if !g.axisAY(&low, &high, r.V, r.W) {
				return new(big.Int)
			}
		case r.V > 0:
			buf[i] = lineAY{-r.U, r.V, 0, r.W}
			i++
		default:
			j--
			buf[j] = lineAY{-r.U, -r.V, 0, r.W}
		}
	}
	out := new(big.Int)
	w := accountAY{p: p}
	if i == 0 && j == len(buf) {
		w.flatAY(out, lo, hi+1, high+1, false)
		w.flatAY(out, lo, hi+1, low, true)
	} else {
		buf[i] = lineAY{0, 1, lo, big.NewInt(high)}
		j--
		buf[j] = lineAY{0, 1, lo, big.NewInt(-low)}
		top := g.chainAY(buf[:i+1], lo, hi)
		bottom := g.chainAY(buf[j:], lo, hi)
		var ok bool
		lo, ok = g.boundAY(top, bottom, lo, hi, true)
		if !ok {
			return out
		}
		hi, ok = g.boundAY(top, bottom, hi, lo, false)
		if !ok {
			return out
		}
		// On this projection floor(top)+floor(bottom)>=-1. A column
		// with no integer y has equal integral stops and cancels exactly.
		w.sumAY(out, top, lo, hi, false, fourth)
		w.sumAY(out, bottom, lo, hi, true, fourth)
	}
	return out.Quo(out, big.NewInt(12))
}
