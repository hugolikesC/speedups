package main

import (
	"math/big"
	"math/bits"
)

func splitCR(x, d int64) (q, r int64) {
	q, r = x/d, x%d
	if r < 0 {
		q--
		r += d
	}
	return
}

// Both residues are below d. The numerator is below d*(x+1) and
// fits in 100 bits. The quotient is at most x, so Div64 is exact.
func heightCR(a, x, b, d int64) (int64, int64) {
	hi, lo := bits.Mul64(uint64(a), uint64(x))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	q, r := bits.Div64(hi+carry, lo, uint64(d))
	return int64(q), int64(r)
}

// Set out to k*x + base. The base must be distinct from out.
func affineCR(out, x *big.Int, k int64, base *big.Int) {
	switch {
	case k == 0 || x.Sign() == 0:
		out.Set(base)
	case k == 1:
		out.Add(base, x)
	case k == -1:
		out.Sub(base, x)
	default:
		out.Mul(x, big.NewInt(k))
		out.Add(out, base)
	}
}

// Sum the first powers of x. The small products are below 9e18
// for the pair count and below 2e18 for the square sum numerator.
func powersCR(s *[4]big.Int, n int64, degree int) {
	s[0].SetInt64(n)
	if degree < 1 {
		return
	}
	if n <= 3000000000 {
		s[1].SetInt64(n * (n - 1) / 2)
	} else {
		s[1].Mul(&s[0], big.NewInt(n-1))
		s[1].Rsh(&s[1], 1)
	}
	if degree < 2 {
		return
	}
	if n <= 1000000 {
		s[2].SetInt64(n * (n - 1) * (2*n - 1) / 6)
	} else {
		s[2].Mul(&s[1], big.NewInt(2*n-1))
		s[2].Quo(&s[2], big.NewInt(3))
	}
	if degree == 3 {
		s[3].Mul(&s[1], &s[1])
	}
}

// When only y is needed, reverse the occupied levels. Their widths
// form another floor sequence with numerator d*x + (a*n+b)%d.
func linearCR(n, a, b, d int64, sum *big.Int) {
	sum.SetInt64(0)
	var t big.Int
	for n > 0 {
		u, rem := splitCR(a, d)
		v, off := splitCR(b, d)
		if u != 0 || v != 0 {
			t.Mul(big.NewInt(u), big.NewInt(n-1))
			t.Add(&t, big.NewInt(2*v))
			t.Mul(&t, big.NewInt(n))
			sum.Add(sum, &t)
		}
		if rem == 0 {
			break
		}
		n, b = heightCR(rem, n, off, d)
		a, d = d, rem
	}
	sum.Rsh(sum, 1)
}

func solveCR(n, a, b, d int64, c [10]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}

	// Monotonicity bounds every y by the two endpoints. The last
	// numerator is at most 64e15 in magnitude. With x < 2^6 the limits
	// below bound each active monomial by 2^33. All partial sums fit
	// because 64*10*1e6*2^33 < 2^63.
	if n <= 64 {
		y, rem := splitCR(b, d)
		last, _ := splitCR(a*(n-1)+b, d)
		limit := int64(1 << 11)
		if c[9] == 0 {
			switch {
			case c[8] != 0:
				limit = 1 << 13
			case c[5] != 0:
				limit = 1 << 16
			default:
				limit = 1 << 21
			}
		}
		if y >= -limit && y <= limit && last >= -limit && last <= limit {
			step, inc := splitCR(a, d)
			var total int64
			for x := int64(0); x < n; x++ {
				total += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
					y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
				y += step
				rem += inc
				if rem >= d {
					y++
					rem -= d
				}
			}
			return big.NewInt(total)
		}
		if n == 1 {
			sum := big.NewInt(c[9])
			for _, k := range [...]int64{c[5], c[2], c[0]} {
				affineCR(sum, sum, y, big.NewInt(k))
			}
			return sum
		}
	}

	return reduceCR(n, a, b, d, c)
}

// Keep the larger scratch space out of the small direct calculation.
func reduceCR(n, a, b, d int64, c [10]int64) *big.Int {
	sum := new(big.Int)
	cubic := c[7] != 0 || c[8] != 0 || c[9] != 0
	mixed := cubic || c[4] != 0 || c[5] != 0
	// On the first step the nearest integral slope may be zero.
	// A horizontal upper edge needs only the explicit powers of x.
	horizontal := -d < 2*a && 2*a <= d
	degree := 0
	switch {
	case c[6] != 0 || cubic && !horizontal:
		degree = 3
	case c[3] != 0 || c[7] != 0 || mixed && !horizontal:
		degree = 2
	case c[1] != 0 || c[4] != 0 || c[8] != 0:
		degree = 1
	}

	var s [4]big.Int
	var t, w big.Int
	powersCR(&s, n, degree)
	for i, k := range [...]int64{c[0], c[1], c[3], c[6]} {
		if k != 0 {
			sum.Add(sum, t.Mul(&s[i], big.NewInt(k)))
		}
	}
	if !mixed {
		if c[2] != 0 {
			linearCR(n, a, b, d, &w)
			sum.Add(sum, t.Mul(&w, big.NewInt(c[2])))
		}
		return sum
	}

	// Keep six times the residual cost in the form
	// P = y*(A + B*x + 3*C*x² + y*(D + 3*E*x + F*y)).
	// All coefficient products and accumulated costs use big integers.
	var A, B, C, D, E, F big.Int
	A.SetInt64(6 * c[2])
	B.SetInt64(6 * c[4])
	C.SetInt64(2 * c[7])
	D.SetInt64(6 * c[5])
	E.SetInt64(2 * c[8])
	F.SetInt64(6 * c[9])
	three, six := big.NewInt(3), big.NewInt(6)
	sum.Mul(sum, six)
	var g, j, k, e, slope big.Int
	degree = 2
	if cubic {
		degree = 3
	}
	for {
		// A transformed intercept is below 2e15. After normalization
		// |u| <= 1e15+1 and |v| <= 2e15. All linear factors below
		// are bounded in magnitude by 12e15+3.
		u, rem := splitCR(a, d)
		v, off := splitCR(b, d)
		a, b = rem, off
		if 2*a > d {
			// Reflect y to -y so the next denominator at least halves.
			u, a, v, b = -u-1, d-a, -v, d-1-b
			A.Neg(&A)
			B.Neg(&B)
			C.Neg(&C)
			F.Neg(&F)
		}
		h, _ := heightCR(a, n-1, b, d)
		r := v + h
		if u != 0 || r != 0 {
			// The upper edge is P(x,u*x+r) = (u*x+r)*(g+j*x+k*x²).
			if cubic {
				affineCR(&g, &F, r, &D)
				affineCR(&g, &g, r, &A)
				affineCR(&j, &F, 2*r, &D)
				affineCR(&t, &E, 3*r, &B)
				affineCR(&j, &j, u, &t)
				t.Mul(&E, three)
				affineCR(&k, &F, u, &t)
				t.Mul(&C, three)
				affineCR(&k, &k, u, &t)
			} else {
				affineCR(&g, &D, r, &A)
				affineCR(&j, &D, u, &B)
			}
			for i, factor := range [...]*big.Int{&g, &j, &k} {
				if factor.Sign() == 0 {
					continue
				}
				t.Mul(&s[i], big.NewInt(r))
				affineCR(&w, &s[i+1], u, &t)
				sum.Add(sum, t.Mul(&w, factor))
			}
		}
		if h == 0 {
			break
		}

		// Subtract the prefix of P(x,u*x+v+z+1)-P(x,u*x+v+z)
		// before each level z+1. The new variables are z and the
		// prefix length L = floor((d*z+d-b+a-1)/a).
		twice := 2*v + 1
		affineCR(&g, &D, twice, &A)
		if cubic {
			t.Mul(&F, big.NewInt(v))
			affineCR(&w, &t, 3*(v+1), &F)
			g.Add(&g, &w)
			t.Lsh(&D, 1)
			affineCR(&slope, &F, 3*twice, &t)
			affineCR(&e, &F, u, &E)
			t.Add(&E, &e)
			affineCR(&k, &t, u, &C)
			affineCR(&t, &E, 3*twice, &B)
			affineCR(&j, &slope, u, &t)
			// The difference is g+j*x+3*k*x²+slope*z+6*e*x*z+3*F*z².
			// j-3*k has the parity of B+E-C since u*(u-1) is even.
			// B+E-C starts even and becomes 2*e-slope+F, also even.
			j.Sub(&j, t.Mul(&k, three))
			j.Rsh(&j, 1)
			A.Add(&j, &k)
			A.Sub(&A, &g)
			B.Sub(t.Mul(&e, three), &slope)
			C.Neg(&F)
			E.Neg(&e)
			F.Neg(&k)
		} else {
			t.Rsh(&B, 1)
			affineCR(&j, &D, u, &t)
			A.Sub(&j, &g)
			B.Lsh(&D, 1)
			B.Neg(&B)
		}
		D.Neg(&j)
		n, a, b, d = h, d, d-b+a-1, a
		if n == 1 {
			// Only the z=0 strip remains and its length is positive.
			length := b / d
			affineCR(&g, &F, length, &D)
			affineCR(&g, &g, length, &A)
			sum.Add(sum, t.Mul(&g, big.NewInt(length)))
			break
		}
		powersCR(&s, n, degree)
	}
	return sum.Quo(sum, six)
}
