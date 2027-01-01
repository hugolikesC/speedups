package main

import (
	"math/big"
	"math/bits"
)

func floorCO(a, d int64) (int64, int64) {
	q, r := a/d, a%d
	if r < 0 {
		return q - 1, r + d
	}
	return q, r
}

// Divide a*x+b with 0 <= a,b < d. The quotient cannot exceed x,
// so the high word of the numerator is strictly below d.
func splitCO(x, a, b, d int64) (int64, int64) {
	hi, lo := bits.Mul64(uint64(x), uint64(a))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	hi += carry
	if hi == 0 {
		return int64(lo / uint64(d)), int64(lo % uint64(d))
	}
	q, r := bits.Div64(hi, lo, uint64(d))
	return int64(q), int64(r)
}

// Add the normalized floor sum when each strip has constant weight.
// Reverse both axes. For h,r = divmod(a*n+b,d), the same region
// has h rows of lengths floor((d*j+r)/a) for 0 <= j < h.
func stripsCO(dst *big.Int, n, a, b, d int64) {
	var hi, lo uint64
	for a != 0 {
		h, r := splitCO(n, a, b, d)
		if h == 0 {
			break
		}
		k, v := d/a, r/a
		// k*(h-1) < n and v < d. The accumulated doubled sum
		// never exceeds the original n*(n-1), below 2^100.
		upper, lower := bits.Mul64(uint64(h), uint64(k*(h-1)+2*v))
		var carry uint64
		lo, carry = bits.Add64(lo, lower, 0)
		hi += upper + carry
		n, a, b, d = h, d%a, r%a, a
	}
	var rest, tail big.Int
	if hi != 0 {
		rest.Lsh(rest.SetUint64(hi), 63)
	}
	rest.Add(&rest, tail.SetUint64(lo>>1))
	dst.Add(dst, &rest)
}

func addProductCO(dst, x, y, scratch *big.Int) {
	if x.Sign() != 0 {
		dst.Add(dst, scratch.Mul(x, y))
	}
}

func solveCO(n, a, b, d int64, c [10]int64) *big.Int {
	total := new(big.Int)
	if n == 0 {
		return total
	}
	if n == 1 {
		y, _ := floorCO(b, d)
		if y >= -10000 && y <= 10000 {
			// Four terms of at most 10^18 each.
			return total.SetInt64(c[0] + y*(c[2]+y*(c[5]+y*c[9])))
		}
		height := big.NewInt(y)
		total.SetInt64(c[9])
		for _, coefficient := range [...]int64{c[5], c[2], c[0]} {
			total.Mul(total, height)
			total.Add(total, big.NewInt(coefficient))
		}
		return total
	}
	if n <= 64 {
		// Numerators fit within 64*10^15. Monotonicity bounds every
		// term and partial sum by 64*10*10^6*2048^3 < 2^63.
		first, rem := floorCO(b, d)
		last, _ := floorCO(a*(n-1)+b, d)
		if first >= -2048 && first <= 2048 && last >= -2048 && last <= 2048 {
			// Both remainders are below d, so at most one carry occurs.
			step, rise := floorCO(a, d)
			y := first
			var sum int64
			for x := int64(0); x < n; x++ {
				sum += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
					y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
				y += step
				rem += rise
				if rem >= d {
					rem -= d
					y++
				}
			}
			return total.SetInt64(sum)
		}
	}

	cubic := c[7] != 0 || c[8] != 0 || c[9] != 0
	mixed := cubic || c[4] != 0 || c[5] != 0
	// For an integer height Y, the y-dependent charge is the signed
	// sum over 0 <= j < Y of its forward difference in y. Its weights
	// multiply 1, x, j, x*x, x*j, j*j. All start within +/-5*10^6.
	p, q, r := big.NewInt(c[2]+c[5]+c[9]), big.NewInt(c[4]+c[8]), big.NewInt(2*c[5]+3*c[9])
	s, t, u := big.NewInt(c[7]), big.NewInt(2*c[8]), big.NewInt(3*c[9])
	var count, sx, sx2, sx3, sy, sxy, sy2, sx2y, sxy2, sy3 big.Int
	var k, v, m, tmp, aux, pairs big.Int
	three := big.NewInt(3)
	first, negate := true, false
	for {
		count.SetInt64(n)
		if n <= 2000000 {
			// n^3 <= 8*10^18 bounds both products.
			tri := n * (n - 1) / 2
			sx.SetInt64(tri)
			sx2.SetInt64(tri * (2*n - 1) / 3)
		} else {
			sx.Mul(&count, tmp.SetInt64(n-1))
			sx.Rsh(&sx, 1)
			if mixed || c[3] != 0 {
				sx2.Mul(&sx, tmp.SetInt64(2*n-1))
				sx2.Quo(&sx2, three)
			}
		}
		if cubic || first && c[6] != 0 {
			sx3.Mul(&sx, &sx)
		}
		if first {
			total.Mul(&count, tmp.SetInt64(c[0]))
			addProductCO(total, aux.SetInt64(c[1]), &sx, &tmp)
			addProductCO(total, aux.SetInt64(c[3]), &sx2, &tmp)
			addProductCO(total, aux.SetInt64(c[6]), &sx3, &tmp)
			if !mixed && c[2] == 0 {
				return total
			}
			first = false
		}

		// A transposed intercept is below 2*10^15. All quotients
		// and the ceiling offset therefore fit within +/-3*10^15.
		ka, ar := floorCO(a, d)
		vb, br := floorCO(b, d)
		v.SetInt64(vb)
		if !mixed {
			sy.Mul(k.SetInt64(ka), &sx)
			addProductCO(&sy, &v, &count, &tmp)
			stripsCO(&sy, n, ar, br, d)
			addProductCO(total, p, &sy, &tmp)
			return total
		}
		var h int64
		if ar != 0 {
			h, _ = splitCO(n-1, ar, br, d)
			// The residual starts at zero and rises at most once per step.
			// Reaching n-1 means every step rose, so it is exactly x.
			if h == n-1 {
				ka++
				h = 0
			}
		}
		k.SetInt64(ka)
		sy.Mul(&k, &sx)
		m.SetInt64(vb + h)
		// Sum complete columns of height Y = k*x + v + h.
		// Each moment containing Y follows from two lower moments.
		addProductCO(&sy, &m, &count, &tmp)
		addProductCO(total, p, &sy, &tmp)
		sxy.Mul(&k, &sx2)
		addProductCO(&sxy, &m, &sx, &tmp)
		addProductCO(total, q, &sxy, &tmp)
		if r.Sign() != 0 || u.Sign() != 0 {
			sy2.Mul(&k, &sxy)
			addProductCO(&sy2, &m, &sy, &tmp)
			pairs.Sub(&sy2, &sy)
			pairs.Rsh(&pairs, 1)
			addProductCO(total, r, &pairs, &tmp)
		}
		if cubic {
			sx2y.Mul(&k, &sx3)
			addProductCO(&sx2y, &m, &sx2, &tmp)
			addProductCO(total, s, &sx2y, &tmp)
			if t.Sign() != 0 || u.Sign() != 0 {
				sxy2.Mul(&k, &sx2y)
				addProductCO(&sxy2, &m, &sxy, &tmp)
				aux.Sub(&sxy2, &sxy)
				aux.Rsh(&aux, 1)
				addProductCO(total, t, &aux, &tmp)
			}
			if u.Sign() != 0 {
				// Sum j*j as (Y^3-Y)/3 - Y*(Y-1)/2, also for Y < 0.
				sy3.Mul(&k, &sxy2)
				addProductCO(&sy3, &m, &sy2, &tmp)
				aux.Sub(&sy3, &sy)
				aux.Quo(&aux, three)
				aux.Sub(&aux, &pairs)
				addProductCO(total, u, &aux, &tmp)
			}
		}
		if h == 0 {
			if negate {
				total.Neg(total)
			}
			return total
		}

		// Remove the missing prefix at each level j, whose length
		// is floor((d*j + d-br + ar-1)/ar). Substitute j+k*x+v
		// for the vertical coordinate, then transpose the weight.
		if cubic {
			aux.Mul(&v, u)
			tmp.Add(r, &aux)
			r.Add(&tmp, &aux)
			addProductCO(p, &v, &tmp, &aux)
			addProductCO(q, &v, t, &aux)
			aux.Mul(&k, u)
			tmp.Add(t, &aux)
			t.Add(&tmp, &aux)
			addProductCO(s, &k, &tmp, &aux)
			s, u = u, s
		} else {
			addProductCO(p, &v, r, &aux)
		}
		addProductCO(q, &k, r, &aux)
		q, r = r, q
		// Positive h requires ar > 0. Denominators follow Euclidean remainders.
		n, a, b, d = h, d, d-br+ar-1, ar
		// Negating the running total makes the next addition a subtraction
		// after restoring the outer sign at the end.
		total.Neg(total)
		negate = !negate
	}
}
