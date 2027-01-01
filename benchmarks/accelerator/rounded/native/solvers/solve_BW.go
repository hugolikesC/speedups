package main

import (
	"math/big"
	"math/bits"
)

// d is positive. The small direct loop has |a*x+b| <= 16*10^15.
// Dividends in the reductions have magnitude at most 2*10^15.
func divmodBW(a, d int64) (int64, int64) {
	q, r := a/d, a%d
	if r < 0 {
		return q - 1, r + d
	}
	return q, r
}

// Divide a*x+b after normalization. Its value is below 2^100 and
// 0 <= a,b < d imply the quotient is at most x <= 10^15.
func heightBW(a, x, b, d int64) (int64, int64) {
	hi, lo := bits.Mul64(uint64(a), uint64(x))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	q, r := bits.Div64(hi+carry, lo, uint64(d))
	return int64(q), int64(r)
}

// Exchange axes in reverse level order when only the sum of y is needed.
func floorsBW(n, a, b, d int64) *big.Int {
	// In the small path the first doubled charge is below 4.1*10^18.
	// Later charges are nonnegative and together count at most n*(n-1)/2
	// points of the original residual staircase, since floor((r*x+s)/d) <= x.
	small := n <= 2_000_000 && max(a, -a, b, -b) <= 1_000_000
	var count int64
	var total, batch big.Int
	for n > 0 {
		u, r := divmodBW(a, d)
		v, s := divmodBW(b, d)
		if small {
			count += n * (u*(n-1) + 2*v) / 2
		} else if u != 0 || v != 0 {
			batch.Mul(big.NewInt(u), big.NewInt(n-1)).Add(&batch, big.NewInt(2*v))
			// n*(u*(n-1)+2*v) is even, including for negative u or v.
			batch.Mul(&batch, big.NewInt(n)).Rsh(&batch, 1)
			total.Add(&total, &batch)
		}
		n, b = heightBW(r, n, s, d)
		a, d = d, r
	}
	if small {
		total.SetInt64(count)
	}
	return &total
}

func solveBW(n, a, b, d int64, c [10]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	// Both the numerator bound and 3200*d fit int64. All terms together
	// are bounded by 16*10*10^6*3200^3, strictly less than 2^63.
	if n <= 16 && max(a, -a)*(n-1)+max(b, -b) <= 3200*d {
		var total int64
		for x := int64(0); x < n; x++ {
			y, _ := divmodBW(a*x+b, d)
			total += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
				y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
		}
		return big.NewInt(total)
	}
	if n == 1 {
		y, _ := divmodBW(b, d)
		Y := big.NewInt(y)
		t := big.NewInt(c[9])
		t.Mul(t, Y).Add(t, big.NewInt(c[5]))
		t.Mul(t, Y).Add(t, big.NewInt(c[2]))
		return t.Mul(t, Y).Add(t, big.NewInt(c[0]))
	}

	cubic := c[7] != 0 || c[8] != 0 || c[9] != 0
	mixed := cubic || c[4] != 0 || c[5] != 0
	var total, tmp, x0, x1, x2, x3 big.Int
	// Scratch is local to one solve and never aliases an operand.
	addBW := func(dst, v *big.Int, k int64) {
		if k != 0 && v.Sign() != 0 {
			dst.Add(dst, tmp.Mul(v, big.NewInt(k)))
		}
	}
	powersBW := func() {
		x0.SetInt64(n)
		if n <= 2_000_000 {
			s := n * (n - 1) / 2
			x1.SetInt64(s)
			x2.SetInt64(s * (2*n - 1) / 3) // Product below 8*10^18.
		} else {
			x1.Mul(&x0, big.NewInt(n-1)).Rsh(&x1, 1)
			x2.Mul(&x1, big.NewInt(2*n-1)).Quo(&x2, big.NewInt(3))
		}
	}
	if mixed || c[1] != 0 || c[3] != 0 || c[6] != 0 {
		powersBW()
	} else {
		x0.SetInt64(n)
	}
	addBW(&total, &x0, c[0])
	addBW(&total, &x1, c[1])
	addBW(&total, &x2, c[3])
	if c[6] != 0 {
		addBW(&total, x3.Mul(&x1, &x1), c[6])
	}
	if !mixed {
		if c[2] != 0 {
			addBW(&total, floorsBW(n, a, b, d), c[2])
		}
		return &total
	}

	// Six times the remaining charge uses the basis
	// y, 2xy, y², 6x²y, 6xy², 2y³. Strip exchange preserves integer
	// coefficients in this basis, so only the final total needs division.
	// Accumulate D and E directly in total, A and C in single, B and F in twice.
	A, B, C := big.NewInt(6*c[2]), big.NewInt(3*c[4]), big.NewInt(6*c[5])
	D, E, F := big.NewInt(c[7]), big.NewInt(c[8]), big.NewInt(3*c[9])
	var single, twice, y, xy, yy, xxy, xyy, yyy big.Int
	var e, g, w, nextC big.Int
	productBW := func(dst, coefficient, moment *big.Int) {
		if coefficient.Sign() != 0 {
			dst.Add(dst, tmp.Mul(coefficient, moment))
		}
	}
	for {
		u, r := divmodBW(a, d)
		v, s := divmodBW(b, d)
		// If the remainder is large, evaluate in -y and negate the
		// odd powers of y. The d-1 adjustment preserves exact ties.
		// Either way the new denominator is at most half the old one.
		if 2*r > d {
			u, v, r, s = -u-1, -v, d-r, d-1-s
			A.Neg(A)
			B.Neg(B)
			if cubic {
				D.Neg(D)
				F.Neg(F)
			}
		}
		h, _ := heightBW(r, n-1, s, d)
		k := v + h
		// First charge the affine upper line Y = u*x + k.
		if u != 0 || k != 0 {
			lineBW := func(dst, high, low *big.Int) {
				dst.Mul(high, big.NewInt(u))
				addBW(dst, low, k)
			}
			lineBW(&y, &x1, &x0)
			lineBW(&xy, &x2, &x1)
			lineBW(&yy, &xy, &y)
			productBW(&single, A, &y)
			productBW(&twice, B, &xy)
			productBW(&single, C, &yy)
			if cubic {
				lineBW(&xxy, x3.Mul(&x1, &x1), &x2)
				lineBW(&xyy, &xxy, &xy)
				lineBW(&yyy, &xyy, &yy)
				productBW(&total, D, &xxy)
				productBW(&total, E, &xyy)
				productBW(&twice, F, &yyy)
			}
		}
		if h == 0 {
			break
		}
		// Subtract the difference across each level t+1 on its missing
		// prefix of length L = floor((d*t + d-s+r-1)/r). Prefix summation
		// replaces (x,y) by (t,L). All evolving coefficients stay wide.
		if cubic {
			e.Set(E)
			addBW(&e, F, u)
			g.Add(E, &e).Mul(&g, big.NewInt(u)).Add(&g, D)
			w.Set(C)
			addBW(&w, F, 6*v)
			nextC.Sub(&g, &e).Mul(&nextC, big.NewInt(3)).Sub(&nextC, B)
			addBW(&nextC, C, -u)
			addBW(&nextC, &e, -6*v)
			A.Neg(A).Sub(A, &nextC)
			addBW(A, &g, 2)
			addBW(A, F, -2)
			addBW(A, C, -v)
			addBW(A, &w, -v-1)
			B.Sub(&e, F).Mul(B, big.NewInt(3)).Sub(B, &w)
			C.Set(&nextC)
			D.Neg(F)
			E.Neg(&e)
			F.Neg(&g)
		} else {
			addBW(B, C, u)
			A.Sub(B, A)
			addBW(A, C, -2*v-1)
			B, C = C, B
			B.Neg(B)
			C.Neg(C)
		}
		// h>0 implies 0<r<d. The next offset is below 2*d.
		// Hence |u|, |v| <= 2*10^15 and |v+h| <= 3*10^15.
		n, a, b, d = h, d, d-s+r-1, r
		if n == 1 {
			// Only t=0 remains, so the charge is L*(A+L*(C+2*F*L)).
			L := b / d
			addBW(C, F, 2*L)
			addBW(A, C, L)
			addBW(&single, A, L)
			break
		}
		powersBW()
	}
	twice.Lsh(&twice, 1)
	single.Add(&single, &twice).Quo(&single, big.NewInt(6))
	return total.Add(&total, &single)
}
