package main

import (
	"math/big"
	"math/bits"
)

// Positive divisor. Adjust Go's truncated quotient for negative inputs.
func splitAE(x, d int64) (int64, int64) {
	q, r := x/d, x%d
	if r < 0 {
		return q - 1, r + d
	}
	return q, r
}

// Here a and b are residues modulo d. The dividend is below 2^101,
// and the quotient is at most n <= 10^15, so Div64 always fits.
func topAE(a, n, b, d int64) (int64, int64) {
	if a <= 1<<31 && n <= 1<<31 {
		z := a*n + b // at most 2^62 + 10^15
		return z / d, z % d
	}
	hi, lo := bits.Mul64(uint64(a), uint64(n))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	q, r := bits.Div64(hi+carry, lo, uint64(d))
	return int64(q), int64(r)
}

// Reverse the horizontal strips. Only the first affine part can be
// signed or larger than the normalized triangle, so isolate it first.
func linearAE(n, a, b, d int64) *big.Int {
	var total, scratch big.Int
	m, ar := splitAE(a, d)
	v, br := splitAE(b, d)
	if m != 0 || v != 0 {
		total.Mul(big.NewInt(n-1), big.NewInt(m)).Add(&total, big.NewInt(2*v))
		total.Mul(&total, big.NewInt(n)).Rsh(&total, 1)
	}
	var hi, lo, carry uint64
	for {
		k, phase := topAE(ar, n, br, d)
		if k == 0 {
			break
		}
		// The last reflected value is floor((ar*n+br-d)/ar) < n.
		// Thus m*(k-1)+v < n and the factor below is less than 2*n.
		m, v = d/ar, phase/ar
		high, low := bits.Mul64(uint64(k), uint64(m*(k-1)+2*v))
		lo, carry = bits.Add64(lo, low, 0)
		hi += high + carry
		n, ar, br, d = k, d%ar, phase%ar, ar
	}
	// The two words hold twice the residual sum, at most n0*(n0-1) < 2^100
	// for initial length n0. Divide exactly before adding it back.
	if hi != 0 {
		scratch.SetUint64(hi)
		total.Add(&total, scratch.Lsh(&scratch, 63))
	}
	if lo != 0 {
		total.Add(&total, scratch.SetUint64(lo>>1))
	}
	return &total
}

// Accumulate six times the y-dependent polynomial
// y*(p + 3*q*x + 3*s*x^2 + 3*y*(r + t*x) + u*y^2).
func mixedAE(n, a, b, d int64, c *[10]int64) *big.Int {
	p, q, r := big.NewInt(6*c[2]), big.NewInt(2*c[4]), big.NewInt(2*c[5])
	s, t, u := big.NewInt(2*c[7]), big.NewInt(2*c[8]), big.NewInt(6*c[9])
	cubic := c[7] != 0 || c[8] != 0 || c[9] != 0
	var total, tri, tmp, value big.Int
	var slope, Q, T, stem, S, R big.Int
	var f0, f1, f2, f3 big.Int
	three := big.NewInt(3)
	subtract := false
	for n > 1 {
		m, ar := splitAE(a, d)
		v, br := splitAE(b, d)
		height, _ := topAE(ar, n-1, br, d)
		// After transposition the new intercept is below twice the
		// old denominator. Thus |v| <= 2*10^15 and |h| <= 3*10^15.
		h := v + height
		M, H := big.NewInt(m), big.NewInt(h)
		tri.Mul(big.NewInt(n), big.NewInt(n-1)).Rsh(&tri, 1)

		// Substitute y = m*x + h, the upper line. f0, f1, 3*f2 and
		// f3 are its coefficients. Reuse the cross terms in the next strip.
		tmp.Mul(r, M)
		slope.Add(q, &tmp)
		Q.Add(&slope, &tmp)
		f0.Mul(r, three)
		f1.Set(&Q)
		f2.Mul(&slope, M)
		if cubic {
			T.Mul(u, M).Add(&T, t)
			stem.Mul(t, M).Add(&stem, s)
			S.Mul(&T, M).Add(&S, &stem)
			f0.Add(&f0, tmp.Mul(u, H))
			f1.Add(&f1, tmp.Mul(&T, H))
			f2.Add(&f2, tmp.Mul(&S, H))
			f3.Add(&S, &stem).Add(&f3, s).Mul(&f3, M)
		}
		f0.Mul(&f0, H).Add(&f0, p).Mul(&f0, H)
		f1.Mul(&f1, big.NewInt(3*h)).Add(&f1, tmp.Mul(p, M))
		value.Add(&f1, tmp.Mul(&f2, big.NewInt(2*n-1)))
		if cubic {
			value.Add(&value, tmp.Mul(&f3, &tri))
		}
		value.Mul(&value, &tri).Add(&value, tmp.Mul(&f0, big.NewInt(n)))
		if subtract {
			total.Sub(&total, &value)
		} else {
			total.Add(&total, &value)
		}
		if height == 0 {
			return total.Quo(&total, big.NewInt(6))
		}

		// For strip j, subtract the increment over the missing prefix
		// x < floor((d*j + d-br+ar-1)/ar). Summing gives the same six
		// terms in j and the prefix length. The numerator of R has the
		// parity of q+t-s, initially even and next equal to 2*(r+v*u).
		odd := big.NewInt(2*v + 1)
		R.Mul(&T, odd).Add(&R, &Q).Sub(&R, &S).Rsh(&R, 1)
		value.Mul(odd, r).Sub(&value, &R)
		if cubic {
			tmp.Mul(u, big.NewInt(v)).Mul(&tmp, big.NewInt(v+1))
			value.Add(&value, &tmp)
			p.Add(p, u).Sub(p, &S)
		}
		p.Add(p, tmp.Mul(&value, three))
		q.Lsh(r, 1)
		if cubic {
			q.Add(q, tmp.Mul(odd, u)).Sub(q, &T)
			s.Set(u)
			t.Set(&T)
			u.Set(&S)
		}
		r.Set(&R)
		// Positive height guarantees 0 < ar < d, a Euclidean step.
		n, a, b, d = height, d, d-br+ar-1, ar
		subtract = !subtract
	}

	// At a one-point tail only the pure powers of y are present.
	v, _ := splitAE(b, d)
	y := big.NewInt(v)
	tmp.Mul(r, three)
	value.Mul(u, y).Add(&value, &tmp).Mul(&value, y).Add(&value, p).Mul(&value, y)
	if subtract {
		value.Neg(&value)
	}
	return total.Add(&total, &value).Quo(&total, big.NewInt(6))
}

func solveAE(n, a, b, d int64, c [10]int64) *big.Int {
	if n <= 8 {
		// At most 8*10*10^6*4096^3 fits int64, including partial sums.
		// The raw numerator is bounded by 8*10^15.
		var sum int64
		x := int64(0)
		for ; x < n; x++ {
			y, _ := splitAE(a*x+b, d)
			if y < -4096 || y > 4096 {
				break
			}
			sum += c[0] + x*(c[1]+x*(c[3]+x*c[6])) + y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
		}
		if x == n {
			return big.NewInt(sum)
		}
	}

	total := new(big.Int).Mul(big.NewInt(n), big.NewInt(c[0]))
	if c[1] != 0 || c[3] != 0 || c[6] != 0 {
		var tri, k, tmp big.Int
		tri.Mul(big.NewInt(n), big.NewInt(n-1)).Rsh(&tri, 1)
		k.SetInt64(c[1])
		if c[6] != 0 {
			k.Add(&k, tmp.Mul(&tri, big.NewInt(c[6])))
		}
		total.Add(total, tmp.Mul(&tri, &k))
		if c[3] != 0 {
			tmp.Mul(&tri, big.NewInt(2*n-1)).Quo(&tmp, big.NewInt(3))
			total.Add(total, k.Mul(&tmp, big.NewInt(c[3])))
		}
	}
	if c[4] != 0 || c[5] != 0 || c[7] != 0 || c[8] != 0 || c[9] != 0 {
		total.Add(total, mixedAE(n, a, b, d, &c))
	} else if c[2] != 0 {
		y := linearAE(n, a, b, d)
		total.Add(total, y.Mul(y, big.NewInt(c[2])))
	}
	return total
}
