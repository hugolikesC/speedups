package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// Upper bounds on y and on -y both have the form (a*x+b)/d.
// The numerator offset is immutable, including during sorting.
type boundG struct {
	a, d, from int64
	b          *big.Int
}

// Compare rational slopes in descending order. Their unsigned cross
// products use at most 100 bits. Swap the magnitudes for two negatives.
func orderG(p, q boundG) int {
	a, u, d, v := p.a, q.a, p.d, q.d
	if a < 0 {
		if u >= 0 {
			return 1
		}
		a, u, d, v = -u, -a, v, d
	} else if u < 0 {
		return -1
	}
	h, l := bits.Mul64(uint64(a), uint64(v))
	g, k := bits.Mul64(uint64(u), uint64(d))
	if h > g || h == g && l > k {
		return -1
	}
	if h == g && l == k {
		return 0
	}
	return 1
}

// Scratch for signed products, including offsets times divisors.
type geometryG struct{ m, b, s, t, z big.Int }

// Construct p +/- q over a common positive denominator.
func (g *geometryG) pairG(p, q boundG, add bool) {
	g.s.SetInt64(q.d)
	g.t.SetInt64(p.d)
	if !add {
		g.t.Neg(&g.t)
	}
	g.m.Mul(big.NewInt(p.a), &g.s)
	g.m.Add(&g.m, g.z.Mul(big.NewInt(q.a), &g.t))
	g.b.Mul(p.b, &g.s)
	g.b.Add(&g.b, g.z.Mul(q.b, &g.t))
}

// Restrict [lo,hi] to m*x+b >= 0. All candidate x are nonnegative.
func (g *geometryG) clipG(lo, hi *int64) bool {
	switch g.m.Sign() {
	case 0:
		return g.b.Sign() >= 0
	case 1:
		if g.b.Sign() < 0 {
			g.z.Div(&g.b, &g.m)
			g.z.Neg(&g.z)
			if !g.z.IsInt64() {
				return false
			}
			*lo = max(*lo, g.z.Int64())
		}
	default:
		if g.b.Sign() < 0 {
			return false
		}
		g.z.Div(&g.b, g.t.Neg(&g.m))
		if g.z.IsInt64() {
			*hi = min(*hi, g.z.Int64())
		}
	}
	return *lo <= *hi
}

// Each new line can take only a suffix of the current lower envelope.
// Remove wholly superseded edges. Ties can go to either line.
func (g *geometryG) hullG(lines []boundG, lo, hi int64) []boundG {
	slices.SortFunc(lines, orderG)
	out := lines[:0]
next:
	for _, q := range lines {
		q.from = lo
		for len(out) > 0 {
			p := out[len(out)-1]
			g.pairG(p, q, false)
			start, end := p.from, hi
			if !g.clipG(&start, &end) {
				continue next
			}
			if start > p.from {
				q.from = start
				break
			}
			out = out[:len(out)-1]
		}
		out = append(out, q)
	}
	return out
}

// A cubic or quartic on an integer progression needs at most five
// samples. Its kth forward difference at zero has weight C(n,k+1).
func progressionG(n, x, y, dx, dy int64, c []int64) *big.Int {
	var v [5]big.Int
	var row, temp, w big.Int
	size := 1
	last := len(c) - 1
	for last > 0 && c[last] == 0 {
		last--
	}
	for size*(size+1)/2 <= last {
		size++
	}
	count := int(min(n, int64(size)))
	sum := new(big.Int)
	for i := 0; i < count; i++ {
		// Horner in y with polynomial rows in x.
		for j := size - 1; j >= 0; j-- {
			row.SetInt64(c[size*(size-1)/2+j])
			for k := size - 2; k >= j; k-- {
				row.Add(temp.Mul(&row, big.NewInt(x)), big.NewInt(c[k*(k+1)/2+j]))
			}
			v[i].Add(temp.Mul(&v[i], big.NewInt(y)), &row)
		}
		if int64(count) == n {
			sum.Add(sum, &v[i])
		}
		x += dx
		y += dy
	}
	if int64(count) == n {
		return sum
	}
	w.SetInt64(n)
	for i := 0; i < count; i++ {
		sum.Add(sum, temp.Mul(&w, &v[0]))
		for j := 0; j < count-i-1; j++ {
			v[j].Sub(&v[j+1], &v[j])
		}
		if i+1 < count {
			temp.Mul(&w, big.NewInt(n-int64(i)-1))
			w.Quo(&temp, big.NewInt(int64(i+2)))
		}
	}
	return sum
}

// A horizontal edge needs only four power sums in x. Write twice
// each x as the sum of the endpoints plus a symmetric deviation.
func flatG(lo, hi, y int64, c [15]int64) *big.Int {
	m, n, h := big.NewInt(lo+hi), big.NewInt(hi-lo+1), big.NewInt(y)
	var s1, s2, s3, a, b, z big.Int
	a.Mul(m, m)
	b.Mul(n, n)
	b.Sub(&b, big.NewInt(1))
	s1.Mul(n, m)
	s1.Rsh(&s1, 1)
	z.Add(&a, &b)
	s3.Mul(&s1, &z)
	s3.Rsh(&s3, 2)
	z.Add(&z, a.Lsh(&a, 1))
	s2.Mul(n, &z)
	s2.Quo(&s2, big.NewInt(12))
	sum := new(big.Int)
	for i, s := range [...]*big.Int{n, &s1, &s2, &s3} {
		a.SetInt64(0)
		for j := 4 - i; j >= 1; j-- {
			a.Add(z.Mul(&a, h), big.NewInt(c[(i+j)*(i+j+1)/2+j]))
		}
		sum.Add(sum, z.Mul(s, &a))
	}
	return sum.Mul(sum, h)
}

// Opposing coincident bounds force one equality d*y=a*x+b. Solve
// for the first valid column and integrate just the lattice progression.
func pinnedG(lo, hi int64, e boundG, c [10]int64) *big.Int {
	var a, d, z, inv, rem big.Int
	a.SetInt64(e.a)
	d.SetInt64(e.d)
	g := z.GCD(&inv, nil, &a, &d).Int64()
	step := e.d / g
	z.Mul(&a, big.NewInt(lo))
	z.Add(&z, e.b)
	z.DivMod(&z, big.NewInt(g), &rem)
	if rem.Sign() != 0 {
		return new(big.Int)
	}
	z.Mul(&z, &inv)
	z.Neg(&z)
	lo += z.Mod(&z, big.NewInt(step)).Int64()
	if lo > hi {
		return new(big.Int)
	}
	z.Mul(&a, big.NewInt(lo))
	z.Add(&z, e.b)
	y := z.Div(&z, &d).Int64()
	return progressionG(1+(hi-lo)/step, lo, y, step, e.a/g, c[:])
}

// Translate the primitive in x by s. Only six coefficients change.
// No result exceeds 10^54 since the translation degree is at most three.
func translateG(w [15]int64, s int64) (p [15]*big.Int) {
	var zero big.Int
	for i, v := range w {
		if v == 0 {
			p[i] = &zero
		} else {
			p[i] = big.NewInt(v)
		}
	}
	if s == 0 {
		return
	}
	x := big.NewInt(s)
	shift := func(i int, a, b, d int64) {
		if a == 0 && b == 0 && d == 0 {
			return
		}
		z := new(big.Int).Mul(big.NewInt(d), x)
		z.Add(z, big.NewInt(b))
		z.Mul(z, x)
		z.Add(z, big.NewInt(a))
		z.Mul(z, x)
		p[i] = z.Add(z, p[i])
	}
	shift(2, w[4], w[7], w[11])
	shift(4, 2*w[7], 3*w[11], 0)
	shift(7, 3*w[11], 0, 0)
	shift(5, w[8], w[12], 0)
	shift(8, 2*w[12], 0, 0)
	shift(9, w[13], 0, 0)
	return
}

// Evaluate one exclusive height t, either floor(U)+1 or -floor(V).
// After projection all heights are in [0,height], so both endpoint
// floors and their difference fit int64. If their secant has integer
// slope, the true line is in [secant,secant+1) throughout the run.
func edgeTotalG(e boundG, lo, hi int64, lower bool, w [15]int64, fourth Quartic) *big.Int {
	a, d := e.a, e.d
	var b, z big.Int
	if lower {
		a = -a
		b.Sub(big.NewInt(d-1), e.b)
	} else {
		b.Add(e.b, big.NewInt(d))
	}
	b.Add(&b, z.Mul(big.NewInt(a), big.NewInt(lo)))
	n := hi - lo + 1
	den := big.NewInt(d)
	first := z.Div(&b, den).Int64()
	slope := a / d
	if n > 1 && a%d != 0 {
		z.Mul(big.NewInt(a), big.NewInt(n-1))
		z.Add(&z, &b)
		diff := z.Div(&z, den).Int64() - first
		if diff%(n-1) != 0 {
			return fourth(n, a, &b, d, translateG(w, lo))
		}
		slope = diff / (n - 1)
	}
	if slope == 0 {
		if first == 0 {
			return new(big.Int)
		}
		return flatG(lo, hi, first, w)
	}
	return progressionG(n, lo, first, 1, slope, w[:])
}

func gridG(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	sum := new(big.Int)
	if width == 0 || height == 0 || c == [10]int64{} {
		return sum
	}
	lo, hi, bottom, top := int64(0), width-1, int64(0), height-1
	var g geometryG
	var storage [2][49]boundG
	up, down := storage[0][:0], storage[1][:0]
	for _, rule := range rules {
		u, v, w := rule.U, rule.V, rule.W
		if width == 1 {
			u = 0
		}
		if height == 1 {
			v = 0
		}
		if u == 0 || v == 0 {
			g.b.Set(w)
			if v == 0 {
				g.m.SetInt64(-u)
				if !g.clipG(&lo, &hi) {
					return sum
				}
			} else {
				g.m.SetInt64(-v)
				if !g.clipG(&bottom, &top) {
					return sum
				}
			}
			continue
		}
		// For a nonnegative limit the maximizing corner can establish
		// redundancy. Otherwise test the minimizing corner for impossibility.
		far := w.Sign() >= 0
		x, y := lo, bottom
		if (u > 0) == far {
			x = hi
		}
		if (v > 0) == far {
			y = top
		}
		g.m.Mul(big.NewInt(u), big.NewInt(x))
		g.m.Add(&g.m, g.z.Mul(big.NewInt(v), big.NewInt(y)))
		if far && g.m.Cmp(w) <= 0 {
			continue
		}
		if !far && g.m.Cmp(w) > 0 {
			return sum
		}
		if v > 0 {
			up = append(up, boundG{-u, v, lo, w})
		} else {
			down = append(down, boundG{-u, -v, lo, w})
		}
	}
	up = g.hullG(append(up, boundG{0, 1, lo, big.NewInt(top)}), lo, hi)
	down = g.hullG(append(down, boundG{0, 1, lo, big.NewInt(-bottom)}), lo, hi)

	// Every active pair requires U+V>=0 over the entire feasible
	// projection. Conversely, every x has its own pair checked here.
	var pinned *boundG
	for i, j := len(up)-1, len(down)-1; i >= 0 && j >= 0; {
		p, q := up[i], down[j]
		g.pairG(p, q, true)
		if !g.clipG(&lo, &hi) {
			return sum
		}
		if g.m.Sign() == 0 && g.b.Sign() == 0 {
			pinned = &up[i]
		}
		if p.from >= q.from {
			i--
		}
		if q.from >= p.from {
			j--
		}
	}
	if pinned != nil {
		return pinnedG(lo, hi, *pinned, c)
	}

	// Twelve times the discrete primitive in y. An empty real slice
	// has been clipped out. An empty lattice slice cancels exactly.
	w := [15]int64{2: 12*c[0] - 6*c[2] + 2*c[5], 4: 12*c[1] - 6*c[4] + 2*c[8],
		5: 6*c[2] - 6*c[5] + 3*c[9], 7: 12*c[3] - 6*c[7], 8: 6 * (c[4] - c[8]),
		9: 4*c[5] - 6*c[9], 11: 12 * c[6], 12: 6 * c[7], 13: 4 * c[8], 14: 3 * c[9]}
	for side, chain := range [2][]boundG{up, down} {
		if side == 1 && len(chain) == 1 && chain[0].a == 0 && bottom == 0 {
			break
		}
		last := hi
		for i := len(chain) - 1; i >= 0 && last >= lo; i-- {
			start := max(lo, chain[i].from)
			if start > last {
				continue
			}
			part := edgeTotalG(chain[i], start, last, side == 1, w, fourth)
			if side == 0 {
				sum.Add(sum, part)
			} else {
				sum.Sub(sum, part)
			}
			last = start - 1
		}
	}
	return sum.Quo(sum, big.NewInt(12))
}
