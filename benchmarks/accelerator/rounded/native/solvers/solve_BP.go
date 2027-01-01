package main

import (
	"math/big"
	"math/bits"
)

// d is positive. Keep the Euclidean remainder even for signed inputs.
func floorBP(x, d int64) (int64, int64) {
	q, r := x/d, x%d
	if r < 0 {
		q--
		r += d
	}
	return q, r
}

// Normalized a,b < d and 0 <= x <= 10^15. The numerator fits in
// 100 bits and the quotient is at most x, so the wide division fits.
func heightBP(x, a, b, d int64) (int64, int64) {
	hi, lo := bits.Mul64(uint64(x), uint64(a))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	q, r := bits.Div64(hi+carry, lo, uint64(d))
	return int64(q), int64(r)
}

func triangleBP(s *big.Int, n int64) {
	s.Mul(big.NewInt(n), big.NewInt(n-1)).Rsh(s, 1)
}

// When only y itself is needed, reflect the occupied strips so their
// widths form another floor sum. Each iteration reduces the denominator.
func linearBP(n, a, b, d int64) *big.Int {
	var total, term big.Int
	for n > 0 {
		u, r := floorBP(a, d)
		v, t := floorBP(b, d)
		if u != 0 {
			triangleBP(&term, n)
			total.Add(&total, term.Mul(&term, big.NewInt(u)))
		}
		if v != 0 {
			total.Add(&total, term.Mul(big.NewInt(n), big.NewInt(v)))
		}
		n, b = heightBP(n, r, t, d)
		a, d = d, r // r == 0 implies the new n is zero.
	}
	return &total
}

func solveBP(n, a, b, d int64, c [10]int64) *big.Int {
	total := new(big.Int)
	if n == 0 {
		return total
	}
	if n <= 16 {
		// |a*x+b| <= 16*10^15. Monotonicity bounds every y by its
		// endpoints. The absolute sum below is <= 160*10^6*2048^3.
		first, _ := floorBP(b, d)
		last, _ := floorBP(a*(n-1)+b, d)
		if min(first, last) >= -2048 && max(first, last) <= 2048 {
			var small int64
			for x := int64(0); x < n; x++ {
				y, _ := floorBP(a*x+b, d)
				small += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
					y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
			}
			return total.SetInt64(small)
		}
	}
	cubic := c[7] != 0 || c[8] != 0 || c[9] != 0
	mixed := cubic || c[4] != 0 || c[5] != 0
	var s, sq, tmp big.Int
	scaledBP := func(dst, x *big.Int, k int64) {
		if k != 0 && x.Sign() != 0 {
			dst.Add(dst, tmp.Mul(x, big.NewInt(k)))
		}
	}
	triangleBP(&s, n)
	if mixed || c[3] != 0 {
		sq.Mul(&s, big.NewInt(2*n-1)).Quo(&sq, big.NewInt(3))
	}
	total.Mul(big.NewInt(n), big.NewInt(c[0]))
	scaledBP(total, &s, c[1])
	scaledBP(total, &sq, c[3])
	var cube big.Int
	if c[6] != 0 {
		scaledBP(total, cube.Mul(&s, &s), c[6])
	}
	if !mixed {
		if c[2] != 0 {
			scaledBP(total, linearBP(n, a, b, d), c[2])
		}
		return total
	}

	// In the binomial basis the six remaining terms are y, xy, B2(y),
	// B2(x)y, xB2(y), B3(y). Initial coefficients are bounded by 8*10^6.
	A, B, C := big.NewInt(c[2]+c[5]+c[9]), big.NewInt(c[4]+c[7]+c[8]), big.NewInt(2*c[5]+6*c[9])
	D, E, F := big.NewInt(2*c[7]), big.NewInt(2*c[8]), big.NewInt(6*c[9])
	var m, xm, xxm, pairs, xpairs, term, bill big.Int
	addBP := func(coef, val *big.Int) {
		if coef.Sign() != 0 {
			bill.Add(&bill, tmp.Mul(coef, val))
		}
	}
	positive := true
	for {
		// y = u*x+v+z with 0 <= z <= h. Each new intercept is below
		// 2*10^15, so |u|, |v| and h stay below 3*10^15.
		u, r := floorBP(a, d)
		v, t := floorBP(b, d)
		h, _ := heightBP(n-1, r, t, d)
		w := v + h

		// Charge the top line Y = u*x+w. All divisions here are exact
		// by the identities for B2(Y) and B3(Y), including negative Y.
		m.Mul(big.NewInt(n), big.NewInt(w))
		scaledBP(&m, &s, u)
		xm.Mul(&s, big.NewInt(w))
		scaledBP(&xm, &sq, u)
		pairs.Mul(&m, big.NewInt(w-1))
		scaledBP(&pairs, &xm, u)
		pairs.Rsh(&pairs, 1)
		bill.Mul(A, &m)
		addBP(B, &xm)
		addBP(C, &pairs)
		if cubic {
			xxm.Mul(&sq, big.NewInt(w))
			if u != 0 {
				scaledBP(&xxm, cube.Mul(&s, &s), u)
			}
			xpairs.Mul(&xm, big.NewInt(w-1))
			scaledBP(&xpairs, &xxm, u)
			xpairs.Rsh(&xpairs, 1)
			if D.Sign() != 0 {
				term.Sub(&xxm, &xm).Rsh(&term, 1)
				addBP(D, &term)
			}
			addBP(E, &xpairs)
			if F.Sign() != 0 {
				term.Mul(&pairs, big.NewInt(w-2))
				scaledBP(&term, &xpairs, u)
				addBP(F, term.Quo(&term, big.NewInt(3)))
			}
		}
		if positive {
			total.Add(total, &bill)
		} else {
			total.Sub(total, &bill)
		}
		if h == 0 {
			return total
		}

		// Expand at y=u*x+v+z, retaining only terms involving z.
		// Update low degrees first so the original higher ones remain available.
		scaledBP(A, C, v)
		scaledBP(B, C, u)
		if cubic {
			scaledBP(B, E, u+v)
			scaledBP(D, E, 2*u)
			if F.Sign() != 0 && v != 0 {
				term.Mul(F, big.NewInt(v))
				C.Add(C, &term)
				term.Mul(&term, big.NewInt(v-1)).Rsh(&term, 1)
				A.Add(A, &term)
			}
			if F.Sign() != 0 && u != 0 {
				term.Mul(F, big.NewInt(u))
				E.Add(E, &term)
				scaledBP(D, &term, u)
				term.Mul(&term, big.NewInt(u+2*v-1)).Rsh(&term, 1)
				B.Add(B, &term)
			}
			D, F = F, D
		}
		// Subtract missing prefixes. B_i(x)B_j(z) becomes
		// B_(j-1)(level) B_(i+1)(prefix length), swapping B,C and D,F.
		B, C = C, B
		n, a, b, d = h, d, d-t+r-1, r
		if h == 1 {
			// Only level zero remains. Its missing prefix contributes
			// A*L + C*B2(L) + F*B3(L) in the transposed basis.
			length := b / d
			bill.Mul(A, big.NewInt(length))
			triangleBP(&s, length)
			addBP(C, &s)
			if F.Sign() != 0 {
				term.Mul(&s, big.NewInt(length-2))
				addBP(F, term.Quo(&term, big.NewInt(3)))
			}
			if positive {
				return total.Sub(total, &bill)
			}
			return total.Add(total, &bill)
		}
		positive = !positive
		triangleBP(&s, n)
		sq.Mul(&s, big.NewInt(2*n-1)).Quo(&sq, big.NewInt(3))
	}
}
