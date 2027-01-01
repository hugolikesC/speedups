package main

import (
	"math/big"
	"math/bits"
)

func absCO(v int64) int64 {
	if v < 0 {
		return -v
	}
	return v
}

// Only the sign of the first return value is used. The second is
// floor(q/abs(p)) for nonzero p. For p=0 only the sign of q matters.
func divideCO(p, q int64) (int64, int64) {
	if p == 0 {
		return 0, q
	}
	d := absCO(p)
	a := q / d
	if q%d < 0 {
		a--
	}
	return p, a
}

// q is always private scratch. Saturate crossings outside both axes
// before converting them to a native integer.
func wideCO(p, q *big.Int) (int64, int64) {
	sign := int64(p.Sign())
	if sign == 0 {
		return 0, int64(q.Sign())
	}
	q.Div(q, p.Abs(p))
	if q.BitLen() > 51 {
		return sign, int64(q.Sign()) << 52
	}
	return sign, q.Int64()
}

func restrictCO(lo, hi *int64, p, z int64) {
	if p > 0 {
		*hi = min(*hi, z)
	} else if p < 0 {
		*lo = max(*lo, -z)
	} else if z < 0 {
		*hi = -1
	}
}

// The edge bounds y or -y above by (w-u*x)/d. Only columns in
// [left,right] can still be assigned to this edge.
type edgeCO struct {
	u, d, left, right int64
	w                 *big.Int
	upper             bool
	size, den         int
}

func makeEdgeCO(u, v int64, w *big.Int, l, r int64) edgeCO {
	d := absCO(v)
	return edgeCO{u, d, l, r, w, v > 0, max(bits.Len64(uint64(absCO(u))), w.BitLen()), bits.Len64(uint64(d))}
}

// Opposite sides add, while two upper or two lower edges compete
// by subtraction. Each small product has magnitude at most 2^62-1,
// leaving room for one extra unit even after adding both products.
type crossCO struct{ p, q, h, k, t big.Int }

func (s *crossCO) compareCO(a, b *edgeCO) (int64, int64) {
	h, k := b.d, a.d
	if a.upper == b.upper {
		k = -k
	}
	if a.size+b.den <= 62 && b.size+a.den <= 62 {
		return divideCO(a.u*h+b.u*k, a.w.Int64()*h+b.w.Int64()*k)
	}
	s.h.SetInt64(h)
	s.k.SetInt64(k)
	s.p.Mul(&s.h, s.t.SetInt64(a.u))
	s.p.Add(&s.p, s.t.Mul(&s.k, s.t.SetInt64(b.u)))
	s.q.Mul(&s.h, a.w)
	s.q.Add(&s.q, s.t.Mul(&s.k, b.w))
	return wideCO(&s.p, &s.q)
}

// Compare only edges whose surviving intervals overlap. For equal
// sides the later edge owns ties. The true winner at each x never
// loses that column, hence every other survivor must face it.
// For a same-side pair the earlier edge wins where p*x > q. For an
// opposite pair feasibility requires p*x <= q. A pair summing
// identically to zero forces all solutions onto its common line.
func projectCO(edges []edgeCO, lo, hi int64) (int64, int64, *edgeCO) {
	var scratch crossCO
	var exact *edgeCO
	for i := range edges {
		a := &edges[i]
		for j := i + 1; j < len(edges); j++ {
			b := &edges[j]
			if max(a.left, b.left, lo) > min(a.right, b.right, hi) {
				continue
			}
			p, z := scratch.compareCO(a, b)
			if a.upper != b.upper {
				restrictCO(&lo, &hi, p, z)
				if lo > hi {
					return lo, hi, nil
				}
				if p == 0 && z == 0 {
					exact = a
				}
			} else if p > 0 {
				a.left = max(a.left, z+1)
				b.right = min(b.right, z)
			} else if p < 0 {
				a.right = min(a.right, -z-1)
				b.left = max(b.left, -z)
			} else if z < 0 {
				b.right = -1
			} else {
				a.right = -1
			}
			if max(lo, a.left) > min(hi, a.right) {
				break
			}
		}
	}
	return lo, hi, exact
}

// Sum the cubic on a box or on a progression. X,Y are twice the
// centroid. For a box use nx,ny and sx=sy=0. For a progression
// use nx points with steps sx,sy and ny=1. Central odd moments vanish.
// For doubled coordinates three times the variance of a unit step
// sequence is n²-1. A progression also has the corresponding covariance.
func centerCO(nx, ny, X, Y, sx, sy int64, c [10]int64) *big.Int {
	out := new(big.Int)
	var v, k big.Int
	if c == ([10]int64{c[0]}) {
		out.Mul(v.SetInt64(nx), k.SetInt64(ny))
		return out.Mul(out, k.SetInt64(c[0]))
	}
	add := func(coeff int64, args ...int64) {
		if coeff == 0 {
			return
		}
		v.SetInt64(coeff)
		for _, z := range args {
			v.Mul(&v, k.SetInt64(z))
		}
		out.Add(out, &v)
	}
	// 24 times the polynomial at the centroid.
	add(24 * c[0])
	add(12*c[1], X)
	add(12*c[2], Y)
	add(6*c[3], X, X)
	add(6*c[4], X, Y)
	add(6*c[5], Y, Y)
	add(3*c[6], X, X, X)
	add(3*c[7], X, X, Y)
	add(3*c[8], X, Y, Y)
	add(3*c[9], Y, Y, Y)
	if sx != 0 {
		add(2*c[4], nx-1, nx+1, sx, sy)
		add(2*c[7], nx-1, nx+1, sx, sy, X)
		add(2*c[8], nx-1, nx+1, sx, sy, Y)
	}
	m := nx
	if sx == 0 {
		sx, sy, m = 1, 1, ny
	}
	add(2*c[3], nx-1, nx+1, sx, sx)
	add(3*c[6], nx-1, nx+1, sx, sx, X)
	add(c[7], nx-1, nx+1, sx, sx, Y)
	add(2*c[5], m-1, m+1, sy, sy)
	add(c[8], m-1, m+1, sy, sy, X)
	add(3*c[9], m-1, m+1, sy, sy, Y)
	out.Mul(out, k.SetInt64(nx))
	out.Mul(out, k.SetInt64(ny))
	return out.Quo(out, k.SetInt64(24))
}

// Solve u*x = w modulo d by Bezout's identity. The projection has
// already excluded every column whose real solution violates a rule.
func equalityCO(e *edgeCO, lo, hi int64, c [10]int64) *big.Int {
	var g, f, q, r, k big.Int
	g.GCD(&f, nil, big.NewInt(e.u), big.NewInt(e.d))
	q.QuoRem(e.w, &g, &r)
	if r.Sign() != 0 {
		return new(big.Int)
	}
	sx, sy := e.d/g.Int64(), -e.u/g.Int64()
	q.Mul(&q, &f)
	q.Sub(&q, k.SetInt64(lo))
	q.Mod(&q, k.SetInt64(sx))
	x := lo + q.Int64()
	if x > hi {
		return new(big.Int)
	}
	q.Mul(q.SetInt64(e.u), k.SetInt64(x))
	q.Sub(e.w, &q)
	q.Quo(&q, k.SetInt64(e.d))
	y := q.Int64()
	if !e.upper {
		y, sy = -y, -sy
	}
	n := (hi-x)/sx + 1
	// Both endpoints lie inside the original box, so each displacement
	// is below 10^15 and a doubled center is below 2*10^15.
	return centerCO(n, 1, 2*x+(n-1)*sx, 2*y+(n-1)*sy, sx, sy, c)
}

// Twelve times the sum over 0<=y<t. Translate x by l so the entire
// length of an edge requires just one rounded sum. Cubic translations
// of coefficients at most 2*10^7 stay within the 10^60 callback limit.
func weightsCO(l int64, c [10]int64) [15]*big.Int {
	var result [15]*big.Int
	zero := new(big.Int)
	for i := range result {
		result[i] = zero
	}
	L := big.NewInt(l)
	var tmp big.Int
	poly := func(a int64, more ...int64) *big.Int {
		if l == 0 {
			return big.NewInt(more[len(more)-1])
		}
		z := big.NewInt(a)
		for _, v := range more {
			z.Mul(z, L)
			z.Add(z, tmp.SetInt64(v))
		}
		return z
	}
	A, B, C, D := 12*c[0]-6*c[2]+2*c[5], 12*c[1]-6*c[4]+2*c[8], 12*c[3]-6*c[7], 12*c[6]
	E, F, G := 6*c[2]-6*c[5]+3*c[9], 6*(c[4]-c[8]), 6*c[7]
	H, I, J := 4*c[5]-6*c[9], 4*c[8], 3*c[9]
	result[2] = poly(D, C, B, A)
	result[4] = poly(3*D, 2*C, B)
	result[7] = poly(3*D, C)
	result[11] = big.NewInt(D)
	result[5] = poly(G, F, E)
	result[8] = poly(2*G, F)
	result[12] = big.NewInt(G)
	result[9] = poly(I, H)
	result[13] = big.NewInt(I)
	result[14] = big.NewInt(J)
	return result
}

func stripCO(e *edgeCO, l, r int64, c [10]int64, fourth Quartic) *big.Int {
	// Upper lengths are floor(ymax)+1. Subtract -floor(max(-y))
	// rows below the lowest admissible point. In columns with real
	// overlap but no integer row the two prefix lengths agree.
	n := r - l + 1
	if e.u == 0 {
		// Axis constraints were already rounded to integer caps.
		rows := -e.w.Int64()
		if e.upper {
			rows = 1 - rows
		}
		if rows == 0 {
			return new(big.Int)
		}
		return centerCO(n, rows, l+r, rows-1, 0, 0, c)
	}
	a, d := -e.u, e.d
	var k, start, end big.Int
	b := big.NewInt(l)
	b.Mul(b, k.SetInt64(a))
	b.Add(b, e.w)
	if e.upper {
		b.Add(b, k.SetInt64(d))
	} else {
		a = -a
		b.Sub(k.SetInt64(d-1), b)
	}
	// |b| <= 2*10^30+10^15. Both lengths are in [0,height].
	start.Div(b, k.SetInt64(d))
	end.Mul(end.SetInt64(a), k.SetInt64(n-1))
	end.Add(&end, b)
	end.Div(&end, k.SetInt64(d))
	first, last := start.Int64(), end.Int64()
	if first == last {
		if first == 0 {
			return new(big.Int)
		}
		return centerCO(n, first, l+r, first-1, 0, 0, c)
	}
	if c == ([10]int64{c[0]}) {
		// Adjacent differences take at most two consecutive values,
		// so an integral mean step implies an arithmetic progression.
		if (last-first)%(n-1) == 0 {
			z := big.NewInt(first + last)
			z.Mul(z, k.SetInt64(n))
			z.Rsh(z, 1)
			return z.Mul(z, k.SetInt64(c[0]))
		}
		var p [15]*big.Int
		zero := new(big.Int)
		for i := range p {
			p[i] = zero
		}
		p[2] = big.NewInt(c[0])
		return fourth(n, a, b, d, p)
	}
	out := fourth(n, a, b, d, weightsCO(l, c))
	return out.Quo(out, k.SetInt64(12))
}

func gridCO(width, height int64, rules []Rule, c [10]int64, fourth Quartic) *big.Int {
	out := new(big.Int)
	if width == 0 || height == 0 || c == ([10]int64{}) {
		return out
	}
	lo, hi, low, high := int64(0), width-1, int64(0), height-1
	var p, q big.Int
	score, count := 0, 0
	for _, rule := range rules {
		u, v := rule.U, rule.V
		if u != 0 && v != 0 {
			// Prefer the orientation with smaller aggregate divisor bits.
			score += bits.Len64(uint64(absCO(v))) - bits.Len64(uint64(absCO(u)))
			count++
			continue
		}
		a, z := wideCO(p.SetInt64(u+v), q.Set(rule.W))
		if u != 0 {
			restrictCO(&lo, &hi, a, z)
		} else {
			restrictCO(&low, &high, a, z)
		}
	}
	if hi < lo || high < low {
		return out
	}
	if count == 0 {
		return centerCO(hi-lo+1, high-low+1, lo+hi, low+high, 0, 0, c)
	}
	if score > 0 {
		lo, hi, low, high = low, high, lo, hi
		c[1], c[2], c[3], c[5] = c[2], c[1], c[5], c[3]
		c[6], c[7], c[8], c[9] = c[9], c[8], c[7], c[6]
	}
	edges := make([]edgeCO, 0, count+2)
	edges = append(edges, makeEdgeCO(0, 1, big.NewInt(high), lo, hi), makeEdgeCO(0, -1, big.NewInt(-low), lo, hi))
	for _, rule := range rules {
		u, v := rule.U, rule.V
		if u == 0 || v == 0 {
			continue
		}
		if score > 0 {
			u, v = v, u
		}
		edges = append(edges, makeEdgeCO(u, v, rule.W, lo, hi))
	}
	lo, hi, exact := projectCO(edges, lo, hi)
	if lo > hi {
		return out
	}
	if exact != nil {
		return equalityCO(exact, lo, hi, c)
	}
	for i := range edges {
		e := &edges[i]
		l, r := max(lo, e.left), min(hi, e.right)
		if l > r {
			continue
		}
		part := stripCO(e, l, r, c, fourth)
		if e.upper {
			out.Add(out, part)
		} else {
			out.Sub(out, part)
		}
	}
	return out
}
