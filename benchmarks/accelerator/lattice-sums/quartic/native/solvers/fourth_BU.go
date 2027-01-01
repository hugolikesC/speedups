package main

import (
	"math/big"
	"math/bits"
)

// Store 12*P in homogeneous rows. The entry at (k,j) multiplies
// choose(k,j) * x^(k-j) * y^j, with another factor of 2 for k=3.
// In these units both an integer shear and a summed finite difference
// use integer coefficients. The pointers refer to distinct private cells.
type polyBU struct {
	p      [15]*big.Int
	tmp    [6]big.Int
	degree int // upper bound, at least two for the general path
}

// Replace y by u*x + y. In a row of degree k, entry j receives
// sum_i choose(k-j,i) u^i p[j+i]. Reuse lower-order expansions.
func (w *polyBU) shearBU(u int64) {
	if u == 0 {
		return
	}
	p := &w.p
	f, t, m, q := w.tmp[0].SetInt64(u), &w.tmp[1], &w.tmp[2], &w.tmp[3]
	p[1].Add(p[1], t.Mul(p[2], f))
	t.Mul(p[5], f)
	m.Lsh(p[4], 1).Add(m, t)
	p[4].Add(p[4], t)
	p[3].Add(p[3], t.Mul(m, f))
	if w.degree < 3 {
		return
	}

	// The pure cubic entry takes u times the sum of the
	// original, once-updated and twice-updated entries at j=1.
	C, E, F := p[7], p[8], p[9]
	m.Mul(E, f).Add(m, C)
	E.Add(E, t.Mul(F, f))
	q.Add(C, m)
	C.Add(m, t.Mul(E, f))
	q.Add(q, C)
	p[6].Add(p[6], t.Mul(q, f))
	if w.degree == 4 {
		G, H, I, J := p[11], p[12], p[13], p[14]
		t.Mul(I, f)
		m.Lsh(H, 1).Add(m, H).Add(m, t) // 3H + uI
		I.Add(I, q.Mul(J, f))
		t.Add(t, q.Mul(I, f)) // 2uI + u²J in the original entries
		H.Add(H, t)
		q.Add(m, t).Mul(q, f) // change in G
		t.Lsh(G, 2).Add(t, q)
		G.Add(G, q)
		t.Add(t, q.Mul(m, f))
		p[10].Add(p[10], q.Mul(t, f))
	}
}

// Substitute y = top + z in each column of fixed x degree. The pure
// x terms give the edge charge. Keep the other Taylor coefficients
// only when a strip correction is needed. Share products within each column.
func (w *polyBU) shiftBU(top *big.Int, carry bool) {
	if top.Sign() == 0 {
		return
	}
	p := &w.p
	k, m, q, s, r, six := &w.tmp[0], &w.tmp[1], &w.tmp[2], &w.tmp[3], &w.tmp[4], w.tmp[5].SetInt64(6)
	if w.degree < 3 {
		k.Mul(top, p[5])
		m.Add(p[2], k)
		p[0].Add(p[0], q.Mul(m, top))
		if carry {
			p[2].Add(p[2], k.Lsh(k, 1))
		}
		s.Mul(top, p[4])
		p[1].Add(p[1], s.Lsh(s, 1))
		return
	}

	// y column A*y + D*y² + 2F*y³ + J*y⁴ at x=0.
	k.Mul(top, p[14])
	m.Add(p[9], k)
	q.Add(p[9], m)
	q.Mul(q, top).Add(q, p[5])
	q.Mul(q, top)
	s.Add(p[2], q)
	p[0].Add(p[0], s.Mul(s, top))
	if carry {
		p[9].Add(m, k)
		r.Mul(top, m)
		s.Mul(top, r).Add(s, q)
		p[2].Add(p[2], s.Lsh(s, 1))
		p[5].Add(p[5], r.Mul(r, six))
	}

	// Coefficient of x contains 2B*y + 6E*y² + 4I*y³.
	k.Mul(top, p[13])
	m.Add(p[8], k)
	q.Lsh(m, 1).Add(q, p[8])
	q.Mul(q, top).Add(q, p[4])
	s.Mul(top, q)
	p[1].Add(p[1], s.Lsh(s, 1))
	if carry {
		p[8].Add(m, k)
		s.Mul(m, top)
		p[4].Add(p[4], s.Mul(s, six))
	}

	// x² column 6C*y + 6H*y². The x³ row has weight two.
	k.Mul(top, p[12])
	q.Add(p[7], k)
	s.Mul(top, q)
	p[3].Add(p[3], s.Mul(s, six))
	if carry {
		p[7].Add(p[7], k.Lsh(k, 1))
	}
	s.Mul(top, p[11])
	p[6].Add(p[6], s.Lsh(s, 1))
}

// Accumulate 30 times the sum of the pure x terms. With m=n-1,
// the fourth power contributes n*m*(2n-1)*(3*n*m-1), the cubic
// contributes 15*n²*m² including its basis factor. Only linear factors
// are formed in int64. All products of lengths are multiprecision.
func (w *polyBU) edgeBU(sum *big.Int, n int64) {
	p := &w.p
	a, b, s := &w.tmp[0], &w.tmp[1], &w.tmp[2]
	t := 2*n - 1
	if w.degree < 3 {
		a.Mul(p[3], s.SetInt64(5*t))
	} else {
		b.Mul(p[10], s.SetInt64(t))
		a.Mul(p[6], s.SetInt64(5)).Add(a, b)
		a.Mul(a, s.SetInt64(3*n))
		a.Mul(a, s.SetInt64(n-1)).Sub(a, b)
		a.Add(a, b.Mul(p[3], s.SetInt64(5*t)))
	}
	a.Add(a, b.Mul(p[1], s.SetInt64(15)))
	a.Mul(a, s.SetInt64(n-1))
	a.Add(a, b.Mul(p[0], s.SetInt64(30)))
	sum.Add(sum, a.Mul(a, s.SetInt64(n)))
}

// The next polynomial in (j,L) sums Q(x,j+1)-Q(x,j) for 0<=x<L,
// where Q measures displacement from the edge toward the true line.
// A,B,D,C,E,F,G,H,I,J label the entries involving y in storage order.
func (w *polyBU) stripBU(rising bool) {
	p := &w.p
	for _, i := range [...]int{0, 1, 3, 6, 10} {
		p[i].SetInt64(0)
	}
	if w.degree < 3 {
		if rising {
			p[2].Neg(p[2])
			p[4].Neg(p[4])
		}
		p[2].Add(p[2], p[5]).Sub(p[2], p[4])
		p[4], p[5] = p[5], p[4]
		return
	}
	if rising {
		// Moving down from the upper edge substitutes -j for z.
		for _, i := range [...]int{2, 4, 7, 9, 11, 13} {
			p[i].Neg(p[i])
		}
	}
	A, B, D, C, E, F := p[2], p[4], p[5], p[7], p[8], p[9]
	G, H, I, J := p[11], p[12], p[13], p[14]

	// Forward difference in j, in rows
	// A + 2B*x + 6C*x² + 4G*x³
	// + (2D + 12E*x + 12H*x²)*j + (6F + 12I*x)*j² + 4J*j³.
	A.Add(A, D).Add(A, F).Add(A, F).Add(A, J)
	B.Add(B, E).Add(B, E).Add(B, E).Add(B, I).Add(B, I)
	C.Add(C, H)
	D.Add(D, F).Add(D, F).Add(D, F).Add(D, J).Add(D, J)
	E.Add(E, I)
	F.Add(F, J)

	// Prefix sums of 1, 2x, 6x², 4x³ are L, L(L-1),
	// L(L-1)(2L-1), L²(L-1)². Collect terms and rotate pointers.
	A.Sub(A, B).Add(A, C)
	B.Add(B, G).Sub(B, C).Sub(B, C).Sub(B, C)
	D.Add(D, H).Sub(D, E).Sub(D, E).Sub(D, E)
	C.Sub(C, G)
	E.Sub(E, H)
	F.Sub(F, I)
	p[4], p[5], p[7], p[9] = D, B, F, C
	p[11], p[12], p[13], p[14] = J, I, H, G
}

// If the only y term is a constant multiple of y, keep twice the sum
// of residuals in two words. Each normalized residual is between 0 and x,
// so the total is at most n*(n-1). Only the initial affine part can
// have an arbitrarily large offset.
func (w *polyBU) floorsBU(n, a int64, b *big.Int, d int64) *big.Int {
	u, s := a/d, a%d
	if s < 0 {
		u--
		s += d
	}
	v, r, t := &w.tmp[0], &w.tmp[1], &w.tmp[2]
	v.DivMod(b, t.SetInt64(d), r)
	N, A, B, D := uint64(n), uint64(s), r.Uint64(), uint64(d)
	var hi, lo uint64
	for A != 0 {
		x, y := bits.Mul64(A, N)
		y, k := bits.Add64(y, B, 0)
		h, m := bits.Div64(x+k, y, D)
		if h == 0 {
			break
		}
		// Counting by level gives floor((D*j+m)/A) for j<h.
		// Remove both quotients. Since h-1 < A*N/D, the
		// multiplier of h is below N+2*D and fits in a word.
		x, y = bits.Mul64(h, (h-1)*(D/A)+2*(m/A))
		lo, k = bits.Add64(lo, y, 0)
		hi += x + k
		N, A, B, D = h, D%A, m%A, A
	}
	t.SetInt64(u).Mul(t, r.SetInt64(n-1))
	v.Lsh(v, 1).Add(v, t).Mul(v, r.SetInt64(n))
	t.SetUint64(hi).Lsh(t, 64).Add(t, r.SetUint64(lo))
	return v.Add(v, t).Rsh(v, 1)
}

// Use the last residual level h as the edge. At x, a residual level z
// needs h-z corrections. Summing the first h-z forward differences
// telescopes to the exact change from the edge. Reverse order lets
// every strip use the same difference formula, even with a huge offset.
func fourthBU(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	sum := new(big.Int)
	if n == 0 {
		return sum
	}
	var v, den, rem big.Int
	if n <= 2 {
		v.Div(b, den.SetInt64(d))
		for _, i := range [...]int{14, 9, 5, 2, 0} {
			sum.Mul(sum, &v).Add(sum, c[i])
		}
		if n == 2 {
			// At x=1 every power of x has the same value.
			v.Add(b, rem.SetInt64(a)).Div(&v, &den)
			var last big.Int
			for j := 4; j >= 0; j-- {
				last.Mul(&last, &v)
				for k := j; k <= 4; k++ {
					last.Add(&last, c[k*(k+1)/2+j])
				}
			}
			sum.Add(sum, &last)
		}
		return sum
	}
	var w polyBU
	var cells [15]big.Int
	mask := 0
	for i, factor := range [...]int64{12, 12, 12, 12, 6, 12, 6, 2, 2, 6, 12, 3, 2, 3, 12} {
		w.p[i] = &cells[i]
		if c[i].Sign() != 0 {
			cells[i].Mul(c[i], den.SetInt64(factor))
			mask |= 1 << i
		}
	}
	switch {
	case mask >= 1<<10:
		w.degree = 4
	case mask >= 1<<6:
		w.degree = 3
	default:
		w.degree = 2
	}
	const pureBU = 1<<0 | 1<<1 | 1<<3 | 1<<6 | 1<<10
	if mask&^(pureBU|1<<2) == 0 {
		if mask&pureBU != 0 {
			w.edgeBU(sum, n)
			sum.Quo(sum, den.SetInt64(360))
		}
		if c[2].Sign() != 0 {
			sum.Add(sum, den.Mul(c[2], w.floorsBU(n, a, b, d)))
		}
		return sum
	}

	v.DivMod(b, den.SetInt64(d), &rem)
	r := rem.Int64()
	for {
		// y = u*x + v +/- floor((s*x+r)/d). The nearest integer
		// shear makes 0<=s<=d/2, including for a negative slope.
		u, s := a/d, a%d
		if s < 0 {
			u--
			s += d
		}
		rising := 2*s <= d
		if !rising {
			u++
			s = d - s
			r = d - 1 - r
		}
		// The numerator needs up to 100 bits. Its quotient h<n
		// guarantees that the high word is strictly smaller than d.
		hi, lo := bits.Mul64(uint64(s), uint64(n-1))
		lo, carry := bits.Add64(lo, uint64(r), 0)
		h64, w64 := bits.Div64(hi+carry, lo, uint64(d))
		h, rest := int64(h64), int64(w64)
		if h != 0 {
			if rising {
				v.Add(&v, den.SetInt64(h))
			} else {
				v.Sub(&v, den.SetInt64(h))
			}
		}
		w.shearBU(u)
		w.shiftBU(&v, h != 0)
		w.edgeBU(sum, n)
		if h == 0 {
			break
		}

		// Strip j corrects exactly those x with s*x+r < d*(h-j).
		// Its length L=floor((s*n-1-rest-d*j)/s). Split off
		// the quotient before multiplying s*n, which may not fit.
		w.stripBU(rising)
		v.SetInt64(n - 1 - rest/s)
		if h == 1 {
			// One remaining level only needs the column at j=0.
			q := w.tmp[0].Mul(w.p[14], &v)
			q.Add(q, w.p[9]).Add(q, w.p[9])
			q.Mul(q, &v).Add(q, w.p[5])
			q.Mul(q, &v).Add(q, w.p[2])
			q.Mul(q, &v)
			sum.Add(sum, q.Mul(q, den.SetInt64(30)))
			break
		}
		r = s - 1 - rest%s
		n, a, d = h, -d, s
	}
	// The basis stores 12*P and each edge carries a factor of 30.
	return sum.Quo(sum, den.SetInt64(360))
}
