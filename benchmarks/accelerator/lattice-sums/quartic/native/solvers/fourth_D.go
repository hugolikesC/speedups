package main

import (
	"math/big"
	"math/bits"
)

// Exact sums of x^k for 0 <= x < n. The last entry is needed only
// for a pure fourth power or when a shear produces such a power.
func powersD(p *[5]big.Int, n int64, fourth bool, scratch *big.Int) {
	p[0].SetInt64(n)
	// The largest intermediate is below n^5, at most 2^60 here.
	if n <= 4096 {
		t := n * (n - 1) / 2
		s := t * (2*n - 1) / 3
		p[1].SetInt64(t)
		p[2].SetInt64(s)
		p[3].SetInt64(t * t)
		if fourth {
			p[4].SetInt64(s * (6*t - 1) / 5)
		}
		return
	}
	p[1].Mul(&p[0], big.NewInt(n-1))
	p[1].Rsh(&p[1], 1)
	p[2].Mul(&p[1], big.NewInt(2*n-1))
	p[2].Quo(&p[2], big.NewInt(3))
	p[3].Mul(&p[1], &p[1])
	if fourth {
		scratch.Mul(&p[1], big.NewInt(6))
		scratch.Sub(scratch, big.NewInt(1))
		p[4].Mul(scratch, &p[2])
		p[4].Quo(&p[4], big.NewInt(5))
	}
}

// Split floor((a*x+phase)/d) as u*x +/- floor((r*x+b)/d),
// with 0<=r<=d/2. Its last residual value is h.
func reduceD(n, a, phase, d int64) (u, r, b, h int64, reverse bool) {
	u, r, b = a/d, a%d, phase
	if r < 0 {
		r += d
		u--
	}
	if 2*r > d {
		u, r, b, reverse = u+1, d-r, d-1-b, true
	}
	// r*(n-1)+b < d*n. The high word is below d, the quotient
	// fits int64, and all the bits of the product are retained.
	hi, lo := bits.Mul64(uint64(r), uint64(n-1))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	if hi+carry == 0 {
		h = int64(lo / uint64(d))
	} else {
		height, _ := bits.Div64(hi+carry, lo, uint64(d))
		h = int64(height)
	}
	return
}

// fourthD sums the quartic at y=floor((a*x+b)/d). Fold away the pure
// x terms first. The remaining polynomial, scaled by twelve, is
//
//	y(A+Bx+3Cx²+4Gx³) + y²(D+3Ex+6Hx²) + y³(F+4Ix) + Jy⁴.
//
// Successive additions implement the binomial expansion of a shear.
// After removing a top edge, the omitted strips have the same form
// in the strip index and its width, but a smaller denominator.
func fourthD(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	ans := new(big.Int)
	if n == 0 {
		return ans
	}
	if n <= 2 {
		var y big.Int
		y.Div(b, big.NewInt(d))
		ans.Set(c[14])
		for _, k := range [...]int{9, 5, 2, 0} {
			ans.Mul(ans, &y)
			ans.Add(ans, c[k])
		}
		if n == 2 {
			// For x=1, each coefficient of y^j is a short row sum.
			var tail big.Int
			y.Add(b, big.NewInt(a))
			y.Div(&y, big.NewInt(d))
			tail.Set(c[14])
			for j := 3; j >= 0; j-- {
				tail.Mul(&tail, &y)
				for k := j; k <= 4; k++ {
					tail.Add(&tail, c[k*(k+1)/2+j])
				}
			}
			ans.Add(ans, &tail)
		}
		return ans
	}

	// A scratch product lets each coefficient update reuse its destination.
	var prod big.Int
	macD := func(z, x, y *big.Int) {
		if y.Sign() != 0 && x.Sign() != 0 {
			z.Add(z, prod.Mul(x, y))
		}
	}
	mixD := func(z, base, x, y *big.Int) {
		z.Add(base, prod.Mul(x, y))
	}
	top := c[11].Sign() != 0 || c[12].Sign() != 0 || c[13].Sign() != 0 || c[14].Sign() != 0
	var p [5]big.Int
	powersD(&p, n, top || c[10].Sign() != 0, &prod)
	for k, i := range [...]int{0, 1, 3, 6, 10} {
		macD(ans, &p[k], c[i])
	}
	if !top && c[2].Sign() == 0 && c[4].Sign() == 0 && c[7].Sign() == 0 &&
		c[5].Sign() == 0 && c[8].Sign() == 0 && c[9].Sign() == 0 {
		return ans
	}

	// Only the initial intercept needs a wide floor division.
	var v, rem, slope, r, edge, z, tmp big.Int
	v.DivMod(b, big.NewInt(d), &rem)
	u, a, phase, h, reverse := reduceD(n, a, rem.Int64(), d)
	if h == 0 {
		// On an affine line, factor y out of the remaining terms,
		// substitute y=u*x+v by Horner's rule and skip scaling.
		if u == 0 && v.Sign() == 0 {
			return ans
		}
		slope.SetInt64(u)
		var f0, f1, d0, d1, d2 big.Int
		mixD(&f0, c[9], &v, c[14])
		mixD(&f1, c[13], &slope, c[14])
		mixD(&d0, c[5], &v, &f0)
		mixD(&d1, c[8], &slope, &f0)
		macD(&d1, &v, &f1)
		mixD(&d2, c[12], &slope, &f1)
		var q [4]big.Int
		mixD(&q[0], c[2], &v, &d0)
		mixD(&q[1], c[4], &slope, &d0)
		macD(&q[1], &v, &d1)
		mixD(&q[2], c[7], &slope, &d1)
		macD(&q[2], &v, &d2)
		mixD(&q[3], c[11], &slope, &d2)
		for k := range q {
			r.Mul(&v, &p[k])
			macD(&r, &slope, &p[k+1])
			macD(ans, &r, &q[k])
		}
		return ans
	}

	// None of the coefficient registers share storage with the inputs.
	one, three, twelve := big.NewInt(1), big.NewInt(3), big.NewInt(12)
	var w [10]big.Int
	A, B, C, D, E, F := &w[0], &w[1], &w[2], &w[3], &w[4], &w[5]
	G, H, I, J := &w[6], &w[7], &w[8], &w[9]
	A.Mul(c[2], twelve)
	B.Mul(c[4], twelve)
	C.Lsh(c[7], 2)
	D.Mul(c[5], twelve)
	E.Lsh(c[8], 2)
	F.Mul(c[9], twelve)
	G.Mul(c[11], three)
	H.Lsh(c[12], 1)
	I.Mul(c[13], three)
	J.Mul(c[14], twelve)
	ans.Mul(ans, twelve)

	var odd, odd3, pair, triple, base, m, q, linear, quad, middle, half big.Int
	for {
		if reverse {
			// Reflect the entire ordinate. Negating the linear part
			// restores a positive residual, and odd powers change sign.
			u = -u
			v.Neg(&v)
			A.Neg(A)
			B.Neg(B)
			C.Neg(C)
			F.Neg(F)
			G.Neg(G)
			I.Neg(I)
		}

		if u != 0 {
			// Replace y by y+u*x. Sum the intermediate coefficients
			// as we go to obtain the new pure powers of x.
			slope.SetInt64(u)
			edge.Mul(A, &p[1])
			z.Mul(D, &slope)
			B.Add(B, &z)
			macD(&edge, &p[2], B)
			B.Add(B, &z)

			z.Set(C)
			macD(C, &slope, E)
			z.Add(&z, C)
			macD(E, &slope, F)
			macD(C, &slope, E)
			z.Add(&z, C)
			macD(&edge, &p[3], &z)

			if top {
				z.Set(G)
				macD(G, &slope, H)
				z.Add(&z, G)
				macD(H, &slope, I)
				macD(I, &slope, J)
				macD(G, &slope, H)
				z.Add(&z, G)
				macD(H, &slope, I)
				macD(G, &slope, H)
				z.Add(&z, G)
				macD(&edge, &p[4], &z)
			}
			macD(ans, &slope, &edge)
		}

		// The residual floor ranges from 0 to h, inclusive.
		r.Add(&v, tmp.SetInt64(h))
		if r.Sign() != 0 {
			mixD(&z, F, &r, J)
			mixD(&z, D, &r, &z)
			mixD(&z, A, &r, &z)
			edge.Mul(&p[0], &z)
			z.Mul(E, three)
			macD(&z, &r, tmp.Lsh(I, 2))
			mixD(&z, B, &r, &z)
			macD(&edge, &p[1], &z)
			mixD(&z, C, &r, tmp.Lsh(H, 1))
			macD(&edge, &p[2], z.Mul(&z, three))
			macD(&edge, &p[3], tmp.Lsh(G, 2))
			macD(ans, &r, &edge)
		}
		if h == 0 {
			break
		}

		// For strip index t, omit the prefix x < L(t), where
		// L(t)=floor((d*t+offset)/a). The missing polynomial is the
		// forward difference at v+t. Its t=0 part is
		// base + m*x + 3*q*x² + 4*G*x³.
		offset := d - phase + a - 1
		// With at most two strips we can subtract their exact lengths
		// directly. Otherwise form just the t=0 coefficients here.
		for strip := int64(0); strip < 2; strip++ {
			if v.BitLen() <= 30 {
				// |t| < 2^30 gives t*(t+1) <= 2^60.
				t := v.Int64()
				pr := t * (t + 1)
				odd.SetInt64(2*t + 1)
				pair.SetInt64(2*pr + 1)
				triple.SetInt64(3*pr + 1)
			} else {
				odd.Lsh(&v, 1)
				odd.Add(&odd, one)
				tmp.Add(&v, one)
				pair.Mul(&tmp, &v)
				mixD(&triple, one, three, &pair)
				pair.Lsh(&pair, 1)
				pair.Add(&pair, one)
			}
			mixD(&base, D, &pair, J)
			mixD(&base, A, &odd, &base)
			macD(&base, &triple, F)
			odd3.Mul(&odd, three)
			odd.Lsh(&odd, 1)
			triple.Lsh(&triple, 2)
			mixD(&m, B, &odd3, E)
			macD(&m, &triple, I)
			mixD(&q, C, &odd, H)
			if h > 2 {
				break
			}
			// offset+strip*d < 3*d and length <= n-1.
			length := (offset + strip*d) / a
			r.SetInt64(length)
			z.Mul(&r, tmp.SetInt64(length-1))
			z.Rsh(&z, 1)
			macD(&m, &q, tmp.SetInt64(2*length-1))
			macD(&m, G, tmp.Lsh(&z, 2))
			ans.Sub(ans, prod.Mul(&r, &base))
			ans.Sub(ans, prod.Mul(&z, &m))
			if strip+1 == h {
				return ans.Quo(ans, twelve)
			}
			v.Add(&v, one)
		}

		// The remaining difference terms are
		// t*(linear + 6*middle*x + 12*H*x²) + t²*(3*quad + 12*I*x) + 4*J*t³.
		// Negate the prefix over x in [0,L(t)). The leading coefficients
		// just reverse and change sign.
		linear.Lsh(D, 1)
		macD(&linear, &odd3, F)
		macD(&linear, &triple, J)
		mixD(&quad, F, &odd, J)
		mixD(&middle, E, &odd, I)
		// m-q has the parity of B+E-C, initially even. A shear
		// adds u*(1-u)*F modulo two, and the update below gives
		// quad-linear modulo two, again even.
		half.Sub(&m, &q)
		half.Rsh(&half, 1)
		A.Sub(&half, &base)
		B.Mul(three, &middle)
		B.Sub(B, &linear)
		B.Sub(B, tmp.Lsh(H, 1))
		C.Lsh(I, 1)
		C.Sub(C, &quad)
		D.Sub(&q, &half)
		D.Sub(D, G)
		E.Sub(&tmp, &middle)
		F.Lsh(G, 1)
		F.Sub(F, &q)
		if top {
			G.Neg(G)
			H.Neg(H)
			I.Neg(I)
			J.Neg(J)
			G, H, I, J = J, I, H, G
		}

		// h>0 implies 0<a<=d/2. The new intercept fits in int64
		// since 0<=offset<d+a. Each reduction halves the divisor.
		v.SetInt64(offset / a)
		phase = offset % a
		n, a, d = h, d, a
		powersD(&p, n, top, &prod)
		u, a, phase, h, reverse = reduceD(n, a, phase, d)
	}
	return ans.Quo(ans, twelve)
}
