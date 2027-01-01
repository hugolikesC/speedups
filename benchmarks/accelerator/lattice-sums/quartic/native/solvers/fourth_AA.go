package main

import (
	"math/big"
	"math/bits"
)

// The triangular row of degree k represents
// sum_j binomial(k,j) p[k,j] x^(k-j) y^j. Scale the whole polynomial
// by 12 so these coefficients and all later strip sums are integral.
// Each pointer owns a distinct cell. Only the pointers change places.
type rowAA [15]*big.Int

func smallAA(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	// At x=0 or 1 the coefficient of each y power needs only additions.
	ans := new(big.Int)
	var y, value, temp big.Int
	for x := int64(0); x < n; x++ {
		y.Add(b, temp.SetInt64(x*a))
		y.Div(&y, big.NewInt(d))
		value.SetInt64(0)
		for j := 4; j >= 0; j-- {
			temp.Mul(&value, &y)
			value.Add(&temp, c[j*(j+3)/2])
			if x != 0 {
				for k := j + 1; k <= 4; k++ {
					value.Add(&value, c[k*(k+1)/2+j])
				}
			}
		}
		ans.Add(ans, &value)
	}
	return ans
}

// The product may need 100 bits. The quotient is at most n-1 because
// 0 <= r,p < d, so the high word is strictly smaller than d.
func heightAA(n, r, p, d int64) int64 {
	hi, lo := bits.Mul64(uint64(n-1), uint64(r))
	lo, carry := bits.Add64(lo, uint64(p), 0)
	h, _ := bits.Div64(hi+carry, lo, uint64(d))
	return int64(h)
}

func momentsAA(n int64, degree int, s *[5]big.Int, tmp *big.Int) {
	s[0].SetInt64(n)
	if degree == 0 {
		return
	}
	s[1].Mul(&s[0], tmp.SetInt64(n-1))
	s[1].Rsh(&s[1], 1)
	if degree == 1 {
		return
	}
	s[2].Mul(&s[1], tmp.SetInt64(2*n-1))
	s[2].Quo(&s[2], big.NewInt(3))
	if degree >= 3 {
		s[3].Mul(&s[1], &s[1])
	}
	if degree == 4 {
		tmp.Mul(&s[1], big.NewInt(6))
		tmp.Sub(tmp, big.NewInt(1))
		s[4].Mul(&s[2], tmp)
		s[4].Quo(&s[4], big.NewInt(5))
	}
}

// When the initial residual never changes, y=u*x+v throughout. Use
// Horner in y with polynomial coefficients in x, without any scaling.
func straightAA(ans *big.Int, degree int, u int64, v *big.Int, c [15]*big.Int, sums *[5]big.Int) {
	var poly [5]big.Int
	var temp big.Int
	slope := big.NewInt(u)
	for j := degree; j >= 0; j-- {
		// Descending order leaves the previous x^(i-1) coefficient intact.
		for i := degree - j; i >= 0; i-- {
			q := &poly[i]
			cell := c[(i+j)*(i+j+1)/2+j]
			if q.Sign() == 0 || v.Sign() == 0 {
				q.Set(cell)
			} else {
				q.Add(cell, temp.Mul(v, q))
			}
			if i > 0 && u != 0 && poly[i-1].Sign() != 0 {
				q.Add(q, temp.Mul(slope, &poly[i-1]))
			}
		}
	}
	for i := 0; i <= degree; i++ {
		ans.Add(ans, temp.Mul(&poly[i], &sums[i]))
	}
}

// Substitution y = u*x + z is repeated adjacent addition in a binomial
// row. After each pass its last updated entry has its final value.
func shearAA(p *rowAA, degree int, u int64, tmp *big.Int) {
	factor := big.NewInt(u)
	for k := 1; k <= degree; k++ {
		base := k * (k + 1) / 2
		for end := base + k; end > base; end-- {
			for j := base; j < end; j++ {
				if p[j+1].Sign() == 0 {
					continue
				}
				switch u {
				case 1:
					p[j].Add(p[j], p[j+1])
				case -1:
					p[j].Sub(p[j], p[j+1])
				default:
					p[j].Add(p[j], tmp.Mul(factor, p[j+1]))
				}
			}
		}
	}
}

// K + R*x + 3*X*x^2 + 4*G*x^3 is the cost of one missing level.
func removeAA(ans *big.Int, length int64, K, R, X, G *big.Int, s *[5]big.Int) {
	count, pairs, temp, poly := &s[0], &s[1], &s[2], &s[3]
	count.SetInt64(length)
	pairs.Mul(count, temp.SetInt64(length-1))
	pairs.Rsh(pairs, 1)
	poly.Mul(pairs, G)
	poly.Lsh(poly, 2)
	poly.Add(poly, R)
	poly.Add(poly, temp.Mul(X, big.NewInt(2*length-1)))
	ans.Sub(ans, temp.Mul(pairs, poly))
	ans.Sub(ans, temp.Mul(count, K))
}

func fourthAA(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	if n <= 2 {
		return smallAA(n, a, b, d, c)
	}
	ans := new(big.Int)
	var cells [15]big.Int
	var p rowAA
	var sums [5]big.Int
	var tmp, coef, term, top, base, rem big.Int
	choose := [15]int64{1, 1, 1, 1, 2, 1, 1, 3, 3, 1, 1, 4, 6, 4, 1}
	degree, mixedDegree := 0, 0
	for k := 0; k <= 4; k++ {
		for j := 0; j <= k; j++ {
			i := k*(k+1)/2 + j
			if c[i].Sign() != 0 {
				degree = k
				if j > 0 {
					mixedDegree = k
				}
			}
		}
	}
	if mixedDegree == 0 {
		momentsAA(n, degree, &sums, &tmp)
		for i := 0; i <= degree; i++ {
			ans.Add(ans, tmp.Mul(&sums[i], c[i*(i+1)/2]))
		}
		return ans
	}
	// Only the first intercept can exceed a machine word.
	base.DivMod(b, tmp.SetInt64(d), &rem)
	phase := rem.Int64()
	first := true
	var odd, prod, tri, factor, K, R, X, Y, Z, T, half big.Int
	one, three := big.NewInt(1), big.NewInt(3)
	for {
		u, r := a/d, a%d
		if r < 0 {
			u--
			r += d
		}
		// Use the nearest integer slope. If the residual descends,
		// reflect y using -floor(w/d) = floor((d-1-w)/d).
		reflect := 2*r > d
		if reflect {
			u, r, phase = u+1, d-r, d-1-phase
		}
		h := heightAA(n, r, phase, d)
		momentsAA(n, degree, &sums, &tmp)
		if first {
			if h == 0 {
				straightAA(ans, degree, u, &base, c, &sums)
				return ans
			}
			for i, v := range c {
				p[i] = &cells[i]
				if v.Sign() != 0 {
					p[i].Mul(v, tmp.SetInt64(12/choose[i]))
				}
			}
			first = false
		}
		if reflect {
			u = -u
			base.Neg(&base)
			for _, j := range [...]int{2, 4, 7, 9, 11, 13} {
				p[j].Neg(p[j])
			}
		}
		if u != 0 {
			shearAA(&p, degree, u, &tmp)
		}
		top.Add(&base, tmp.SetInt64(h))

		// Pay for the entire top edge. At fixed x degree i, gather
		// the coefficients in z by Horner's rule. The pure x entries
		// are spent here and will start at zero on the next reduction.
		for i := 0; i <= degree; i++ {
			pure := i * (i + 1) / 2
			head := degree*(degree+3)/2 - i
			if choose[head] == 1 {
				coef.Set(p[head])
			} else {
				coef.Mul(p[head], tmp.SetInt64(choose[head]))
			}
			for k := degree - 1; k >= i; k-- {
				j := k*(k+3)/2 - i
				tmp.Mul(&coef, &top)
				v := p[j]
				if choose[j] != 1 {
					v = term.Mul(v, big.NewInt(choose[j]))
				}
				coef.Add(&tmp, v)
			}
			if coef.Sign() != 0 {
				ans.Add(ans, tmp.Mul(&coef, &sums[i]))
			}
			p[pure].SetInt64(0)
		}
		if h == 0 {
			break
		}

		// A higher degree term depending only on x has now been paid.
		degree = mixedDegree
		offset := d - phase + r - 1
		if degree <= 2 {
			// For z*(A+2Bx)+D*z² the strip costs K+2Bx+2Dt.
			// Its negative prefix is L*(B-K-2Dt) - B*L².
			A, B, D := p[2], p[4], p[5]
			odd.Lsh(&base, 1).Add(&odd, one)
			K.Mul(&odd, D).Add(&K, A)
			if h <= 2 {
				for t := int64(0); t < h; t++ {
					length := (offset + t*d) / r
					coef.Mul(B, tmp.SetInt64(length-1)).Add(&coef, &K)
					ans.Sub(ans, tmp.Mul(&coef, term.SetInt64(length)))
					K.Add(&K, tmp.Lsh(D, 1))
				}
				break
			}
			A.Sub(B, &K)
			p[4], p[5] = D.Neg(D), B.Neg(B)
			base.SetInt64(offset / r)
			n, a, phase, d = h, d, offset%r, r
			continue
		}

		// At level z=base+t the first difference in z is a cubic
		// K + R*x + 3X*x² + 4G*x³ + t*(T + 6Y*x + 12H*x²)
		// + t²*(3Z + 12I*x) + 4J*t³. Only x before the first
		// crossing L(t)=floor((d*t+offset)/r) must be subtracted.
		A, B, C, D, E, F := p[2], p[4], p[7], p[5], p[8], p[9]
		G, H, I, J := p[11], p[12], p[13], p[14]
		odd.Lsh(&base, 1)
		odd.Add(&odd, one)
		prod.Mul(&base, tmp.Add(&base, one))
		tri.Mul(&prod, three)
		tri.Add(&tri, one)
		factor.Lsh(&prod, 1)
		factor.Add(&factor, one)
		K.Mul(&factor, J)
		K.Add(&K, D)
		tmp.Mul(&K, &odd)
		K.Mul(&tri, F)
		K.Add(&K, &tmp).Add(&K, A)

		factor.Lsh(&odd, 1)
		X.Mul(&factor, H).Add(&X, C)
		tri.Lsh(&tri, 2)
		R.Lsh(B, 1)
		term.Add(&factor, &odd) // 3*(2*base+1), also needed in T
		R.Add(&R, tmp.Mul(&term, E))
		R.Add(&R, tmp.Mul(&tri, I))
		if h <= 2 {
			removeAA(ans, offset/r, &K, &R, &X, G, &sums)
			if h == 1 {
				break
			}
		}
		Y.Mul(&factor, I).Add(&Y, E)
		Z.Mul(&factor, J).Add(&Z, F)
		T.Lsh(D, 1)
		T.Add(&T, tmp.Mul(&term, F))
		T.Add(&T, tmp.Mul(&tri, J))

		if h == 2 {
			K.Add(&K, &T).Add(&K, tmp.Mul(&Z, three))
			K.Add(&K, tmp.Lsh(J, 2))
			R.Add(&R, tmp.Mul(&Y, big.NewInt(6)))
			R.Add(&R, tmp.Mul(I, big.NewInt(12)))
			X.Add(&X, tmp.Lsh(H, 2))
			removeAA(ans, (offset+d)/r, &K, &R, &X, G, &sums)
			break
		}

		// Collect the negative prefix in the same basis on (t,L).
		// C,E,F start even and remain so under shear and this update.
		// The divisions of R-X and 3Y-T by two are therefore exact.
		half.Sub(&R, &X).Rsh(&half, 1)
		A.Sub(&half, &K)
		B.Mul(&Y, three).Sub(B, &T).Rsh(B, 1).Sub(B, H)
		C.Lsh(I, 1).Sub(C, &Z)
		D.Sub(&X, G).Sub(D, &half)
		E.Lsh(H, 1).Sub(E, &Y)
		F.Lsh(G, 1).Sub(F, &X)
		p[11], p[12], p[13], p[14] = J.Neg(J), I.Neg(I), H.Neg(H), G.Neg(G)

		// h>0 implies 0<r<=d/2. The new intercept fits because
		// 0<=offset<d+r and both divisors are at most 10^15.
		base.SetInt64(offset / r)
		n, a, phase, d = h, d, offset%r, r
	}
	return ans.Quo(ans, big.NewInt(12))
}
