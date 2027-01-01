package main

import (
	"math/big"
	"math/bits"
)

// The pure x terms are summed separately. The ten remaining entries,
// in increasing total degree and then increasing y degree, represent
//
//	y(A + 2Bx + 3Cx² + 4Dx³) + y²(E + 3Fx + 6Gx²) + y³(H + 4Ix) + y⁴J.
//
// They start at twelve times the requested scale. The displayed binomial
// factors turn a shear into Pascal additions and keep all differences exact.
type polyBP struct {
	p      [10]big.Int // A B E C F H D G I J
	degree int
	s      [5]big.Int // sums of 1, x, ..., x⁴
	tmp    [13]big.Int
}

// fourthBP sums P(x, floor((a*x+b)/d)) for 0 <= x < n. If the residual
// height at x is t and its maximum is h, start at the value at h and subtract
// the forward differences at levels t through h-1. Summing by level turns
// each correction into a cubic prefix sum and hence another quartic problem.
func fourthBP(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	if n <= 3 {
		return shortBP(n, a, b, d, c)
	}

	var w polyBP
	out := new(big.Int)
	pure := [...]int{0, 1, 3, 6, 10}
	factors := [...]int64{12, 6, 12, 4, 4, 12, 3, 2, 3, 12}
	degree := 0
	for k, j := range pure {
		if c[j].Sign() != 0 {
			degree = k
		}
		// The k terms following x^k occupy p[j-k:j].
		for i := j - k; i < j; i++ {
			if x := c[i+k+1]; x.Sign() != 0 {
				w.p[i].Mul(x, big.NewInt(factors[i]))
				w.degree = k
			}
		}
	}
	w.sumsBP(n, max(degree, w.degree))
	for k, j := range pure {
		if c[j].Sign() != 0 {
			out.Add(out, w.tmp[0].Mul(&w.s[k], c[j]))
		}
	}
	if w.degree == 0 {
		return out
	}

	scale := big.NewInt(12)
	out.Mul(out, scale)
	var v, rem, top big.Int
	v.DivMod(b, big.NewInt(d), &rem)
	offset := rem.Int64()
	for {
		// The ordinate is u*x + v + floor((r*x+offset)/d).
		u, r := a/d, a%d
		if r < 0 {
			u--
			r += d
		}
		if r+r > d {
			// Negate the integer ordinate exactly, flipping the odd powers
			// too. Every continuing step now at least halves d.
			u, r, offset = -u-1, d-r, d-1-offset
			v.Neg(&v)
			for _, i := range [...]int{0, 1, 3, 5, 6, 8} {
				w.p[i].Neg(&w.p[i])
			}
		}
		// The numerator fits in 100 bits. The quotient is at most n-1.
		hi, lo := bits.Mul64(uint64(r), uint64(n-1))
		lo, carry := bits.Add64(lo, uint64(offset), 0)
		var height uint64
		if hi+carry == 0 {
			height = lo / uint64(d)
		} else {
			height, _ = bits.Div64(hi+carry, lo, uint64(d))
		}
		h := int64(height)
		top.Add(&v, big.NewInt(h))
		w.edgeBP(out, u, &top)
		if h == 0 {
			break
		}

		// The level z+1 starts at L=floor((d*z+base)/r). Subtract
		// the forward difference at v+z over x < L for 0 <= z < h.
		base := d - offset + r - 1
		if w.degree == 1 {
			w.p[0].Neg(&w.p[0])
		} else if w.degree == 2 {
			// A + 2Bx + (2v+2z+1)E is the entire difference here.
			A, B, E := &w.p[0], &w.p[1], &w.p[2]
			t := &w.tmp[0]
			t.Lsh(&v, 1).Add(t, big.NewInt(1)).Mul(t, E)
			A.Sub(B, A).Sub(A, t)
			t.Set(B)
			B.Neg(E)
			E.Neg(t)
		} else if w.changeBP(out, &v, h, base, d, r) {
			break
		}
		n, a, d = h, d, r
		v.SetInt64(base / d)
		offset = base % d
		w.sumsBP(n, w.degree)
	}
	return out.Quo(out, scale)
}

// For x in {0,1,2}, evaluate each coefficient of y by additions and shifts.
func shortBP(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	out := new(big.Int)
	var y, value, column big.Int
	for x := int64(0); x < n; x++ {
		y.Add(b, big.NewInt(x*a)).Div(&y, big.NewInt(d))
		value.Set(c[14])
		for j := 3; j >= 0; j-- {
			q := c[j*(j+1)/2+j]
			if x != 0 {
				column.Set(c[10+j])
				for k := 3; k >= j; k-- {
					if x == 2 {
						column.Lsh(&column, 1)
					}
					column.Add(&column, c[k*(k+1)/2+j])
				}
				q = &column
			}
			value.Mul(&value, &y).Add(&value, q)
		}
		out.Add(out, &value)
	}
	return out
}

func (w *polyBP) sumsBP(n int64, degree int) {
	s := &w.s
	s[0].SetInt64(n)
	if degree == 0 {
		return
	}
	if n <= 1<<21 {
		// The square-sum numerator is less than n^3 <= 2^63.
		t := n * (n - 1) / 2
		s[1].SetInt64(t)
		if degree == 1 {
			return
		}
		q := t * (2*n - 1) / 3
		s[2].SetInt64(q)
		if degree == 2 {
			return
		}
		if n <= 4096 {
			// The fourth-power numerator is less than n^5 <= 2^60.
			s[3].SetInt64(t * t)
			s[4].SetInt64(q * (6*t - 1) / 5)
			return
		}
	} else {
		s[1].Mul(&s[0], big.NewInt(n-1)).Rsh(&s[1], 1)
		if degree == 1 {
			return
		}
		s[2].Mul(&s[1], big.NewInt(2*n-1)).Quo(&s[2], big.NewInt(3))
	}
	if degree >= 3 {
		s[3].Mul(&s[1], &s[1])
	}
	if degree == 4 {
		t := &w.tmp[0]
		t.Mul(&s[1], big.NewInt(6)).Sub(t, big.NewInt(1))
		s[4].Mul(&s[2], t).Quo(&s[4], big.NewInt(5))
	}
}

// Substitute y + u*x in place. Within each degree k the sum of the k
// successive leftmost entries times u gives the new pure x^k coefficient.
// Then add the rest of the polynomial at the constant top ordinate.
func (w *polyBP) edgeBP(out *big.Int, u int64, top *big.Int) {
	p, s := &w.p, &w.s
	sum, col, t := &w.tmp[0], &w.tmp[1], &w.tmp[2]
	if w.degree == 1 {
		sum.Mul(top, &s[0])
		if u != 0 {
			sum.Add(sum, t.Mul(&s[1], big.NewInt(u)))
		}
		out.Add(out, t.Mul(sum, &p[0]))
		return
	}
	if u != 0 {
		slope := big.NewInt(u)
		sum.SetInt64(0)
		start := 0
		for k := 1; k <= w.degree; k++ {
			col.Set(&p[start])
			for end := start + k - 1; end > start; end-- {
				for i := start; i < end; i++ {
					if p[i+1].Sign() != 0 {
						p[i].Add(&p[i], t.Mul(slope, &p[i+1]))
					}
				}
				col.Add(col, &p[start])
			}
			sum.Add(sum, t.Mul(&s[k], col))
			start += k
		}
		out.Add(out, t.Mul(sum, slope))
	}
	if top.Sign() == 0 {
		return
	}
	if w.degree == 2 {
		sum.Mul(top, &p[2]).Add(sum, &p[0]).Mul(sum, &s[0])
		col.Mul(&p[1], &s[1]).Lsh(col, 1)
		sum.Add(sum, col)
		out.Add(out, t.Mul(sum, top))
		return
	}
	// Factor out one top, then use Horner's rule in every x column.
	col.Mul(top, &p[9]).Add(col, &p[5])
	col.Mul(col, top).Add(col, &p[2])
	col.Mul(col, top).Add(col, &p[0])
	sum.Mul(col, &s[0])
	col.Mul(top, &p[8]).Lsh(col, 2).Add(col, t.Mul(&p[4], big.NewInt(3)))
	col.Mul(col, top).Add(col, t.Lsh(&p[1], 1))
	sum.Add(sum, t.Mul(&s[1], col))
	col.Mul(top, &p[7]).Lsh(col, 1).Add(col, &p[3])
	col.Mul(col, big.NewInt(3))
	sum.Add(sum, t.Mul(&s[2], col))
	if w.degree == 4 {
		t.Mul(&s[3], &p[6]).Lsh(t, 2)
		sum.Add(sum, t)
	}
	out.Add(out, t.Mul(sum, top))
}

// Expand the forward difference at v+z after the shear. Its x coefficients
// are K+Mz+3Vz²+4Jz³, L+6Uz+12Iz², 3(T+4Gz), 4D. For one or two levels
// integrate directly. Otherwise return the signed correction as a new
// polynomial in z and the prefix length, with the two axes exchanged.
func (w *polyBP) changeBP(out, v *big.Int, h, base, d, r int64) bool {
	p, b := &w.p, &w.tmp
	A, B, E, C, F, H := &p[0], &p[1], &p[2], &p[3], &p[4], &p[5]
	D, G, I, J := &p[6], &p[7], &p[8], &p[9]
	K, L, T, M, U, V := &b[0], &b[1], &b[2], &b[3], &b[4], &b[5]
	odd, prod, three := &b[6], &b[7], &b[8]
	twice, triple, four, t := &b[9], &b[10], &b[11], &b[12]

	if v.BitLen() <= 29 {
		// Later intercepts are usually small. Even 12*x*(x+1)+4
		// is below 2^62 throughout this interval.
		x := v.Int64()
		o, q := 2*x+1, x*(x+1)
		odd.SetInt64(o)
		prod.SetInt64(2*q + 1)
		three.SetInt64(3*q + 1)
		twice.SetInt64(2 * o)
		triple.SetInt64(3 * o)
		four.SetInt64(12*q + 4)
	} else {
		one := big.NewInt(1)
		odd.Lsh(v, 1).Add(odd, one)
		prod.Add(v, one).Mul(prod, v)
		three.Mul(prod, big.NewInt(3)).Add(three, one)
		prod.Lsh(prod, 1).Add(prod, one)
		twice.Lsh(odd, 1)
		triple.Add(twice, odd)
		four.Lsh(three, 2)
	}

	K.Mul(prod, J).Add(K, E).Mul(K, odd).Add(K, A)
	K.Add(K, t.Mul(three, H))
	L.Lsh(B, 1).Add(L, t.Mul(triple, F))
	L.Add(L, t.Mul(four, I))
	T.Mul(twice, G).Add(T, C)
	if h == 1 {
		w.prefixBP(out, base/r)
		return true
	}
	M.Lsh(E, 1).Add(M, t.Mul(triple, H))
	M.Add(M, t.Mul(four, J))
	U.Mul(twice, I).Add(U, F)
	V.Mul(twice, J).Add(V, H)
	if h == 2 {
		w.prefixBP(out, base/r)
		K.Add(K, M).Add(K, t.Mul(V, big.NewInt(3)))
		K.Add(K, t.Lsh(J, 2))
		L.Add(L, t.Mul(U, big.NewInt(6)))
		L.Add(L, t.Mul(I, big.NewInt(12)))
		T.Add(T, t.Lsh(G, 2))
		w.prefixBP(out, (base+d)/r)
		return true
	}

	// C, F and H start even and both transformations preserve parity.
	// Consequently both of these divisions by two are exact.
	first := odd.Sub(L, T).Rsh(odd, 1)
	second := prod.Mul(U, big.NewInt(3)).Sub(prod, M).Rsh(prod, 1)
	A.Sub(first, K)
	B.Sub(second, G)
	C.Lsh(I, 1).Sub(C, V)
	E.Sub(T, first).Sub(E, D)
	F.Lsh(G, 1).Sub(F, U)
	H.Lsh(D, 1).Sub(H, T)
	t.Set(D)
	D.Neg(J)
	J.Neg(t)
	t.Set(G)
	G.Neg(I)
	I.Neg(t)
	return false
}

// Subtract the sum of K + L*x + 3*T*x² + 4*D*x³ for 0 <= x < width.
func (w *polyBP) prefixBP(out *big.Int, width int64) {
	b := &w.tmp
	pairs, col, t := &b[6], &b[7], &b[8]
	m := big.NewInt(width)
	pairs.Mul(m, big.NewInt(width-1)).Rsh(pairs, 1)
	col.Lsh(pairs, 2).Mul(col, &w.p[6])
	col.Add(col, t.Mul(&b[2], big.NewInt(2*width-1))).Add(col, &b[1])
	out.Sub(out, t.Mul(col, pairs))
	out.Sub(out, t.Mul(m, &b[0]))
}
