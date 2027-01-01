package main

import (
	"math/big"
	"math/bits"
)

// floorR returns a nonnegative remainder even for a negative intercept.
func floorR(x, d int64) (int64, int64) {
	q, r := x/d, x%d
	if r < 0 {
		return q - 1, r + d
	}
	return q, r
}

// Evaluate (a*x+b)/d for 0<=a,b<d and 0<=x<=10^15. The numerator is
// less than d*(x+1), hence below 2^100. The quotient fits in 50 bits.
func ratioR(a, x, b, d int64) (int64, int64) {
	hi, lo := bits.Mul64(uint64(a), uint64(x))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	if hi+carry == 0 {
		return int64(lo / uint64(d)), int64(lo % uint64(d))
	}
	q, r := bits.Div64(hi+carry, lo, uint64(d))
	return int64(q), int64(r)
}

// Remove u*x+v, optionally negating y so the residual slope is at most
// one half. The complement d-1-b preserves exact multiples. The upper
// line u*x+v+h covers all strips. Strip j is missing on the prefix of
// length floor((d*j+nextB)/nextD). Positive h implies 0 < nextD <= d/2.
func levelR(n, a, b, d int64) (u, v, h, nextB, nextD int64, flip bool) {
	u, a = floorR(a, d)
	v, b = floorR(b, d)
	if 2*a > d {
		flip = true
		u, v, a, b = -u-1, -v, d-a, d-1-b
	}
	h, _ = ratioR(a, n-1, b, d)
	return u, v, h, d - b + a - 1, a, flip
}

func absR(x int64) int64 {
	if x < 0 {
		return -x
	}
	return x
}

// Test a bound on six times the whole answer. Endpoints suffice since y
// is monotone. For n <= 8192 the endpoint numerator fits in 8.192e18.
// The polynomial bound is below 2.21e18 for x,y <= 8192.
func fitsR(n, a, b, d int64, c *[10]int64) bool {
	if n > 8192 {
		return false
	}
	x := n - 1
	end := a*x + b
	// With both endpoints in [-512,512], 6*10*10^6*512^4 < 2^63.
	if n <= 512 && min(b, end) >= -512*d && max(b, end) < 513*d {
		return true
	}
	left, _ := floorR(b, d)
	right, _ := floorR(end, d)
	y := max(absR(left), absR(right))
	if y > 8192 {
		return false
	}
	bound := absR(c[0]) + x*(absR(c[1])+x*(absR(c[3])+x*absR(c[6]))) +
		y*(absR(c[2])+x*(absR(c[4])+x*absR(c[7]))+
			y*(absR(c[5])+x*absR(c[8])+y*absR(c[9])))
	return bound <= (1<<63-1)/(6*n)
}

// Halve an even factor before reducing the product modulo 2^64.
func chooseR(x int64) uint64 {
	if x&1 == 0 {
		return uint64(x/2) * uint64(x-1)
	}
	return uint64(x) * uint64((x-1)/2)
}

// All polynomial arithmetic here is in Z/(2^64). Only exact scalar
// quantities are divided. The power sums have n<=8192 so t*(2*n-1)
// is below 2^40. fitsR guarantees a unique signed value before /6.
func wordR(n, a, b, d int64, c *[10]int64, k [6]int64) *big.Int {
	A, B, C := uint64(k[0]), uint64(k[1]), uint64(k[2])
	D, E, F := uint64(k[3]), uint64(k[4]), uint64(k[5])
	t := uint64(n * (n - 1) / 2)
	s := t * uint64(2*n-1) / 3
	total := 6 * (uint64(c[0])*uint64(n) + uint64(c[1])*t + uint64(c[3])*s + uint64(c[6])*t*t)
	sign := uint64(1)
	for A|B|C|D|E|F != 0 {
		i, j, h, nb, nd, flip := levelR(n, a, b, d)
		if flip {
			A, B, C, D, F = C-A-F, E-B, C-2*F, -D, -F
		}
		u, v, w := uint64(i), uint64(j), uint64(j+h)
		base, slope := 3*C+(w-2)*F, 3*E+u*F
		p := 6*A + (w-1)*base
		q := 6*B - 3*D + u*base + (w-1)*slope
		r := 3*D + u*slope
		total += sign * (p*(w*uint64(n)+u*t) + q*(w*t+u*s) + r*(w*s+u*t*t))
		if h == 0 {
			break
		}
		A, B, C, D, E, F = A+C*v+F*chooseR(j), C+F*v,
			B+C*u+E*(u+v)+F*(u*v+chooseR(i)), F, E+F*u, D+u*(2*E+F*u)
		n, a, b, d = h, d, nb, nd
		t = uint64(n * (n - 1) / 2)
		s = t * uint64(2*n-1) / 3
		sign = -sign
	}
	return big.NewInt(int64(total) / 6)
}

// Add a scaled term without overwriting its input.
func addR(dst, x *big.Int, factor int64, tmp *big.Int) {
	if factor != 0 && x.Sign() != 0 {
		tmp.Mul(x, big.NewInt(factor))
		dst.Add(dst, tmp)
	}
}

// Sum the nonnegative residual staircase for a linear charge. For m,r
// from divmod(a*n+b,d), strip m-j has width floor((d*j+r)/a).
// After the swap the integer part u*j+v is bounded by that width,
// hence by the previous n. The next d is a Euclidean remainder.
// Twice the sum is at most 2*n^2 < 2^101, so two words suffice.
func residualR(dst, tmp *big.Int, n, a, b, d int64) {
	var high, low uint64
	for a != 0 {
		m, r := ratioR(a, n, b, d)
		if m == 0 {
			break
		}
		u, v := d/a, r/a
		hi, lo := bits.Mul64(uint64(m), uint64(u*(m-1)+2*v))
		var carry uint64
		low, carry = bits.Add64(low, lo, 0)
		high += hi + carry
		n, a, b, d = m, d%a, r%a, a
	}
	dst.SetUint64(high).Lsh(dst, 64)
	dst.Add(dst, tmp.SetUint64(low)).Rsh(dst, 1)
}

// The large path uses arbitrary precision for every coefficient and
// polynomial product. Scalar parameters stay small. The next a is d,
// nextB < 2*d, and n never increases. Hence |u| <= 10^15+1, |v| <=
// 2*10^15 and |w| <= 3*10^15. Even 2*v+u-1 fits comfortably in int64.
func wideR(n, a, b, d int64, c *[10]int64, k [6]int64) *big.Int {
	var t, s, tmp, moment, part, base, slope, p, q, r big.Int
	total := new(big.Int).Mul(big.NewInt(n), big.NewInt(c[0]))
	t.Mul(big.NewInt(n), big.NewInt(n-1)).Rsh(&t, 1)
	linear := k[1]|k[2]|k[3]|k[4]|k[5] == 0
	if !linear || c[3] != 0 {
		s.Mul(&t, big.NewInt(2*n-1)).Quo(&s, big.NewInt(3))
	}
	addR(total, &t, c[1], &tmp)
	addR(total, &s, c[3], &tmp)
	if c[6] != 0 {
		moment.Mul(&t, &t)
		addR(total, &moment, c[6], &tmp)
	}
	if linear {
		if k[0] != 0 {
			u, aa := floorR(a, d)
			v, bb := floorR(b, d)
			residualR(&moment, &tmp, n, aa, bb, d)
			addR(&moment, &t, u, &tmp)
			addR(&moment, big.NewInt(n), v, &tmp)
			addR(total, &moment, k[0], &tmp)
		}
		return total
	}
	total.Mul(total, big.NewInt(6))
	A, B, C := big.NewInt(k[0]), big.NewInt(k[1]), big.NewInt(k[2])
	D, E, F := big.NewInt(k[3]), big.NewInt(k[4]), big.NewInt(k[5])
	cubic := k[3]|k[4]|k[5] != 0
	subtract := false
	for {
		u, v, h, nb, nd, flip := levelR(n, a, b, d)
		if flip {
			// C(-y,2)=C(y,2)+y and C(-y,3)=-C(y,3)-2*C(y,2)-y.
			A.Sub(C, A).Sub(A, F)
			B.Sub(E, B)
			C.Sub(C, F).Sub(C, F)
			D.Neg(D)
			F.Neg(F)
		}
		w := v + h
		// Six times the upper-line price is (p+q*x+r*x*x)*(u*x+w).
		base.Mul(C, big.NewInt(3))
		addR(&base, F, w-2, &tmp)
		slope.Mul(E, big.NewInt(3))
		addR(&slope, F, u, &tmp)
		p.Mul(A, big.NewInt(6))
		addR(&p, &base, w-1, &tmp)
		q.Mul(B, big.NewInt(6))
		addR(&q, D, -3, &tmp)
		addR(&q, &base, u, &tmp)
		addR(&q, &slope, w-1, &tmp)
		moment.Mul(big.NewInt(n), big.NewInt(w))
		addR(&moment, &t, u, &tmp)
		part.Mul(&moment, &p)
		if q.Sign() != 0 {
			moment.Mul(&t, big.NewInt(w))
			addR(&moment, &s, u, &tmp)
			part.Add(&part, tmp.Mul(&moment, &q))
		}
		if cubic {
			r.Mul(D, big.NewInt(3))
			addR(&r, &slope, u, &tmp)
			if r.Sign() != 0 {
				moment.Mul(&t, &t)
				moment.Mul(&moment, big.NewInt(u))
				addR(&moment, &s, w, &tmp)
				part.Add(&part, tmp.Mul(&moment, &r))
			}
		}
		if subtract {
			total.Sub(total, &part)
		} else {
			total.Add(total, &part)
		}
		if h == 0 {
			return total.Quo(total, big.NewInt(6))
		}

		// Difference in y, then sum each missing prefix in x. This maps
		// binom(x,i)*binom(y,j) to binom(strip,j-1)*binom(length,i+1)
		// after shifting y by u*x+v. The two signed halvings are exact.
		addR(A, C, v, &tmp)
		addR(B, C, u, &tmp)
		if cubic {
			addR(B, E, u+v, &tmp)
			addR(D, E, 2*u, &tmp)
			if F.Sign() != 0 {
				p.Mul(F, big.NewInt(v))
				C.Add(C, &p)
				tmp.Mul(&p, big.NewInt(v-1)).Rsh(&tmp, 1)
				A.Add(A, &tmp)
				p.Mul(F, big.NewInt(u))
				E.Add(E, &p)
				addR(D, &p, u, &tmp)
				tmp.Mul(&p, big.NewInt(2*v+u-1)).Rsh(&tmp, 1)
				B.Add(B, &tmp)
			}
			D, F = F, D
		}
		B, C = C, B
		n, a, b, d = h, d, nb, nd
		t.Mul(big.NewInt(n), big.NewInt(n-1)).Rsh(&t, 1)
		s.Mul(&t, big.NewInt(2*n-1)).Quo(&s, big.NewInt(3))
		subtract = !subtract
	}
}

func solveR(n, a, b, d int64, c [10]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	if n == 1 {
		y, _ := floorR(b, d)
		if absR(y) <= 8192 { // 4*10^6*8192^3 < 2^63
			return big.NewInt(c[0] + y*(c[2]+y*(c[5]+y*c[9])))
		}
		result := big.NewInt(c[9])
		for _, term := range [...]int64{c[5], c[2], c[0]} {
			result.Mul(result, big.NewInt(y)).Add(result, big.NewInt(term))
		}
		return result
	}
	// The y-dependent part in the binomial basis has coefficients
	// (A+B*x+D*binom(x,2))*y + (C+E*x)*binom(y,2) + F*binom(y,3).
	// The largest initial coefficient has magnitude at most 8*10^6.
	k := [6]int64{c[2] + c[5] + c[9], c[4] + c[7] + c[8], 2*c[5] + 6*c[9],
		2 * c[7], 2 * c[8], 6 * c[9]}
	if fitsR(n, a, b, d, &c) {
		return wordR(n, a, b, d, &c, k)
	}
	return wideR(n, a, b, d, &c, k)
}
