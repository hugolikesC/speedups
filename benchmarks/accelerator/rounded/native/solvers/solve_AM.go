package main

import (
	"math/big"
	"math/bits"
)

// The coefficients represent the scaled remaining summand in the form
// y * (p + q*x + 3*r*x*x + y*(s + 3*t*x + u*y)).
// A scale of six for nonlinear terms clears all prefix sum denominators.
type polyAM struct {
	p, q, r, s, t, u *big.Int
}

type scratchAM struct {
	power                               [4]big.Int
	factor, product, span, inner, coeff big.Int
}

// Add k*x to z using the same two temporary integers throughout the call.
func (w *scratchAM) addAM(z, x *big.Int, k int64) {
	if k == 0 || x.Sign() == 0 {
		return
	}
	switch k {
	case 1:
		z.Add(z, x)
	case -1:
		z.Sub(z, x)
	default:
		z.Add(z, w.product.Mul(x, w.factor.SetInt64(k)))
	}
}

func (w *scratchAM) powersAM(n int64, degree int) {
	s := &w.power
	s[0].SetInt64(n)
	s[1].Mul(&s[0], w.factor.SetInt64(n-1))
	s[1].Rsh(&s[1], 1)
	if degree >= 2 {
		s[2].Mul(&s[1], w.factor.SetInt64(2*n-1))
		s[2].Quo(&s[2], w.factor.SetInt64(3))
	}
	if degree == 3 {
		s[3].Mul(&s[1], &s[1])
	}
}

// Add the sum of coefficient * x^i * (m*x+k).
func (w *scratchAM) termAM(z, coefficient *big.Int, i int, m, k int64) {
	if coefficient.Sign() == 0 {
		return
	}
	w.span.SetInt64(0)
	w.addAM(&w.span, &w.power[i], k)
	w.addAM(&w.span, &w.power[i+1], m)
	z.Add(z, w.product.Mul(&w.span, coefficient))
}

// Charge the entire interval at the highest residual level.
func (w *scratchAM) lineAM(z *big.Int, f *polyAM, degree int, m, k int64) {
	if m == 0 && k == 0 {
		return
	}
	if degree == 1 {
		w.termAM(z, f.p, 0, m, k)
		return
	}
	w.inner.Set(f.s)
	w.addAM(&w.inner, f.u, k)
	w.coeff.Set(f.p)
	w.addAM(&w.coeff, &w.inner, k)
	w.termAM(z, &w.coeff, 0, m, k)

	w.coeff.Set(f.q)
	w.addAM(&w.coeff, &w.inner, m)
	if degree == 3 {
		w.inner.SetInt64(0)
		w.addAM(&w.inner, f.t, 3)
		w.addAM(&w.inner, f.u, m)
		w.addAM(&w.coeff, &w.inner, k)
	}
	w.termAM(z, &w.coeff, 1, m, k)
	if degree == 3 {
		w.coeff.SetInt64(0)
		w.addAM(&w.coeff, f.r, 3)
		w.addAM(&w.coeff, &w.inner, m)
		w.termAM(z, &w.coeff, 2, m, k)
	}
}

func (w *scratchAM) transposeAM(f *polyAM, m, v int64) {
	// Substitute m*x+v+y for y, ignoring terms independent of y.
	w.addAM(f.p, f.s, v)
	w.addAM(f.s, f.u, 3*v)
	w.addAM(f.p, f.s, v)
	w.addAM(f.q, f.s, 2*m)
	w.addAM(f.q, f.t, 6*v)
	w.addAM(f.r, f.t, m)
	w.addAM(f.t, f.u, m)
	w.addAM(f.r, f.t, m)

	// Sum F(x,j+1)-F(x,j) over x < L. The result has the same
	// form in (j,L). The numerator q+3*(t-r) starts even and the
	// substitution preserves parity since m*(1-m) is even.
	w.addAM(f.q, f.t, 3)
	w.addAM(f.q, f.r, -3)
	f.q.Rsh(f.q, 1)
	f.p.Add(f.p, f.s)
	f.p.Add(f.p, f.u)
	f.p.Sub(f.p, f.q)
	f.p.Sub(f.p, f.r)
	f.s.Lsh(f.s, 1)
	w.addAM(f.s, f.u, 3)
	w.addAM(f.s, f.t, -3)
	f.q, f.s = f.s, f.q
	f.r, f.u = f.u, f.r
	// Now q+3*(t-r) is twice the substituted s.
}

func divmodAM(x, d int64) (int64, int64) {
	q, r := x/d, x%d
	if r < 0 {
		return q - 1, r + d
	}
	return q, r
}

// After reduction, 0 <= a*(n-1)+b < n*d <= 10^30. The quotient
// is below n, so the high word is strictly smaller than d.
func heightAM(n, a, b, d int64) int64 {
	hi, lo := bits.Mul64(uint64(a), uint64(n-1))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	hi += carry
	if hi == 0 {
		return int64(lo / uint64(d))
	}
	h, _ := bits.Div64(hi, lo, uint64(d))
	return int64(h)
}

func absAM(x int64) int64 {
	if x < 0 {
		return -x
	}
	return x
}

func solveAM(n, a, b, d int64, c [10]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	// Both sides of the guard fit int64. It bounds |x| and |y| by
	// 2048, hence all partial sums by 32*10*10^6*2048^3 < 2^63.
	if n <= 32 && absAM(a)*(n-1)+absAM(b) <= 2048*d {
		// Advance the quotient using one carry. The remainder sum
		// is below 2*d and the integer step has magnitude at most 10^15.
		step, r := divmodAM(a, d)
		y, rem := divmodAM(b, d)
		var sum int64
		for x := int64(0); x < n; x++ {
			sum += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
				y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
			y += step
			rem += r
			if rem >= d {
				rem -= d
				y++
			}
		}
		return big.NewInt(sum)
	}

	degree := 1
	if c[7]|c[8]|c[9] != 0 {
		degree = 3
	} else if c[4]|c[5] != 0 {
		degree = 2
	}
	var w scratchAM
	z := new(big.Int)
	firstDegree := degree
	if c[6] != 0 {
		firstDegree = 3
	} else if c[3] != 0 && firstDegree < 2 {
		firstDegree = 2
	}
	w.powersAM(n, firstDegree)
	w.addAM(z, &w.power[0], c[0])
	w.addAM(z, &w.power[1], c[1])
	w.addAM(z, &w.power[2], c[3])
	w.addAM(z, &w.power[3], c[6])
	if degree == 1 && c[2] == 0 {
		return z
	}
	scale := int64(1)
	if degree > 1 {
		scale = 6
		z.Mul(z, w.factor.SetInt64(scale))
	}
	f := polyAM{big.NewInt(scale * c[2]), big.NewInt(6 * c[4]), big.NewInt(2 * c[7]),
		big.NewInt(6 * c[5]), big.NewInt(2 * c[8]), big.NewInt(6 * c[9])}

	// Subsequent intercepts are at most 1.5*d for the old divisor.
	// Thus |m|, |v| <= 2*10^15 and |v+h| <= 3*10^15. All scalar
	// multipliers fit in int64, even after multiplying v by six.
	for {
		m, ar := divmodAM(a, d)
		v, br := divmodAM(b, d)
		if 2*ar > d {
			// floor((d-1-z)/d) = -floor(z/d), including exact ties.
			m, ar, v, br = -m-1, d-ar, -v, d-1-br
			f.p.Neg(f.p)
			f.q.Neg(f.q)
			f.r.Neg(f.r)
			f.u.Neg(f.u)
		}
		h := heightAM(n, ar, br, d)
		w.lineAM(z, &f, degree, m, v+h)
		if h == 0 {
			break
		}
		// The excess for strip j occupies the first L positions,
		// L = floor((d*j + d-br+ar-1)/ar). Reverse both signs so
		// the next addition subtracts this excess from z/scale.
		if degree > 1 {
			w.transposeAM(&f, m, v)
		}
		z.Neg(z)
		scale = -scale
		n, a, b, d = h, d, d-br+ar-1, ar
		w.powersAM(n, degree)
	}
	switch scale {
	case 1:
		return z
	case -1:
		return z.Neg(z)
	default:
		return z.Quo(z, w.factor.SetInt64(scale))
	}
}
