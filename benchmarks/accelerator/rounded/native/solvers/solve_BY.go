package main

import (
	"math/big"
	"math/bits"
)

// d is positive. Return the mathematical floor and a nonnegative residue.
func divideBY(a, d int64) (int64, int64) {
	q, r := a/d, a%d
	if r < 0 {
		return q - 1, r + d
	}
	return q, r
}

// 0 <= a,b < d and 1 <= n <= 10^15. The numerator is less than d*n,
// so it fits two words and the quotient fits one signed word.
func heightBY(n, a, b, d int64) int64 {
	hi, lo := bits.Mul64(uint64(a), uint64(n-1))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	if hi+carry == 0 {
		return int64(lo / uint64(d))
	}
	q, _ := bits.Div64(hi+carry, lo, uint64(d))
	return int64(q)
}

// Form u*high + w*low without allocating a new product at each step.
func combineBY(z, high, low, tmp *big.Int, u, w int64) {
	if u == 0 {
		z.Mul(low, big.NewInt(w))
		return
	}
	z.Mul(high, big.NewInt(u))
	if w != 0 {
		z.Add(z, tmp.Mul(low, big.NewInt(w)))
	}
}

// The scaled charge is y*(A+B*x+C*y+D*x²+E*x*y+F*y²).
// Subtract its first difference in y at u*x+v+i over 0 <= x < L.
// The result is another charge with (x,y) replaced by (i,L).
func transposeBY(p, scratch *[6]big.Int, tmp *big.Int, u, v int64, order int) {
	A, B, C := &p[0], &p[1], &p[2]
	if order == 1 {
		A.Neg(A)
		return
	}
	if order == 2 {
		// B starts even and its next value is -2*C.
		B.Rsh(B, 1).Add(B, tmp.Mul(C, big.NewInt(u)))
		A.Add(A, tmp.Mul(C, big.NewInt(2*v+1))).Sub(B, A)
		tmp.Set(B)
		B.Lsh(C, 1).Neg(B)
		C.Neg(tmp)
		return
	}
	D, E, F := &p[3], &p[4], &p[5]
	eps, delta, gamma := &scratch[0], &scratch[1], &scratch[2]
	eps.Mul(F, big.NewInt(3*u)).Add(eps, E)
	delta.Add(E, eps).Mul(delta, big.NewInt(u)).Add(delta, D)
	gamma.Mul(F, big.NewInt(3*v)).Add(gamma, C)
	// Form the constant and linear terms at i=0 in A and B.
	A.Add(A, tmp.Add(C, gamma).Mul(tmp, big.NewInt(v))).Add(A, gamma).Add(A, F)
	B.Add(B, tmp.Mul(C, big.NewInt(2*u))).Add(B, tmp.Mul(eps, big.NewInt(2*v+1)))

	// D,E stay divisible by three. B+E-D before translation stays
	// even, and u*(u-1) is even, so delta-B is divisible by two.
	C.Sub(delta, B).Rsh(C, 1)
	B.Sub(eps, tmp.Lsh(gamma, 1)).Sub(B, tmp.Mul(F, big.NewInt(3)))
	D.Mul(F, big.NewInt(-3))
	E.Neg(eps)
	F.Quo(delta, big.NewInt(-3))
	A.Neg(A).Sub(A, C).Sub(A, F)
}

func solveBY(n, a, b, d int64, c [10]int64) *big.Int {
	total := new(big.Int)
	if n == 0 {
		return total
	}
	if n <= 16 {
		// Numerators fit 16*10^15. Monotonicity bounds every y by
		// the endpoints, so the absolute sum is <= 160*10^6*2048^3.
		y, rem := divideBY(b, d)
		hi, _ := divideBY(a*(n-1)+b, d)
		if y >= -2048 && y <= 2048 && hi >= -2048 && hi <= 2048 {
			// Advance by floor(a/d) and at most one carry, with rem < 2*d.
			step, rise := divideBY(a, d)
			var value int64
			for x := int64(0); x < n; x++ {
				value += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
					y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
				y += step
				rem += rise
				if rem >= d {
					rem -= d
					y++
				}
			}
			return total.SetInt64(value)
		}
	}

	order, scale := 1, int64(1)
	if c[7] != 0 || c[8] != 0 || c[9] != 0 {
		order, scale = 3, 6
	} else if c[4] != 0 || c[5] != 0 {
		order, scale = 2, 2
	}
	// One factor clears every strip denominator. Initial scaled coefficients
	// have magnitude at most 6*10^6. All later coefficients use big.Int.
	var p, m [6]big.Int
	var x [4]big.Int
	var tmp big.Int
	for i, j := range [...]int{2, 4, 5, 7, 8, 9} {
		p[i].SetInt64(scale * c[j])
	}
	first := true
	for {
		// The intercept starts within 10^15 and each new offset lies in
		// [1,2*d) for the old d. Reflection keeps |b| <= 2*10^15.
		// Thus |u| <= 10^15+1, |v| <= 2*10^15 and h < n <= 10^15.
		u, r := divideBY(a, d)
		if 2*r > d {
			// -floor(t/d) = floor((d-1-t)/d). Flip odd powers of y.
			u, r, b = -u-1, d-r, d-1-b
			for _, i := range [...]int{0, 1, 3, 5} {
				p[i].Neg(&p[i])
			}
		}
		v, s := divideBY(b, d)
		h := heightBY(n, r, s, d)
		w := v + h

		x[0].SetInt64(n)
		x[1].Mul(&x[0], big.NewInt(n-1)).Rsh(&x[1], 1)
		if order == 3 || (order == 2 && u != 0) || (first && c[3] != 0) {
			x[2].Mul(&x[1], big.NewInt(2*n-1)).Quo(&x[2], big.NewInt(3))
		}
		if (order == 3 && u != 0) || (first && c[6] != 0) {
			x[3].Mul(&x[1], &x[1])
		}
		if first {
			for i, j := range [...]int{0, 1, 3, 6} {
				if c[j] != 0 {
					total.Add(total, tmp.Mul(&x[i], big.NewInt(scale*c[j])))
				}
			}
			first = false
			if order == 1 && c[2] == 0 {
				return total
			}
		}

		// Evaluate the moments y, xy, y², x²y, xy², y³ at y=u*x+w.
		combineBY(&m[0], &x[1], &x[0], &tmp, u, w)
		count := 1
		if order >= 2 {
			combineBY(&m[1], &x[2], &x[1], &tmp, u, w)
			combineBY(&m[2], &m[1], &m[0], &tmp, u, w)
			count = 3
		}
		if order == 3 {
			combineBY(&m[3], &x[3], &x[2], &tmp, u, w)
			combineBY(&m[4], &m[3], &m[1], &tmp, u, w)
			combineBY(&m[5], &m[4], &m[2], &tmp, u, w)
			count = 6
		}
		for i := 0; i < count; i++ {
			if p[i].Sign() != 0 {
				total.Add(total, tmp.Mul(&p[i], &m[i]))
			}
		}
		if h == 0 {
			break
		}
		transposeBY(&p, &m, &tmp, u, v, order)
		// L(i) = floor((d*i + d-s+r-1)/r). Positive h guarantees
		// 0 < r <= d/2, so at most 50 reductions are needed.
		n, a, b, d = h, d, d-s+r-1, r
	}
	if scale > 1 {
		total.Quo(total, big.NewInt(scale))
	}
	return total
}
