package main

import (
	"math/big"
	"math/bits"
)

// The divisor is positive. Keep the remainder nonnegative even for signed inputs.
func divmodD(v, d int64) (int64, int64) {
	q, r := v/d, v%d
	if r < 0 {
		return q - 1, r + d
	}
	return q, r
}

// With 0 <= a,b < d, the numerator is below 10^31 and the quotient
// is at most x <= 10^15. The high word is therefore smaller than d.
func lineD(x, a, b, d int64) (int64, int64) {
	hi, lo := bits.Mul64(uint64(x), uint64(a))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	hi += carry
	if hi == 0 {
		return int64(lo / uint64(d)), int64(lo % uint64(d))
	}
	q, r := bits.Div64(hi, lo, uint64(d))
	return int64(q), int64(r)
}

// For a fixed price per unit, sum just y. Reversing the order of
// horizontal strips gives lengths floor((d*i+r)/rem) for 0 <= i < h.
func unitsD(sum *big.Int, n, a, b, d int64) {
	var tmp big.Int
	for {
		m, rem := divmodD(a, d)
		k, off := divmodD(b, d)
		if m != 0 || k != 0 {
			tmp.Mul(big.NewInt(m), big.NewInt(n-1))
			tmp.Add(&tmp, big.NewInt(2*k))
			tmp.Mul(&tmp, big.NewInt(n))
			sum.Add(sum, tmp.Rsh(&tmp, 1))
		}
		if rem == 0 {
			return
		}
		h, r := lineD(n, rem, off, d)
		if h <= 1 {
			if h == 1 {
				sum.Add(sum, big.NewInt(r/rem))
			}
			return
		}
		n, a, b, d = h, d, r, rem
	}
}

func addProductD(sum, x, y, tmp *big.Int) {
	if x.Sign() != 0 && y.Sign() != 0 {
		sum.Add(sum, tmp.Mul(x, y))
	}
}

// Compute m*x + k*y into a distinct destination.
func linearD(dst *big.Int, m int64, x *big.Int, k int64, y, tmp *big.Int) {
	dst.Mul(big.NewInt(m), x)
	addProductD(dst, big.NewInt(k), y, tmp)
}

// Sums of x, x^2 and x^3 for x from zero through n-1.
func powersD(n int64, sx, sx2, sx3 *big.Int, squares, cubes bool) {
	sx.Mul(big.NewInt(n), big.NewInt(n-1))
	sx.Rsh(sx, 1)
	if squares {
		sx2.Mul(sx, big.NewInt(2*n-1))
		sx2.Quo(sx2, big.NewInt(3))
	}
	if cubes {
		sx3.Mul(sx, sx)
	}
}

func solveD(n, a, b, d int64, c [10]int64) *big.Int {
	total := new(big.Int)
	if n == 0 {
		return total
	}
	// For x <= 63, |a*x+b| <= 64*10^15. With |y| <= 2048 even
	// 64*10*10^6*2048^3 fits in int64. Otherwise restart at full precision.
	if n <= 64 {
		var small int64
		for x := int64(0); x < n; x++ {
			y, _ := divmodD(a*x+b, d)
			if y < -2048 || y > 2048 {
				break
			}
			small += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
				y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
			if x+1 == n {
				return total.SetInt64(small)
			}
		}
	}

	cubic := c[7] != 0 || c[8] != 0 || c[9] != 0
	mixed := cubic || c[4] != 0 || c[5] != 0
	if !mixed && c[2] != 0 {
		unitsD(total, n, a, b, d)
		total.Mul(total, big.NewInt(c[2]))
	}

	var tmp, sx, sx2, sx3 big.Int
	addProductD(total, big.NewInt(n), big.NewInt(c[0]), &tmp)
	if !mixed && c[1] == 0 && c[3] == 0 && c[6] == 0 {
		return total
	}
	three := big.NewInt(3)
	powersD(n, &sx, &sx2, &sx3, c[3] != 0 || mixed, c[6] != 0 || cubic)
	addProductD(total, &sx, big.NewInt(c[1]), &tmp)
	addProductD(total, &sx2, big.NewInt(c[3]), &tmp)
	addProductD(total, &sx3, big.NewInt(c[6]), &tmp)
	if !mixed {
		return total
	}

	// The remaining cost is y*(p+q*x+r*C(x,2)) + C(y,2)*(s+t*x) + u*C(y,3).
	// Initial coefficients have magnitude at most 8*10^6. From here they grow.
	p, q := big.NewInt(c[2]+c[5]+c[9]), big.NewInt(c[4]+c[7]+c[8])
	r, s := big.NewInt(2*c[7]), big.NewInt(2*c[5]+6*c[9])
	t, u := big.NewInt(2*c[8]), big.NewInt(6*c[9])
	var sv, sxv, pairs, sx2v, xpairs, triples, work big.Int

	for {
		// After a swap b is below 2*10^15. Thus |m|,|k| <= 2*10^15
		// and the largest scalar bound needed below is 6*10^15+1.
		m, rem := divmodD(a, d)
		k, off := divmodD(b, d)
		h, _ := lineD(n-1, rem, off, d)
		w := k + h

		// Extend the normalized line to height h. Sum the resulting
		// affine cost at v=m*x+w, then subtract the missing prefixes.
		if m != 0 || w != 0 {
			linearD(&sv, m, &sx, w, big.NewInt(n), &tmp)
			linearD(&sxv, m, &sx2, w, &sx, &tmp)
			linearD(&pairs, m, &sxv, w-1, &sv, &tmp)
			pairs.Rsh(&pairs, 1)
			addProductD(total, p, &sv, &tmp)
			addProductD(total, q, &sxv, &tmp)
			addProductD(total, s, &pairs, &tmp)
			if cubic {
				linearD(&sx2v, m, &sx3, w, &sx2, &tmp)
				work.Sub(&sx2v, &sxv)
				addProductD(total, r, work.Rsh(&work, 1), &tmp)
				if t.Sign() != 0 || u.Sign() != 0 {
					linearD(&xpairs, m, &sx2v, w-1, &sxv, &tmp)
					xpairs.Rsh(&xpairs, 1)
					addProductD(total, t, &xpairs, &tmp)
					if u.Sign() != 0 {
						linearD(&triples, m, &xpairs, w-2, &pairs, &tmp)
						triples.Quo(&triples, three)
						addProductD(total, u, &triples, &tmp)
					}
				}
			}
		}
		if h == 0 {
			return total
		}

		// Expand at y=m*x+k+z and retain only terms involving z.
		// All divisions are exact falling-factorial identities, even for k < 0.
		if m != 0 || k != 0 {
			addProductD(p, s, big.NewInt(k), &tmp)
			addProductD(q, s, big.NewInt(m), &tmp)
			if cubic {
				addProductD(q, t, big.NewInt(m+k), &tmp)
				if u.Sign() != 0 {
					work.Mul(big.NewInt(k), big.NewInt(k-1))
					addProductD(p, u, work.Rsh(&work, 1), &tmp)
					work.Mul(big.NewInt(m), big.NewInt(m+2*k-1))
					addProductD(q, u, work.Rsh(&work, 1), &tmp)
					addProductD(s, u, big.NewInt(k), &tmp)
				}
				work.Set(t)
				addProductD(t, u, big.NewInt(m), &tmp)
				addProductD(r, work.Add(&work, t), big.NewInt(m), &tmp)
			}
		}

		// Strip i is missing a prefix L=floor((d*i+intercept)/rem).
		// Summing C(x,j)*C(z,k) over missing cells maps its contribution
		// to -C(L,j+1)*C(i,k-1) after taking the difference along z.
		intercept := d - off + rem - 1
		if h == 1 {
			start := intercept / rem
			total.Sub(total, tmp.Mul(p, big.NewInt(start)))
			work.Mul(big.NewInt(start), big.NewInt(start-1))
			work.Rsh(&work, 1)
			total.Sub(total, tmp.Mul(q, &work))
			if r.Sign() != 0 {
				work.Mul(&work, big.NewInt(start-2))
				work.Quo(&work, three)
				total.Sub(total, tmp.Mul(r, &work))
			}
			return total
		}
		p.Neg(p)
		q, s = s.Neg(s), q.Neg(q)
		if cubic {
			r, u = u.Neg(u), r.Neg(r)
			t.Neg(t)
		}
		// Positive height implies 0 < rem < d, giving Euclidean descent.
		n, a, b, d = h, d, intercept, rem
		powersD(n, &sx, &sx2, &sx3, true, cubic)
	}
}
