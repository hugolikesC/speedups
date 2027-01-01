package main

import (
	"math/big"
	"math/bits"
)

// Keep the product separate from its operands. Each call owns all the
// registers, including the scratch space shared by multiply-adds.
type scratchR struct {
	product, small big.Int
}

func (s *scratchR) addR(dst, a, b *big.Int) {
	if a.Sign() == 0 || b.Sign() == 0 {
		return
	}
	dst.Add(dst, s.product.Mul(a, b))
}

func (s *scratchR) timesR(dst, a *big.Int, k int64) {
	s.addR(dst, a, s.small.SetInt64(k))
}

// With 0 <= a,b < d, a*x+b can exceed int64. Its quotient by d is
// at most x <= 10^15, so the high word is strictly below d.
func crossingR(x, a, b, d int64) (int64, int64) {
	hi, lo := bits.Mul64(uint64(a), uint64(x))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	q, r := bits.Div64(hi+carry, lo, uint64(d))
	return int64(q), int64(r)
}

// fourthR sums the pure powers of x once. In the remaining polynomial
// use a factor of 12 and the following integral coefficient basis:
//
//	y (A + 2Bx + 6Cx² + 4Dx³) + y² (E + 6Fx + 6Gx²)
//	  + y³ (2H + 4Ix) + Jy⁴.
//
// Both integer shears and summation of the forward difference over a
// prefix preserve this basis. No growing common denominator is needed.
func fourthR(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	total := new(big.Int)
	if n == 0 {
		return total
	}
	var op scratchR
	k, v, residue := new(big.Int), new(big.Int), new(big.Int)
	v.DivMod(b, k.SetInt64(d), residue)
	rem := residue.Int64()
	if n <= 2 {
		// At x=0 only pure y terms survive. At x=1 the coefficients
		// for each power of y add directly, with no shear or scaling.
		total.Set(c[14])
		for _, j := range [...]int{9, 5, 2, 0} {
			total.Mul(total, v)
			total.Add(total, c[j])
		}
		if n == 2 {
			v.Add(b, k.SetInt64(a))
			v.Div(v, k.SetInt64(d))
			z := new(big.Int).Set(c[14])
			for _, row := range [...][]int{{9, 13}, {5, 8, 12}, {2, 4, 7, 11}, {0, 1, 3, 6, 10}} {
				z.Mul(z, v)
				for _, j := range row {
					z.Add(z, c[j])
				}
			}
			total.Add(total, z)
		}
		return total
	}

	var regs [10]big.Int
	scale := [...]int64{12, 6, 2, 3, 12, 2, 2, 6, 3, 12}
	nonlinear := false
	for i, j := range [...]int{2, 4, 7, 11, 5, 8, 12, 9, 13, 14} {
		if c[j].Sign() != 0 {
			regs[i].Mul(c[j], k.SetInt64(scale[i]))
			if i != 0 {
				nonlinear = true
			}
		}
	}
	A, B, C, D := &regs[0], &regs[1], &regs[2], &regs[3]
	E, F, G := &regs[4], &regs[5], &regs[6]
	H, I, J := &regs[7], &regs[8], &regs[9]

	N, W, T, S, Q := new(big.Int), new(big.Int), new(big.Int), new(big.Int), new(big.Int)
	odd, U, r := new(big.Int), new(big.Int), new(big.Int)
	acc, z, t := new(big.Int), new(big.Int), new(big.Int)
	w, triple, f := new(big.Int), new(big.Int), new(big.Int)
	one := big.NewInt(1)
	first := true
	for {
		// Use the nearest integer slope, reflecting odd y powers by
		// -floor(p/d) = floor((d-1-p)/d). In the reflected basis the
		// new residual is again nondecreasing, with slope at most 1/2.
		u := a / d
		a %= d
		if a < 0 {
			a += d
			u--
		}
		if 2*a > d || (2*a == d && u == -1) {
			a, rem, u = d-a, d-1-rem, -1-u
			v.Neg(v)
			A.Neg(A)
			B.Neg(B)
			C.Neg(C)
			D.Neg(D)
			H.Neg(H)
			I.Neg(I)
		}
		// T, S, T² and Q are the first four power sums on [0,n).
		N.SetInt64(n)
		odd.SetInt64(2*n - 1)
		W.Mul(N, k.SetInt64(n-1))
		T.Rsh(W, 1)
		if (u != 0 && nonlinear) || (first && (c[3].Sign() != 0 || c[10].Sign() != 0)) {
			S.Mul(T, odd)
			S.Quo(S, k.SetInt64(3))
			if (u != 0 && nonlinear) || c[10].Sign() != 0 {
				t.Mul(W, k.SetInt64(3))
				t.Sub(t, one)
				Q.Mul(S, t)
				Q.Quo(Q, k.SetInt64(5))
			}
		}
		if first {
			total.Mul(c[0], N)
			op.addR(total, c[1], T)
			op.addR(total, c[3], S)
			if c[6].Sign() != 0 {
				op.addR(total, c[6], t.Mul(T, T))
			}
			op.addR(total, c[10], Q)
			if !nonlinear && A.Sign() == 0 {
				return total
			}
			total.Mul(total, k.SetInt64(12))
			first = false
		}

		// For P(x)+c*y, just count complete levels in reverse order.
		// Write a*n+rem = q*d+r. Level q-j has width
		// floor((d*j+r)/a), j=0..q-1. Remove the integral terms
		// after each swap, leaving the ordinary Euclidean recurrence.
		if !nonlinear {
			acc.Mul(v, N)
			op.timesR(acc, T, u)
			for a != 0 {
				n, rem = crossingR(n, a, rem, d)
				if n == 0 {
					break
				}
				N.SetInt64(n)
				T.Mul(N, k.SetInt64(n-1))
				T.Rsh(T, 1)
				op.timesR(acc, T, d/a)
				op.timesR(acc, N, rem/a)
				rem, a, d = rem%a, d%a, a
			}
			op.addR(total, A, acc)
			break
		}
		h, _ := crossingR(n-1, a, rem, d)

		// Substitute y=u*x+z by adjacent additions within each degree.
		// Sum the pure x terms as they leave the triangular update.
		if u != 0 {
			U.SetInt64(u)
			z.Set(C)
			op.addR(C, U, F)
			z.Add(z, C)
			op.addR(F, U, H)
			op.addR(C, U, F)
			z.Add(z, C)
			t.Mul(W, z)
			t.Add(t, A)
			acc.Mul(T, t)
			z.Set(B)
			op.addR(B, U, E)
			z.Add(z, B)
			op.addR(acc, S, z)
			z.Set(D)
			op.addR(D, U, G)
			z.Add(z, D)
			op.addR(G, U, I)
			op.addR(D, U, G)
			z.Add(z, D)
			op.addR(I, U, J)
			op.addR(G, U, I)
			op.addR(D, U, G)
			z.Add(z, D)
			op.addR(acc, Q, z)
			op.addR(total, U, acc)
		}

		// Charge the whole width at z = v+h before subtracting the
		// missing prefixes of the h steps between v and v+h.
		r.Add(v, k.SetInt64(h))
		if r.Sign() != 0 {
			z.Mul(r, J)
			z.Add(z, H)
			z.Add(z, H)
			t.Mul(r, z)
			t.Add(t, E)
			z.Mul(r, t)
			z.Add(z, A)
			acc.Mul(N, z)
			z.Mul(r, I)
			z.Lsh(z, 1)
			op.timesR(z, F, 3)
			t.Mul(r, z)
			t.Add(t, B)
			z.Mul(r, G)
			z.Add(z, C)
			op.addR(t, odd, z)
			op.addR(t, W, D)
			op.addR(acc, W, t)
			op.addR(total, r, acc)
		}
		if h == 0 {
			break
		}

		// Replace six registers by finite differences. At step j the
		// increment from v+j to v+j+1 is
		// A+2Bx+6Cx²+4Dx³ + 2j(E+6Fx+6Gx²) + 6j²(H+2Ix) + 4j³J.
		// After the first reduction the offset is usually small.
		// Below 2^30 in magnitude even 6*v*(v+1)+2 fits int64.
		if v.BitLen() <= 30 {
			m := v.Int64()
			p := m * (m + 1)
			w.SetInt64(2*m + 1)
			triple.SetInt64(6*m + 3)
			z.SetInt64(2*p + 1)
			f.SetInt64(6*p + 2)
		} else {
			w.Lsh(v, 1)
			w.Add(w, one)
			triple.Mul(w, k.SetInt64(3))
			t.Add(v, one)
			z.Mul(v, t)
			z.Lsh(z, 1)
			z.Add(z, one)
			f.Mul(z, k.SetInt64(3))
			f.Sub(f, one)
		}
		t.Mul(z, J)
		t.Add(t, E)
		op.addR(A, w, t)
		op.addR(A, f, H)
		op.addR(B, triple, F)
		op.addR(B, f, I)
		op.addR(C, w, G)
		op.addR(E, triple, H)
		op.addR(E, f, J)
		op.addR(F, w, I)
		op.addR(H, w, J)

		// Missing columns have x < L = floor((d*j+offset)/a).
		// Here a>0 and offset <= d+a-1. With at most two strips,
		// evaluate their cubic prefix sums directly and finish.
		offset := d - rem + a - 1
		if h <= 2 {
			for j := int64(0); j < h; j++ {
				if j == 1 {
					op.timesR(A, E, 2)
					op.timesR(A, H, 6)
					op.timesR(A, J, 4)
					op.timesR(B, F, 6)
					op.timesR(B, I, 6)
					op.timesR(C, G, 2)
				}
				m := (d*j + offset) / a
				N.SetInt64(m)
				t.SetInt64(m - 1)
				W.Mul(N, t)
				z.Mul(W, D)
				z.Add(z, B)
				op.timesR(z, C, 2*m-1)
				acc.Mul(t, z)
				acc.Add(acc, A)
				total.Sub(total, z.Mul(N, acc))
			}
			break
		}

		// Expand the negative prefix as a polynomial in (j,L).
		// Swap pointers to registers, never the contents of big.Int.
		A.Sub(B, A)
		A.Sub(A, C)
		z.Mul(C, k.SetInt64(3))
		z.Sub(z, B)
		z.Sub(z, D)
		B.Mul(F, k.SetInt64(3))
		B.Sub(B, E)
		B.Sub(B, G)
		E.Set(z)
		F.Sub(G, F)
		t.Sub(I, H)
		H.Sub(D, C)
		C.Set(t)
		D.Neg(D)
		J.Neg(J)
		D, J = J, D
		G.Neg(G)
		I.Neg(I)
		G, I = I, G

		// The denominator shrinks by at least half, independent of n.
		n, a, d = h, d, a
		v.SetInt64(offset / d)
		rem = offset % d
	}
	return total.Quo(total, k.SetInt64(12))
}
