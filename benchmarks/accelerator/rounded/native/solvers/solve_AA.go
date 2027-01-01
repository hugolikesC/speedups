package main

import (
	"math/big"
	"math/bits"
)

// The denominator is positive. Keep the remainder nonnegative even on
// the first step, when either coefficient can be negative.
func divmodAA(x, d int64) (int64, int64) {
	q, r := x/d, x%d
	if r < 0 {
		return q - 1, r + d
	}
	return q, r
}

// For reduced a,b the numerator is below n*d < 2^100 and the quotient
// is below n < 2^50, so the two-word product and Div64 both fit.
func heightAA(n, a, b, d int64) int64 {
	hi, lo := bits.Mul64(uint64(n-1), uint64(a))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	h, _ := bits.Div64(hi+carry, lo, uint64(d))
	return int64(h)
}

// For a linear y term, remove the signed affine part once. The residual
// sum fits in two words, so only the final combination needs big integers.
func linearAA(n, a, b, d int64, sx, result, tmp *big.Int) {
	u, a := divmodAA(a, d)
	v, b := divmodAA(b, d)
	length := n
	var hi, lo uint64
	subtract := false
	for {
		h := heightAA(n, a, b, d)
		if h == 0 {
			break
		}
		// For 0 <= t < h the first x at height t+1 or above is
		// L(t) = floor((d*t + offset)/a). Count n-L(t) positions.
		// Remove q*t+p from L(t), leaving a smaller floor sum to
		// subtract. Since q*(h-1)+p <= L(h-1) < n, w is in [1,2*n].
		offset := d - b + a - 1
		q, p := d/a, offset/a
		w := 2*(n-p) - q*(h-1)
		th, tl := bits.Mul64(uint64(h), uint64(w))
		tl, th = tl>>1|th<<63, th>>1 // h*w is twice an integer sum.
		// Each term is at most n*h and at least h times the next
		// residual height. Alternating partial sums stay in [0,length²].
		var carry uint64
		if subtract {
			lo, carry = bits.Sub64(lo, tl, 0)
			hi, _ = bits.Sub64(hi, th, carry)
		} else {
			lo, carry = bits.Add64(lo, tl, 0)
			hi, _ = bits.Add64(hi, th, carry)
		}
		n, a, b, d = h, d%a, offset%a, a
		subtract = !subtract
	}
	result.SetUint64(lo)
	if hi != 0 {
		result.Add(result, tmp.SetUint64(hi).Lsh(tmp, 64))
	}
	if u != 0 {
		result.Add(result, tmp.Mul(sx, big.NewInt(u)))
	}
	if v != 0 {
		result.Add(result, tmp.Mul(big.NewInt(length), big.NewInt(v)))
	}
}

func powersAA(n int64, sx, sxx *big.Int, squares bool) {
	if n <= 1<<32 {
		sx.SetUint64(uint64(n) * uint64(n-1) / 2)
	} else {
		sx.Mul(big.NewInt(n), big.NewInt(n-1)).Rsh(sx, 1)
	}
	if squares {
		if n <= 1<<21 { // The intermediate is below n cubed.
			sxx.SetUint64(sx.Uint64() * uint64(2*n-1) / 3)
		} else {
			sxx.Mul(sx, big.NewInt(2*n-1)).Quo(sxx, big.NewInt(3))
		}
	}
}

// Coefficient ij multiplies binom(x,i)*binom(y,j).
type coefficientsAA struct {
	f01, f11, f02, f21, f12, f03 big.Int
}

// Substitute y=u*x+v+t, difference in t, then sum over x below L.
// The binomial indices (i,j) become (j-1,i+1) in the variables (t,L).
func transposeAA(f, g *coefficientsAA, u, v *big.Int, cubic bool, tmp *big.Int) {
	if !cubic {
		g.f01.Mul(&f.f02, v).Add(&g.f01, &f.f01)
		g.f11.Set(&f.f02)
		g.f02.Mul(&f.f02, u).Add(&g.f02, &f.f11)
		return
	}
	g.f11.Mul(&f.f03, v).Add(&g.f11, &f.f02)
	g.f12.Mul(&f.f03, u).Add(&g.f12, &f.f12)
	// Both shifts are exact. The only terms without a factor of two
	// contain v*(v-1) or u*(u-1), even for negative quotients.
	tmp.Add(&f.f02, &g.f11).Sub(tmp, &f.f03)
	g.f01.Mul(tmp, v).Rsh(&g.f01, 1).Add(&g.f01, &f.f01)
	tmp.Lsh(&g.f11, 1).Add(tmp, &f.f12).Add(tmp, &g.f12).Sub(tmp, &f.f03)
	g.f02.Mul(tmp, u).Rsh(&g.f02, 1).Add(&g.f02, &f.f11)
	g.f02.Add(&g.f02, tmp.Mul(&f.f12, v))
	g.f03.Mul(tmp.Add(&f.f12, &g.f12), u).Add(&g.f03, &f.f21)
	g.f21.Set(&f.f03)
}

func solveAA(n, a, b, d int64, c [10]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	if n <= 16 {
		// Both endpoints fit in 16*10^15. Monotonicity bounds |y| by
		// 2048 here, giving at most 16*10*10^6*2048^3 < 2^61 in total.
		end := a*(n-1) + b
		if min(b, end) >= -2048*d && max(b, end) < 2049*d {
			var sum int64
			for x := int64(0); x < n; x++ {
				y, _ := divmodAA(a*x+b, d)
				sum += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
					y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
			}
			return big.NewInt(sum)
		}
	}

	cubic := c[7] != 0 || c[8] != 0 || c[9] != 0
	mixed := cubic || c[4] != 0 || c[5] != 0
	var sx, sxx, tmp, part big.Int
	powersAA(n, &sx, &sxx, mixed || c[3] != 0)
	total := new(big.Int).Mul(big.NewInt(c[0]), big.NewInt(n))
	if c[1] != 0 {
		total.Add(total, tmp.Mul(&sx, big.NewInt(c[1])))
	}
	if c[3] != 0 {
		total.Add(total, tmp.Mul(&sxx, big.NewInt(c[3])))
	}
	if c[6] != 0 {
		total.Add(total, tmp.Mul(&sx, &sx).Mul(&tmp, big.NewInt(c[6])))
	}
	if !mixed {
		if c[2] != 0 {
			linearAA(n, a, b, d, &sx, &part, &tmp)
			total.Add(total, part.Mul(&part, big.NewInt(c[2])))
		}
		return total
	}

	// Initial coefficients have magnitude at most 8*10^6. Subsequent
	// transformations use arbitrary precision and alternate two buffers.
	f, g := new(coefficientsAA), new(coefficientsAA)
	f.f01.SetInt64(c[2] + c[5] + c[9])
	f.f11.SetInt64(c[4] + c[7] + c[8])
	f.f02.SetInt64(2*c[5] + 6*c[9])
	f.f21.SetInt64(2 * c[7])
	f.f12.SetInt64(2 * c[8])
	f.f03.SetInt64(6 * c[9])
	var u, r, y, xy, yy, xxy, xyy, pairs, triples big.Int
	subtract := false
	for {
		m, ra := divmodAA(a, d)
		v, rb := divmodAA(b, d)
		h := heightAA(n, ra, rb, d)
		// A replacement intercept is below twice the old denominator,
		// so |v+h| <= 3*10^15 even when the new denominator is one.
		// Sum along Y=m*x+v+h, the line above all the strips.
		u.SetInt64(m)
		r.SetInt64(v + h)
		y.Mul(&u, &sx).Add(&y, tmp.Mul(&r, big.NewInt(n)))
		part.Mul(&f.f01, &y)
		xy.Mul(&u, &sxx).Add(&xy, tmp.Mul(&r, &sx))
		yy.Mul(&u, &xy).Add(&yy, tmp.Mul(big.NewInt(v+h-1), &y))
		part.Add(&part, tmp.Mul(&f.f11, &xy))
		if cubic {
			xxy.Mul(&sx, &sx).Mul(&xxy, &u).Add(&xxy, tmp.Mul(&r, &sxx))
			xyy.Mul(&u, &xxy).Add(&xyy, tmp.Mul(big.NewInt(v+h-1), &xy))
			pairs.Mul(&f.f02, &yy).Add(&pairs, tmp.Mul(&f.f12, &xyy))
			xxy.Sub(&xxy, &xy)
			pairs.Add(&pairs, tmp.Mul(&f.f21, &xxy))
			triples.Mul(&u, &xyy).Add(&triples, tmp.Mul(big.NewInt(v+h-2), &yy))
			// Falling products of two and three consecutive integers.
			pairs.Mul(&pairs, big.NewInt(3)).Add(&pairs, tmp.Mul(&f.f03, &triples))
			part.Add(&part, pairs.Quo(&pairs, big.NewInt(6)))
		} else {
			part.Add(&part, tmp.Mul(&f.f02, yy.Rsh(&yy, 1)))
		}
		if subtract {
			total.Sub(total, &part)
		} else {
			total.Add(total, &part)
		}
		if h == 0 {
			return total
		}
		// For each t below h, remove the increment from t to t+1
		// on x < L(t). A positive height gives 0 < ra < d.
		transposeAA(f, g, &u, r.SetInt64(v), cubic, &tmp)
		f, g = g, f
		n, a, b, d = h, d, d-rb+ra-1, ra
		powersAA(n, &sx, &sxx, true)
		subtract = !subtract
	}
}
