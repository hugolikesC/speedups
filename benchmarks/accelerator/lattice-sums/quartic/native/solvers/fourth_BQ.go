package main

import (
	"math/big"
	"math/bits"
)

// Moments of 0..n-1. Only n and the two linear factors fit in int64.
func momentsBQ(s *[5]big.Int, n int64, tmp *big.Int) {
	s[0].SetInt64(n)
	s[1].Mul(&s[0], big.NewInt(n-1))
	s[1].Rsh(&s[1], 1)
	s[2].Mul(&s[1], big.NewInt(2*n-1))
	s[2].Quo(&s[2], big.NewInt(3))
	s[3].Mul(&s[1], &s[1])
	tmp.Mul(&s[1], big.NewInt(6))
	tmp.Sub(tmp, big.NewInt(1))
	s[4].Mul(tmp, &s[2])
	s[4].Quo(&s[4], big.NewInt(5))
}

// Divide a*x+r for 0 <= a,r < d. The numerator needs at most
// 100 bits. Its quotient cannot exceed x, so the high limb is below d.
func splitBQ(x, a, r, d int64) (int64, int64) {
	if a == 0 {
		return 0, r
	}
	hi, lo := bits.Mul64(uint64(a), uint64(x))
	lo, carry := bits.Add64(lo, uint64(r), 0)
	q, b := bits.Div64(hi+carry, lo, uint64(d))
	return int64(q), int64(b)
}

// If the entire first edge is affine, build mixed moments in place.
// At row j, column i holds the sum of x^i (u*x+v)^j. Only the current
// and next columns of the preceding row are needed.
func affineBQ(total *big.Int, s *[5]big.Int, u int64, v *big.Int, c *[15]*big.Int) *big.Int {
	if u == 0 && v.Sign() == 0 {
		return total
	}
	var t big.Int
	if u == 0 {
		// The same y applies everywhere. Evaluate in descending
		// powers of y after weighting by the x moments.
		var row big.Int
		for j := 4; j > 0; j-- {
			for k := j; k <= 4; k++ {
				row.Add(&row, t.Mul(&s[k-j], c[k*(k+1)/2+j]))
			}
			row.Mul(&row, v)
		}
		return total.Add(total, &row)
	}
	slope := big.NewInt(u)
	for j := 1; j <= 4; j++ {
		for k := j; k <= 4; k++ {
			i := k - j
			t.Mul(&s[i], v)
			s[i].Mul(&s[i+1], slope).Add(&s[i], &t)
			weight := c[k*(k+1)/2+j]
			if weight.Sign() != 0 {
				total.Add(total, t.Mul(weight, &s[i]))
			}
		}
	}
	return total
}

// Sum the terms independent of y just once. Store twelve times the
// remaining polynomial in the following integral basis:
//
// y(A + 2Bx + 6Cx² + 4Dx³) + y²(E + 6Fx + 6Gx²) + y³(2H + 4Ix) + Jy⁴.
//
// Taking a forward difference in y and summing in x maps this basis
// back to itself with the axes exchanged. No rational arithmetic or
// growing scale is needed. Each call owns all coefficient storage.
func fourthBQ(n, a int64, b *big.Int, d int64, c [15]*big.Int) *big.Int {
	total := new(big.Int)
	if n == 0 {
		return total
	}
	if n <= 2 {
		// At x=0 keep only pure y terms. At x=1 each coefficient
		// becomes a sum across the corresponding power of y.
		var y, row big.Int
		y.Div(b, big.NewInt(d))
		total.Set(c[14])
		for _, j := range [...]int{9, 5, 2, 0} {
			total.Mul(total, &y).Add(total, c[j])
		}
		if n == 2 {
			y.Add(b, big.NewInt(a)).Div(&y, big.NewInt(d))
			row.Set(c[14])
			for j := 3; j >= 0; j-- {
				row.Mul(&row, &y)
				for k := j; k <= 4; k++ {
					row.Add(&row, c[k*(k+1)/2+j])
				}
			}
			total.Add(total, &row)
		}
		return total
	}

	var sums [5]big.Int
	var product big.Int
	momentsBQ(&sums, n, &product)
	addBQ := func(z, x, y *big.Int) {
		if x.Sign() != 0 && y.Sign() != 0 {
			z.Add(z, product.Mul(x, y))
		}
	}
	for i, k := range [...]int{0, 1, 3, 6, 10} {
		addBQ(total, &sums[i], c[k])
	}
	keys := [...]int{2, 4, 7, 11, 5, 8, 12, 9, 13, 14}
	active := 0
	for i, k := range keys {
		if c[k].Sign() != 0 {
			active |= 1 << i
		}
	}
	if active == 0 {
		return total
	}

	// Only the initial intercept may require more than one word.
	var slope, v, r big.Int
	var res int64
	if b.IsInt64() {
		t := b.Int64()
		q := t / d
		res = t % d
		if res < 0 {
			res += d
			q--
		}
		v.SetInt64(q)
	} else {
		var rem big.Int
		v.DivMod(b, big.NewInt(d), &rem)
		res = rem.Int64()
	}
	u := a / d
	a %= d
	if a < 0 {
		a += d
		u--
	}
	// Test whether the residual stays on the same line by dividing
	// its available slack. Multiplying by n-1 could overflow int64.
	if 2*a <= d {
		if a <= (d-1-res)/(n-1) {
			return affineBQ(total, &sums, u, &v, &c)
		}
	} else if d-a <= res/(n-1) {
		return affineBQ(total, &sums, u+1, &v, &c)
	}

	// For just a linear y term, count the widths of all occupied
	// levels in reverse order. With a*n+res=d*h+rem, the widths
	// are floor((d*z+rem)/a) for 0 <= z < h. Remove their integral
	// part before each Euclidean step.
	if active == 1 {
		var value, term big.Int
		value.Mul(&sums[1], big.NewInt(u))
		addBQ(&value, &v, &sums[0])
		for a != 0 {
			h, rem := splitBQ(n, a, res, d)
			if h == 0 {
				break
			}
			// (h-1)*d < a*n, so the multiplier is below 3*10^15.
			term.SetInt64((h-1)*(d/a) + 2*(rem/a))
			term.Mul(&term, big.NewInt(h)).Rsh(&term, 1)
			value.Add(&value, &term)
			n, a, res, d = h, d%a, rem%a, a
		}
		addBQ(total, &value, c[2])
		return total
	}

	var coeff [10]big.Int
	factors := [...]int64{12, 6, 2, 3, 12, 2, 2, 6, 3, 12}
	for i, k := range keys {
		if active&(1<<i) != 0 {
			coeff[i].Mul(c[k], big.NewInt(factors[i]))
		}
	}
	A, B, C, D := &coeff[0], &coeff[1], &coeff[2], &coeff[3]
	E, F, G, H, I, J := &coeff[4], &coeff[5], &coeff[6], &coeff[7], &coeff[8], &coeff[9]
	one, three, twelve := big.NewInt(1), big.NewInt(3), big.NewInt(12)
	total.Mul(total, twelve)

	var P, Q, R, W, K, Lx, Lz, Qx, Qm, Qz big.Int
	for {
		// Represent y (or -y) as u*x+v+floor((a*x+res)/d).
		// Reflection uses -floor(z/d) = floor((d-1-z)/d).
		if 2*a > d {
			a, u, res = d-a, -u-1, d-1-res
			v.Neg(&v)
			A.Neg(A)
			B.Neg(B)
			C.Neg(C)
			D.Neg(D)
			H.Neg(H)
			I.Neg(I)
		}
		h, _ := splitBQ(n-1, a, res, d)
		if u != 0 {
			// Substitute u*x+z for y. Accumulate the terms free of z
			// while forming its positive powers, one diagonal at a time.
			slope.SetInt64(u)
			P.Set(B)
			addBQ(B, &slope, E)
			P.Add(&P, B)

			Q.Set(C)
			addBQ(C, &slope, F)
			Q.Add(&Q, C)
			addBQ(F, &slope, H)
			addBQ(C, &slope, F)
			Q.Add(&Q, C).Lsh(&Q, 1)

			R.Set(D)
			addBQ(D, &slope, G)
			R.Add(&R, D)
			addBQ(G, &slope, I)
			addBQ(D, &slope, G)
			R.Add(&R, D)
			addBQ(I, &slope, J)
			addBQ(G, &slope, I)
			addBQ(D, &slope, G)
			R.Add(&R, D)

			W.Mul(A, &sums[1])
			addBQ(&W, &P, &sums[2])
			addBQ(&W, &Q, &sums[3])
			addBQ(&W, &R, &sums[4])
			addBQ(total, &slope, &W)
		}

		// Sum the remaining terms at the upper edge z=v+h.
		r.Add(&v, big.NewInt(h))
		if r.Sign() != 0 {
			P.Lsh(H, 1)
			addBQ(&P, &r, J)
			Q.Mul(&P, &r).Add(&Q, E)
			P.Mul(&Q, &r).Add(&P, A)
			W.Mul(&P, &sums[0])
			P.Lsh(I, 1)
			Q.Mul(F, three)
			addBQ(&Q, &r, &P)
			P.Mul(&Q, &r).Add(&P, B).Lsh(&P, 1)
			addBQ(&W, &P, &sums[1])
			P.Mul(G, &r).Add(&P, C)
			P.Mul(&P, big.NewInt(6))
			addBQ(&W, &P, &sums[2])
			P.Lsh(D, 2)
			addBQ(&W, &P, &sums[3])
			addBQ(total, &r, &W)
		}
		if h == 0 {
			break
		}

		// Subtract the forward difference at v+z wherever the residual
		// is <= z, exactly x < floor((d*z+offset)/a). For each x these
		// differences telescope from the upper edge to the true height.
		// Coefficients below are for 1, 2x, 6x², 2z, 12xz, 6z². The
		// cubic part is 4D*x³ + 12G*x²z + 12I*xz² + 4J*z³.
		offset := d - res + a - 1
		if v.Sign() == 0 {
			K.Lsh(H, 1).Add(&K, A).Add(&K, E).Add(&K, J)
			Lx.Lsh(I, 1).Add(&Lx, B)
			addBQ(&Lx, three, F)
			Qx.Add(C, G)
			if h > 1 {
				Lz.Lsh(J, 1).Add(&Lz, E)
				addBQ(&Lz, three, H)
				Qm.Add(F, I)
				Qz.Add(H, J)
			}
		} else {
			P.Lsh(&v, 1).Add(&P, one)
			Q.Mul(&P, &v).Add(&Q, &v).Add(&Q, one)
			W.Mul(&Q, three).Sub(&W, one)
			R.Mul(&P, three)
			K.Mul(&Q, J).Add(&K, E)
			K.Mul(&K, &P).Add(&K, A)
			addBQ(&K, &W, H)
			Lx.Mul(&R, F).Add(&Lx, B)
			addBQ(&Lx, &W, I)
			Qx.Mul(&P, G).Add(&Qx, C)
			if h > 1 {
				Lz.Mul(&R, H).Add(&Lz, E)
				addBQ(&Lz, &W, J)
				Qm.Mul(&P, I).Add(&Qm, F)
				Qz.Mul(&P, J).Add(&Qz, H)
			}
		}

		if h <= 2 {
			// Finish one or two strips by their cubic prefix sums.
			for z := int64(0); z < h; z++ {
				if z == 1 {
					P.Mul(&Qz, three).Add(&P, &Lz)
					addBQ(&P, big.NewInt(2), J)
					P.Lsh(&P, 1)
					K.Add(&K, &P)
					P.Add(&Qm, I)
					addBQ(&Lx, big.NewInt(6), &P)
					P.Lsh(G, 1)
					Qx.Add(&Qx, &P)
				}
				length := (offset + d*z) / a
				P.SetInt64(length)
				Q.Mul(&P, big.NewInt(length-1))
				W.Mul(&Q, D).Add(&W, &Lx)
				addBQ(&W, big.NewInt(2*length-1), &Qx)
				R.Mul(&P, &K)
				addBQ(&R, &Q, &W)
				total.Sub(total, &R)
			}
			break
		}

		// Negate the prefix polynomial and exchange its arguments.
		// Swapping the pointers reuses storage without copying big.Int.
		A.Sub(&Lx, &K).Sub(A, &Qx)
		B.Mul(three, &Qm).Sub(B, &Lz).Sub(B, G)
		C.Sub(I, &Qz)
		E.Mul(three, &Qx).Sub(E, &Lx).Sub(E, D)
		F.Sub(G, &Qm)
		H.Sub(D, &Qx)
		D.Neg(D)
		J.Neg(J)
		G.Neg(G)
		I.Neg(I)
		D, J = J, D
		G, I = I, G

		// Here a is positive and at most half the old divisor.
		// offset is below 2*d, so these divisions fit in int64.
		v.SetInt64(offset / a)
		n, u, res, a, d = h, d/a, offset%a, d%a, a
		momentsBQ(&sums, n, &product)
	}
	return total.Quo(total, twelve)
}
