package main

import (
	"math/big"
	"math/bits"
	"sort"
)

// blockBD sums 24*P over n steps of (dx,dy), each repeated on m
// consecutive rows. X,Y are twice the midpoint. Centered odd moments
// vanish, and the variance of 0,...,n-1 is (n²-1)/12. This covers both
// axis-aligned rectangles and a single line of integer points.
func blockBD(n, m, X, Y, dx, dy int64, c [10]int64) *big.Int {
	x, y := big.NewInt(X), big.NewInt(Y)
	var t, u, v, w big.Int
	linear := func(dst *big.Int, a, b, d int64) {
		dst.SetInt64(a)
		if b != 0 {
			dst.Add(dst, t.Mul(t.SetInt64(b), x))
		}
		if d != 0 {
			dst.Add(dst, t.Mul(t.SetInt64(d), y))
		}
	}
	z := new(big.Int)
	linear(z, 24*c[0], 12*c[1], 12*c[2])
	// For a quadratic monomial Q, use Q(X,Y) for the midpoint
	// contribution and Q(dx,dy)*(n²-1) for its variance correction.
	term := func(a, b *big.Int, da, db, s, p, q, r, h int64, vertical bool) {
		if s|p|q|r|h == 0 {
			return
		}
		linear(&u, 6*s, 3*p, 3*q)
		z.Add(z, u.Mul(&u, v.Mul(a, b)))
		linear(&u, 2*s, r, h)
		if u.Sign() == 0 || (!vertical && db == 0) {
			return
		}
		v.Mul(v.SetInt64(n-1), w.SetInt64(n+1))
		v.Mul(&v, w.SetInt64(da))
		v.Mul(&v, w.SetInt64(db))
		if vertical {
			v.Add(&v, w.Mul(w.SetInt64(m-1), t.SetInt64(m+1)))
		}
		z.Add(z, u.Mul(&u, &v))
	}
	term(x, x, dx, dx, c[3], c[6], c[7], 3*c[6], c[7], false)
	term(x, y, dx, dy, c[4], 0, 0, 2*c[7], 2*c[8], false)
	term(y, y, dy, dy, c[5], c[8], c[9], c[8], 3*c[9], true)
	z.Mul(z, t.SetInt64(n))
	return z.Mul(z, t.SetInt64(m))
}

func floorSmallBD(n, d int64) int64 {
	if n < 0 {
		return -1 - ((-1 - n) / d)
	}
	return n / d
}

// Outside ±2^60, clipping a grid or a tiny column gives the same
// result with a saturated value. Its negation still fits in int64.
func cappedBD(v *big.Int) int64 {
	if v.BitLen() > 60 {
		return int64(v.Sign()) << 60
	}
	return v.Int64()
}

// Tiny grids avoid allocating an envelope. Each numerator is bounded
// by 2^60+15*10^15 after saturation, and |sum| < 16^2*15^3*10^7.
func tinyBD(width, height int64, rules []Rule, c [10]int64) *big.Int {
	var z int64
	for x := int64(0); x < width; x++ {
		lo, hi := int64(0), height-1
		for _, r := range rules {
			b := cappedBD(r.W) - r.U*x
			if r.V > 0 {
				hi = min(hi, floorSmallBD(b, r.V))
			} else if r.V < 0 {
				lo = max(lo, -floorSmallBD(b, -r.V))
			} else if b < 0 {
				hi = -1
			}
			if lo > hi {
				break
			}
		}
		if lo <= hi {
			prefix := func(t int64) int64 {
				s := t * (t - 1) / 2
				return t*(c[0]+x*(c[1]+x*(c[3]+x*c[6]))) + s*(c[2]+x*(c[4]+x*c[7])) +
					s*(2*t-1)/3*(c[5]+x*c[8]) + s*s*c[9]
			}
			z += prefix(hi+1) - prefix(lo)
		}
	}
	return big.NewInt(z)
}

func floorBD(b, d *big.Int) int64 {
	if b.BitLen() <= 62 && d.BitLen() <= 62 {
		return floorSmallBD(b.Int64(), d.Int64())
	}
	return cappedBD(new(big.Int).Div(b, d))
}

// Intersect an inclusive interval with a*x+b >= 0.
func clipBD(lo, hi int64, a, b *big.Int) (int64, int64) {
	if a.Sign() > 0 {
		lo = max(lo, -floorBD(b, a))
	} else if a.Sign() < 0 {
		hi = min(hi, floorBD(b, new(big.Int).Neg(a)))
	} else if b.Sign() < 0 {
		return 1, 0
	}
	return lo, hi
}

// A normalized equality u*x+v*y=level, with v positive, hits one
// residue class modulo v. Clip its parameter k by all remaining rules.
func bandBD(u, v int64, level *big.Int, bounds map[[2]int64]*big.Int, c [10]int64) *big.Int {
	U, V := big.NewInt(u), big.NewInt(v)
	var x, y, m, b, t big.Int
	if v > 1 {
		x.ModInverse(U, V)
		x.Mod(x.Mul(&x, level), V)
	}
	y.Div(y.Sub(level, t.Mul(U, &x)), V)
	lo, hi := int64(0), int64(1e15)
	for pq, w := range bounds {
		p, q := big.NewInt(pq[0]), big.NewInt(pq[1])
		m.Sub(m.Mul(q, U), t.Mul(p, V))
		b.Sub(w, t.Mul(p, &x))
		b.Sub(&b, t.Mul(q, &y))
		lo, hi = clipBD(lo, hi, &m, &b)
		if lo > hi {
			return new(big.Int)
		}
	}
	// Both endpoints are inside the grid, so their sums fit in int64.
	x.Lsh(&x, 1).Add(&x, t.Mul(V, m.SetInt64(lo+hi)))
	y.Lsh(&y, 1).Sub(&y, t.Mul(U, &m))
	return blockBD(hi-lo+1, 1, x.Int64(), y.Int64(), v, -u, c)
}

type edgeBD struct {
	start, a, d int64
	b           *big.Int // (a*x+b)/d, with d positive
}

// Return the numerator of l + sign*r with denominator l.d*r.d.
func combineBD(l, r edgeBD, sign int64, m, b *big.Int) {
	// Small denominators keep each cross product below 2^50 * 2^11.
	if max(l.d, r.d) <= 2048 && max(l.b.BitLen(), r.b.BitLen()) <= 50 {
		m.SetInt64(l.a*r.d + sign*r.a*l.d)
		b.SetInt64(l.b.Int64()*r.d + sign*r.b.Int64()*l.d)
		return
	}
	var s, t big.Int
	m.Mul(m.SetInt64(l.a), s.SetInt64(r.d))
	b.Mul(l.b, &s)
	s.SetInt64(sign * l.d)
	m.Add(m, t.Mul(t.SetInt64(r.a), &s))
	b.Add(b, t.Mul(r.b, &s))
}

func chainBD(lines []edgeBD, lo, hi int64) []edgeBD {
	if len(lines) == 1 {
		return append(lines, edgeBD{start: hi + 1})
	}
	// Distinct primitive normals give distinct slopes. Compare signed
	// 128-bit cross products, correcting each unsigned high word.
	sort.Slice(lines, func(i, j int) bool {
		l, r := lines[i], lines[j]
		p, q := bits.Mul64(uint64(l.a), uint64(r.d))
		s, t := bits.Mul64(uint64(r.a), uint64(l.d))
		p -= uint64(l.a>>63) & uint64(r.d)
		s -= uint64(r.a>>63) & uint64(l.d)
		return int64(p) > int64(s) || p == s && q > t
	})
	hull := lines[:0]
	var m, b big.Int
	for _, line := range lines {
		line.start = lo
		for len(hull) > 0 {
			prev := hull[len(hull)-1]
			combineBD(prev, line, -1, &m, &b)
			// First integer where line <= prev.
			start := -floorBD(&b, &m)
			if start > prev.start {
				line.start = start
				break
			}
			hull = hull[:len(hull)-1]
		}
		if line.start <= hi {
			hull = append(hull, line)
		}
	}
	return append(hull, edgeBD{start: hi + 1})
}

// Both chains are minima of affine functions. Their sum is concave,
// so all columns with nonnegative real gap form one interval.
func spanBD(top, bot []edgeBD, lo, hi int64) (int64, int64) {
	first, last := hi+1, lo-1
	var m, b big.Int
	for lo <= hi {
		stop := min(top[1].start, bot[1].start)
		combineBD(top[0], bot[0], 1, &m, &b)
		l, r := clipBD(lo, stop-1, &m, &b)
		if l <= r {
			first, last = min(first, l), r
		}
		if top[1].start == stop {
			top = top[1:]
		}
		if bot[1].start == stop {
			bot = bot[1:]
		}
		lo = stop
	}
	return first, last
}

// Coefficients of 24*sum_{0<=y<t} P(x+offset,y). The degree in x
// is at most three, so translation gives coefficients below 10^54.
func weightsBD(c [10]int64, offset int64) [15]*big.Int {
	f := [15]int64{2: 24*c[0] - 12*c[2] + 4*c[5], 4: 24*c[1] - 12*c[4] + 4*c[8],
		5: 12*c[2] - 12*c[5] + 6*c[9], 7: 24*c[3] - 12*c[7], 8: 12*c[4] - 12*c[8],
		9: 8*c[5] - 12*c[9], 11: 24 * c[6], 12: 12 * c[7], 13: 8 * c[8], 14: 6 * c[9]}
	var storage [15]big.Int
	var w [15]*big.Int
	for i, v := range f {
		w[i] = storage[i].SetInt64(v)
	}
	if offset != 0 {
		x := big.NewInt(offset)
		var t big.Int
		// Synthetic division, one pass for each power of x, applied
		// in parallel to the coefficients of t, t² and t³.
		for first := 3; first > 0; first-- {
			for deg := first; deg < 4; deg++ {
				for j := 1; j <= first; j++ {
					i := deg*(deg+1)/2 + j
					w[i].Add(w[i], t.Mul(x, w[i+deg+1]))
				}
			}
		}
	}
	return w
}

// Clip each edge just once, even if the opposite chain has many breaks.
// The lower endpoint is -floor(bot), the exclusive upper is floor(top)+1.
// They coincide if the feasible real interval contains no integer.
func edgesBD(chain []edgeBD, lo, hi int64, upper bool, c [10]int64, fourth Quartic) *big.Int {
	total := new(big.Int)
	for i, l := range chain[:len(chain)-1] {
		x, end := max(lo, l.start), min(hi+1, chain[i+1].start)
		if x >= end {
			continue
		}
		n, a, d := end-x, l.a, l.d
		b := new(big.Int)
		var t, u big.Int
		if upper {
			b.Add(l.b, t.SetInt64(d))
		} else {
			a = -a
			b.Sub(t.SetInt64(d-1), l.b)
		}
		// The local intercept is bounded by 2*10^30 + 10^15.
		b.Add(b, t.Mul(t.SetInt64(a), u.SetInt64(x)))
		// The floor can be constant only if |a|*(n-1)<d. This
		// guard also bounds both the product and the final remainder.
		if n == 1 || max(a, -a) <= (d-1)/(n-1) {
			t.DivMod(b, big.NewInt(d), &u)
			if last := u.Int64() + a*(n-1); last >= 0 && last < d {
				if y := t.Int64(); y > 0 {
					total.Add(total, blockBD(n, y, x+end-1, y-1, 1, 0, c))
				}
				continue
			}
		}
		total.Add(total, fourth(n, a, b, d, weightsBD(c, x)))
	}
	return total
}

func unscaleBD(z *big.Int) *big.Int { return z.Quo(z, big.NewInt(24)) }

func gridBD(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	zero := new(big.Int)
	if width == 0 || height == 0 || c == [10]int64{} {
		return zero
	}
	if width <= 16 && height <= 16 {
		return tinyBD(width, height, rules, c)
	}
	if len(rules) == 0 {
		return unscaleBD(blockBD(width, height, width-1, height-1, 1, 0, c))
	}
	// Make every normal primitive, rounding its bound down. Keep
	// only the tightest copy, including the four sides of the box.
	bounds := map[[2]int64]*big.Int{{1, 0}: big.NewInt(width - 1), {-1, 0}: zero,
		{0, 1}: big.NewInt(height - 1), {0, -1}: zero}
	// Favor the orientation with more integral slopes.
	preferRows := 0
	for _, r := range rules {
		u, v, w := r.U, r.V, r.W
		g, h := max(u, -u), max(v, -v)
		for h != 0 {
			g, h = h, g%h
		}
		if g == 0 {
			if w.Sign() < 0 {
				return zero
			}
			continue
		}
		if g != 1 {
			u, v, w = u/g, v/g, new(big.Int).Div(w, big.NewInt(g))
		}
		k := [2]int64{u, v}
		if old := bounds[k]; old == nil {
			if u == 1 || u == -1 {
				preferRows++
			}
			if v == 1 || v == -1 {
				preferRows--
			}
		} else if old.Cmp(w) <= 0 {
			continue
		}
		bounds[k] = w
	}
	// Axis bounds tightened past the origin or beyond the grid can be
	// much larger than int64, so compare them before conversion.
	x0, x1 := new(big.Int).Neg(bounds[[2]int64{-1, 0}]), bounds[[2]int64{1, 0}]
	y0, y1 := new(big.Int).Neg(bounds[[2]int64{0, -1}]), bounds[[2]int64{0, 1}]
	if x0.Cmp(x1) > 0 || y0.Cmp(y1) > 0 {
		return zero
	}
	left, right, bottom, top := x0.Int64(), x1.Int64(), y0.Int64(), y1.Int64()
	if len(bounds) == 4 {
		return unscaleBD(blockBD(right-left+1, top-bottom+1, left+right, bottom+top, 1, 0, c))
	}
	if preferRows > 0 {
		left, right, bottom, top = bottom, top, left, right
	}
	k := len(bounds) - 2
	lines := make([]edgeBD, k*2)
	up, down := lines[:1:k], lines[k:k+1]
	up[0], down[0] = edgeBD{d: 1, b: big.NewInt(top)}, edgeBD{d: 1, b: big.NewInt(-bottom)}
	for key, w := range bounds {
		u, v := key[0], key[1]
		if u == 0 || v == 0 {
			continue
		}
		if other := bounds[[2]int64{-u, -v}]; v > 0 && other != nil {
			switch new(big.Int).Add(w, other).Sign() {
			case -1:
				return zero
			case 0:
				return unscaleBD(bandBD(u, v, w, bounds, c))
			}
		}
		if preferRows > 0 {
			u, v = v, u
		}
		if v > 0 {
			up = append(up, edgeBD{a: -u, b: w, d: v})
		} else {
			down = append(down, edgeBD{a: -u, b: w, d: -v})
		}
	}
	if preferRows > 0 {
		c = [10]int64{c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6]}
	}
	up, down = chainBD(up, left, right), chainBD(down, left, right)
	lo, hi := spanBD(up, down, left, right)
	if lo > hi {
		return zero
	}
	z := edgesBD(up, lo, hi, true, c, fourth)
	return unscaleBD(z.Sub(z, edgesBD(down, lo, hi, false, c, fourth)))
}
