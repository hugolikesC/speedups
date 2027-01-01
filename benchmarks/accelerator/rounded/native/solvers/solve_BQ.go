package main

import (
	"math/big"
	"math/bits"
)

// The denominator is positive. Convert truncating division to floor division.
func divmodBQ(x, d int64) (int64, int64) {
	q, r := x/d, x%d
	if r < 0 {
		return q - 1, r + d
	}
	return q, r
}

// Here 0 <= a,b < d. The numerator is below n*d <= 10^30 and the
// quotient is below n <= 10^15, so both fit their unsigned operations.
func heightBQ(n, a, b, d int64) int64 {
	hi, lo := bits.Mul64(uint64(a), uint64(n-1))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	h, _ := bits.Div64(hi+carry, lo, uint64(d))
	return int64(h)
}

type powersBQ struct {
	count, x, xx, xxx big.Int
}

func (s *powersBQ) fillBQ(n int64, square, cube bool) {
	s.count.SetInt64(n)
	if n < 1<<21 {
		// The numerator for the sum of squares is below n^3 < 2^63.
		x := n * (n - 1) / 2
		s.x.SetInt64(x)
		if square {
			s.xx.SetInt64(x * (2*n - 1) / 3)
		}
	} else {
		s.x.Mul(&s.count, big.NewInt(n-1)).Rsh(&s.x, 1)
		if square {
			s.xx.Mul(&s.x, big.NewInt(2*n-1)).Quo(&s.xx, big.NewInt(3))
		}
	}
	if cube {
		s.xxx.Mul(&s.x, &s.x)
	}
}

// Combine two sums without allocating a new result on each reduction.
func linearBQ(dst, scratch *big.Int, u int64, x *big.Int, v int64, y *big.Int) {
	if u == 0 {
		dst.Mul(big.NewInt(v), y)
		return
	}
	dst.Mul(big.NewInt(u), x)
	if v != 0 {
		dst.Add(dst, scratch.Mul(big.NewInt(v), y))
	}
}

func solveBQ(n, a, b, d int64, c [10]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	if n <= 32 {
		// Numerators have magnitude <= 32*10^15. A monotone line needs
		// only endpoint checks. Every partial sum is bounded in magnitude
		// by 32*10*10^6*2048^3 < 2^63, and 2048*d also fits.
		last, limit := a*(n-1)+b, 2048*d
		if min(b, last) >= -limit && max(b, last) < limit {
			var sum int64
			for x := int64(0); x < n; x++ {
				y, _ := divmodBQ(a*x+b, d)
				pure := c[0] + x*(c[1]+x*(c[3]+x*c[6]))
				slope := c[2] + x*(c[4]+x*c[7])
				sum += pure + y*(slope+y*(c[5]+x*c[8]+y*c[9]))
			}
			return big.NewInt(sum)
		}
	}
	if n == 1 {
		q, _ := divmodBQ(b, d)
		y, z := big.NewInt(q), big.NewInt(c[9])
		for _, k := range [3]int64{c[5], c[2], c[0]} {
			z.Mul(z, y).Add(z, big.NewInt(k))
		}
		return z
	}

	cubic := c[7] != 0 || c[8] != 0 || c[9] != 0
	mixed := cubic || c[4] != 0 || c[5] != 0
	var s powersBQ
	s.fillBQ(n, mixed || c[3] != 0, cubic || c[6] != 0)
	total := new(big.Int)
	var tmp, work big.Int
	subtract := false
	addBQ := func(k, value *big.Int) {
		if k.Sign() == 0 {
			return
		}
		tmp.Mul(k, value)
		if subtract {
			total.Sub(total, &tmp)
		} else {
			total.Add(total, &tmp)
		}
	}
	// Pure index terms arise only in the original problem.
	addBQ(big.NewInt(c[0]), &s.count)
	addBQ(big.NewInt(c[1]), &s.x)
	addBQ(big.NewInt(c[3]), &s.xx)
	addBQ(big.NewInt(c[6]), &s.xxx)
	if !mixed && c[2] == 0 {
		return total
	}

	// With Bk(z) = binomial(z,k), the remaining coefficients multiply
	// y, xy, B2(y), B2(x)y, x B2(y), B3(y). Each starts within ±8*10^6.
	A := big.NewInt(c[2] + c[5] + c[9])
	B := big.NewInt(c[4] + c[7] + c[8])
	C := big.NewInt(2*c[5] + 6*c[9])
	D, E, F := big.NewInt(2*c[7]), big.NewInt(2*c[8]), big.NewInt(6*c[9])
	var y, xy, xxy, pair, xpair, triple big.Int
	for {
		u, r := divmodBQ(a, d)
		v, rem := divmodBQ(b, d)
		h := heightBQ(n, r, rem, d)
		// The next intercept is below 2*d. Hence |u| <= 10^15,
		// |v| <= 2*10^15, and w and u+v have magnitude at most 3*10^15.
		w := v + h

		// Sum the upper line Y = u*x + w. Build binomial moments using
		// k*Bk(Y) = (Y-k+1)*B(k-1)(Y), including for negative Y.
		linearBQ(&y, &tmp, u, &s.x, w, &s.count)
		addBQ(A, &y)
		if mixed {
			linearBQ(&xy, &tmp, u, &s.xx, w, &s.x)
			addBQ(B, &xy)
			linearBQ(&pair, &tmp, u, &xy, w-1, &y)
			pair.Rsh(&pair, 1)
			addBQ(C, &pair)
			if cubic {
				linearBQ(&xxy, &tmp, u, &s.xxx, w, &s.xx)
				work.Sub(&xxy, &xy).Rsh(&work, 1)
				addBQ(D, &work)
				linearBQ(&xpair, &tmp, u, &xxy, w-1, &xy)
				xpair.Rsh(&xpair, 1)
				addBQ(E, &xpair)
				linearBQ(&triple, &tmp, u, &xpair, w-2, &pair)
				triple.Quo(&triple, big.NewInt(3))
				addBQ(F, &triple)
			}
		}
		if h == 0 {
			return total
		}

		// Subtract each missing level t over its prefix of length L.
		// Differencing in y lowers its binomial order. Summing Bk(x)
		// over that prefix gives B(k+1)(L), restoring the same six slots.
		if cubic {
			// A' = A + v*C + B2(v)*F and B' = C + v*F.
			tmp.Mul(big.NewInt(v), F)
			work.Lsh(C, 1).Add(&work, &tmp).Sub(&work, F)
			work.Mul(&work, big.NewInt(v)).Rsh(&work, 1)
			A.Add(A, &work)
			C.Add(C, &tmp)
			// C' = B + u*B' + (u+v)*E + B2(u)*F.
			B.Add(B, tmp.Mul(big.NewInt(u), C))
			B.Add(B, tmp.Mul(big.NewInt(u+v), E))
			tmp.Mul(big.NewInt(u), F)
			work.Mul(big.NewInt(u-1), &tmp).Rsh(&work, 1)
			B.Add(B, &work)
			// Reuse D for F' and exchange pointers, never copy big.Int.
			work.Lsh(E, 1).Add(&work, &tmp).Mul(&work, big.NewInt(u))
			D.Add(D, &work)
			E.Add(E, &tmp)
			D, F = F, D
		} else if mixed {
			A.Add(A, tmp.Mul(big.NewInt(v), C))
			B.Add(B, tmp.Mul(big.NewInt(u), C))
		}
		B, C = C, B
		subtract = !subtract
		// L = floor((d*t + d-rem+r-1)/r). Positive h implies 0 < r < d.
		n, a, b, d = h, d, d-rem+r-1, r
		s.fillBQ(n, mixed, cubic)
	}
}
