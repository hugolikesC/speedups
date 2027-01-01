package main

import (
	"math/big"
	"math/bits"
)

// divmodG uses a positive divisor and always returns a nonnegative remainder.
func divmodG(x, d int64) (int64, int64) {
	q, r := x/d, x%d
	if r < 0 {
		q--
		r += d
	}
	return q, r
}

// edgeG divides a*x+b by d after normalization. With 0 <= a,b < d
// the quotient is at most x <= 10^15, so the high word is less than d.
func edgeG(a, x, b, d int64) (int64, int64) {
	hi, lo := bits.Mul64(uint64(a), uint64(x))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	hi += carry
	if hi == 0 {
		return int64(lo / uint64(d)), int64(lo % uint64(d))
	}
	q, r := bits.Div64(hi, lo, uint64(d))
	return int64(q), int64(r)
}

// stripsG sums a normalized floor by counting horizontal strips from the
// right. If a*n+b = m*d+r, their widths are floor((d*t+r)/a), 0 <= t < m.
func stripsG(n, a, b, d int64) (uint64, uint64) {
	var hi, lo uint64
	for a != 0 {
		m, r := edgeG(a, n, b, d)
		if m == 0 {
			break
		}
		// Peel off the integer part of the new slope and intercept.
		// (m-1)*d < a*n, so the second factor is below n+2*d.
		// All terms are nonnegative and twice the sum is at most n*(n-1)
		// for the original n. This fits in 100 bits.
		u, v := d/a, r/a
		h, l := bits.Mul64(uint64(m), uint64((m-1)*u+2*v))
		var carry uint64
		lo, carry = bits.Add64(lo, l, 0)
		hi += h + carry
		n, a, b, d = m, d%a, r%a, a
	}
	return hi >> 1, hi<<63 | lo>>1
}

// solveG sums a cubic in x and y = floor((a*x+b)/d) over 0 <= x < n.
// Coefficients follow increasing total degree, then increasing power of y.
func solveG(n, a, b, d int64, c [10]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	cubic := c[7] != 0 || c[8] != 0 || c[9] != 0
	linearY := !cubic && c[4] == 0 && c[5] == 0
	affine := linearY && c[3] == 0 && c[6] == 0
	if n <= 128 && (!affine || n <= 8) {
		// The numerator is bounded by 128*10^15. Monotonicity bounds
		// every |y| by 1900 if both endpoints pass, so even the sum of
		// absolute monomials is at most 128*10*10^6*1900^3 < 2^63.
		end, limit := a*(n-1)+b, 1900*d
		if -limit <= b && b <= limit && -limit <= end && end <= limit {
			var sum int64
			for x := int64(0); x < n; x++ {
				y, _ := divmodG(a*x+b, d)
				sum += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
					y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
			}
			return big.NewInt(sum)
		}
	}

	var slope, offset int64
	var hi, lo uint64
	if linearY {
		if c[2] != 0 {
			var r, t int64
			slope, r = divmodG(a, d)
			offset, t = divmodG(b, d)
			hi, lo = stripsG(n, r, t, d)
		}
		// For these affine costs T <= 5*10^11, and 0 <= strips <= T.
		// The absolute sum is at most 10^6*(n + 12*T + 10^6*n) < 2^63.
		if affine && n <= 1_000_000 &&
			-10 <= slope && slope <= 10 && -1_000_000 <= offset && offset <= 1_000_000 {
			t := n * (n - 1) / 2
			return big.NewInt(c[0]*n + c[1]*t + c[2]*(slope*t+offset*n+int64(lo)))
		}
	}

	// Keep temporary storage local. Only the small scalar factors use int64.
	total := new(big.Int)
	var factor, product, tri, s, p big.Int
	mulG := func(z, x *big.Int, k int64) {
		z.Mul(x, factor.SetInt64(k))
	}
	addG := func(z, x *big.Int, k int64) {
		if k == 0 || x.Sign() == 0 {
			return
		}
		switch k {
		case 1:
			z.Add(z, x)
		case -1:
			z.Sub(z, x)
		default:
			mulG(&product, x, k)
			z.Add(z, &product)
		}
	}
	triangleG := func(n int64) {
		mulG(&tri, tri.SetInt64(n), n-1)
		tri.Rsh(&tri, 1)
	}

	// Sum the terms independent of y once.
	triangleG(n)
	if c[0] != 0 {
		mulG(total, total.SetInt64(c[0]), n)
	}
	if c[1] != 0 || c[6] != 0 {
		s.SetInt64(c[1])
		addG(&s, &tri, c[6])
		total.Add(total, p.Mul(&s, &tri))
	}
	if c[3] != 0 {
		mulG(&s, &tri, 2*n-1)
		s.Quo(&s, factor.SetInt64(3))
		addG(total, &s, c[3])
	}
	if linearY {
		if c[2] != 0 {
			s.SetUint64(lo)
			if hi != 0 {
				p.SetUint64(hi)
				s.Add(&s, p.Lsh(&p, 64))
			}
			addG(&s, &tri, slope)
			addG(&s, p.SetInt64(offset), n)
			addG(total, &s, c[2])
		}
		return total
	}

	// Scale by six. The remaining polynomial is
	// A*y + 6B*x*y + 3C*y^2 + 6D*x^2*y + 6E*x*y^2 + 2F*y^3.
	mulG(total, total, 6)
	var A, B, C, D, E, F, b1, d1, e1 big.Int
	A.SetInt64(6 * c[2])
	B.SetInt64(c[4])
	C.SetInt64(2 * c[5])
	D.SetInt64(c[7])
	E.SetInt64(c[8])
	F.SetInt64(3 * c[9])
	for {
		// The new numerator offset is below 2*10^15 after each swap.
		// Thus |u| <= 10^15, |v| <= 2*10^15 and |w| <= 3*10^15.
		u, r := divmodG(a, d)
		v, t := divmodG(b, d)
		h, _ := edgeG(r, n-1, t, d)
		w := v + h

		// Sum along the top edge y = u*x+w. Start with the constant.
		if w != 0 {
			mulG(&s, &C, 3)
			addG(&s, &F, 2*w)
			mulG(&s, &s, w)
			s.Add(&s, &A)
			mulG(&s, &s, w)
			addG(total, &s, n)
		}
		if n == 1 {
			break
		}
		b1.Set(&B)
		addG(&b1, &C, u)
		if cubic {
			e1.Set(&E)
			addG(&e1, &F, u)
			d1.Set(&D)
			addG(&d1, p.Add(&E, &e1), u)
		}

		// Factor tri out of the linear, quadratic and cubic power sums.
		// With y = u*x+w the coefficient of x^2 is
		// 3*(u*(B+b1)+2*w*d1). Its contribution uses (2*n-1)*tri.
		s.SetInt64(0)
		if u != 0 {
			if cubic {
				p.Add(&E, &e1)
				p.Add(&p, &E)
				mulG(&p, &p, u)
				addG(&p, &D, 3)
				s.Mul(&p, &tri)
				s.Lsh(&s, 1)
			}
			addG(&s, p.Add(&B, &b1), 2*n-1)
			s.Add(&s, &A)
			mulG(&s, &s, u)
		}
		if w != 0 {
			if cubic {
				p.Set(&b1)
				addG(&p, &e1, w)
				mulG(&p, &p, 6)
				addG(&p, &d1, 4*n-2)
				addG(&s, &p, w)
			} else {
				addG(&s, &b1, 6*w)
			}
		}
		total.Add(total, p.Mul(&s, &tri))
		if h == 0 {
			break
		}

		// For each level j < h, subtract the single-step increase from
		// y = u*x+v+j over 0 <= x < L, where L = ceil((d*(j+1)-t)/r).
		// The signed prefix sum has the same scaled form in (j,L).
		// In particular, the increase in the x^2 term is 6*d1*x^2,
		// giving -d1*L*(L-1)*(2*L-1) after summing and subtracting.
		k := 2*v + 1
		A.Neg(&A)
		addG(&A, &C, -3*k)
		if cubic {
			addG(&b1, &e1, k)
			A.Sub(&A, &d1)
			mulG(&p, &F, 6*v)
			addG(&A, &p, -v-1)
			addG(&A, &F, -2)
			B.Sub(&e1, &C)
			addG(&B, &F, -k)
			C.Sub(&d1, &b1)
			D.Neg(&F)
			E.Neg(&e1)
			F.Neg(&d1)
		} else {
			B.Neg(&C)
			C.Neg(&b1)
		}
		addG(&A, &b1, 3)
		// Positive height implies 0 < r < d, giving Euclidean descent.
		n, a, b, d = h, d, d-t+r-1, r
		triangleG(n)
	}
	return total.Quo(total, factor.SetInt64(6))
}
