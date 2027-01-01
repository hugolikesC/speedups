package main

import (
	"math/big"
	"math/bits"
)

const boundAS = 8192

// divmodAS uses floor division for a positive denominator.
func divmodAS(x, d int64) (int64, int64) {
	q, r := x/d, x%d
	if r < 0 {
		return q - 1, r + d
	}
	return q, r
}

// Write y as m*x + v plus or minus a normalized floor. Reflection
// caps the new denominator at d/2. Subtract one to preserve exact ties.
func lineAS(a, b, d int64) (m, v, ar, br int64, reverse bool) {
	m, ar = divmodAS(a, d)
	v, br = divmodAS(b, d)
	if 2*ar > d {
		return m + 1, v, d - ar, d - 1 - br, true
	}
	return m, v, ar, br, false
}

// Normalized a,b are below d. The numerator fits in 101 bits and
// the quotient is at most n-1, so Div64 always has room.
func heightAS(n, a, b, d int64) int64 {
	hi, lo := bits.Mul64(uint64(a), uint64(n-1))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	h, _ := bits.Div64(hi+carry, lo, uint64(d))
	return int64(h)
}

func absAS(v int64) int64 {
	if v < 0 {
		return -v
	}
	return v
}

// For n and |y| at most B = 8192, compute all ten moments in words.
// A strip width is at most n-1, so the same bounds hold recursively.
// With y = m*x + v + z we have |m*x| <= 3B, |v| <= B, |z| < B.
// Even taking absolute values throughout the expansion costs at most
// B*(5B)^3 < 2^59. Strip formulas below need at most 8*B^4.
func smallAS(n, a, b, d int64) [10]int64 {
	if n == 1 {
		v, _ := divmodAS(b, d)
		return [10]int64{1, 0, v, 0, 0, v * v, 0, 0, 0, v * v * v}
	}
	m, v, ar, br, reverse := lineAS(a, b, d)
	tri := n * (n - 1) / 2
	sq := tri * (2*n - 1) / 3
	var y, xy, yy, xxy, xyy, yyy int64
	// The normalized numerator is below B*d, at most 8.192e18.
	h := (ar*(n-1) + br) / d
	if h > 0 {
		// Subtract the prefixes below each of the h horizontal strips.
		l := smallAS(h, d, d-br+ar-1, ar)
		prefix := (l[5] - l[2]) / 2
		y = n*h - l[2]
		xy = tri*h - prefix
		yy = n*h*h - 2*l[4] - l[2]
		xxy = sq*h - (2*l[9]-3*l[5]+l[2])/6
		xyy = tri*h*h - (l[8] - l[4]) - prefix
		yyy = n*h*h*h - 3*l[7] - 3*l[4] - l[2]
		if reverse {
			y, xy, xxy, yyy = -y, -xy, -xxy, -yyy
		}
	}
	if m != 0 || v != 0 {
		// Restore the integer line m*x+v by binomial expansion.
		w0, w1, w2 := m*tri+v*n, m*sq+v*tri, m*tri*tri+v*sq
		l0, l1 := m*w1+v*w0, m*w2+v*w1
		z0, z1 := m*xy+v*y, m*xxy+v*xy
		yyy += m*l1 + v*l0 + 3*(m*xyy+v*yy+m*z1+v*z0)
		yy += l0 + 2*z0
		xyy += l1 + 2*z1
		y, xy, xxy = y+w0, xy+w1, xxy+w2
	}
	return [10]int64{n, tri, y, sq, xy, yy, tri * tri, xxy, xyy, yyy}
}

func addAS(sum, value *big.Int, factor int64, tmp *big.Int) {
	if factor != 0 && value.Sign() != 0 {
		tmp.Mul(value, big.NewInt(factor))
		sum.Add(sum, tmp)
	}
}

func dotAS(sums, c [10]int64) *big.Int {
	var weight, largest int64
	for i, k := range c {
		if k != 0 {
			weight += absAS(k)
			largest = max(largest, absAS(sums[i]))
		}
	}
	// Bound every partial sum before multiplying the signed coefficients.
	hi, lo := bits.Mul64(uint64(weight), uint64(largest))
	if hi == 0 && lo < 1<<63 {
		var result int64
		for i, k := range c {
			result += k * sums[i]
		}
		return big.NewInt(result)
	}
	result := new(big.Int)
	var tmp big.Int
	for i, k := range c {
		addAS(result, big.NewInt(sums[i]), k, &tmp)
	}
	return result
}

// Add coefficient * sum(x^i * (m*x+k)) using adjacent power sums.
func chargeAS(sum, coefficient, low, high *big.Int, m, k int64, w, tmp *big.Int) {
	if coefficient.Sign() != 0 {
		w.Mul(low, big.NewInt(k))
		addAS(w, high, m, tmp)
		sum.Add(sum, tmp.Mul(w, coefficient))
	}
}

func solveAS(n, a, b, d int64, c [10]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	// The affine numerator has its extrema at the endpoints. This guard
	// caps both endpoint products and boundAS*d at 8192*10^15.
	if n <= boundAS && absAS(b) <= boundAS*d && absAS(a*(n-1)+b) <= boundAS*d {
		if n <= 2 {
			// At x = 0 or 1, both rows together are bounded by
			// 2*10^6*(4+3*B+2*B^2+B^3) < 2^61.
			y, _ := divmodAS(b, d)
			total := c[0] + y*(c[2]+y*(c[5]+y*c[9]))
			if n == 2 {
				y, _ = divmodAS(a+b, d)
				total += c[0] + c[1] + c[3] + c[6] + y*(c[2]+c[4]+c[7]+y*(c[5]+c[8]+y*c[9]))
			}
			return big.NewInt(total)
		}
		return dotAS(smallAS(n, a, b, d), c)
	}
	return wideAS(n, a, b, d, c)
}

func wideAS(n, a, b, d int64, c [10]int64) *big.Int {
	// Carry only y*(p + q*x + r*x^2 + s*y + t*x*y + u*y^2).
	// Scaling once keeps every strip coefficient integral.
	cubic := c[7] != 0 || c[8] != 0 || c[9] != 0
	mixed := cubic || c[4] != 0 || c[5] != 0
	scale := int64(1)
	if cubic {
		scale = 6
	} else if mixed {
		scale = 2
	}
	var p, q, r, s, t, u big.Int
	p.SetInt64(scale * c[2])
	q.SetInt64(scale * c[4])
	r.SetInt64(scale * c[7])
	s.SetInt64(scale * c[5])
	t.SetInt64(scale * c[8])
	u.SetInt64(scale * c[9])
	sum := new(big.Int)
	var size, tri, sq, cube, w, f, tmp, sv, tm big.Int
	for first := true; ; first = false {
		size.SetInt64(n)
		tri.Mul(&size, big.NewInt(n-1)).Rsh(&tri, 1)
		if mixed || (first && c[3] != 0) {
			sq.Mul(&tri, big.NewInt(2*n-1)).Quo(&sq, big.NewInt(3))
		}
		if cubic || (first && c[6] != 0) {
			cube.Mul(&tri, &tri)
		}
		if first {
			addAS(sum, &size, scale*c[0], &tmp)
			addAS(sum, &tri, scale*c[1], &tmp)
			addAS(sum, &sq, scale*c[3], &tmp)
			addAS(sum, &cube, scale*c[6], &tmp)
			if !mixed && c[2] == 0 {
				return sum
			}
		}

		// All scalar quotients and intercepts stay below 2*10^15 in
		// magnitude. Only the normalized height needs a double word.
		m, v, ar, br, reverse := lineAS(a, b, d)
		h := heightAS(n, ar, br, d)
		k := v + h
		if reverse {
			k = v - h
		}
		// Charge all rows at the maximum residual height first.
		if !mixed {
			chargeAS(sum, &p, &size, &tri, m, k, &w, &tmp)
			if !reverse {
				p.Neg(&p)
			}
		} else {
			f.Mul(&u, big.NewInt(k)).Add(&f, &s)
			f.Mul(&f, big.NewInt(k)).Add(&f, &p)
			chargeAS(sum, &f, &size, &tri, m, k, &w, &tmp)
			f.Mul(&u, big.NewInt(2*k)).Add(&f, &s)
			f.Mul(&f, big.NewInt(m)).Add(&f, &q)
			addAS(&f, &t, k, &tmp)
			chargeAS(sum, &f, &tri, &sq, m, k, &w, &tmp)
			if cubic {
				f.Mul(&u, big.NewInt(m)).Add(&f, &t)
				f.Mul(&f, big.NewInt(m)).Add(&f, &r)
				chargeAS(sum, &f, &sq, &cube, m, k, &w, &tmp)
			}
		}
		if h == 0 {
			break
		}
		if cubic {
			// Substitute y = m*x + v +/- z, retaining terms in z.
			sv.Set(&s)
			tm.Set(&t)
			addAS(&sv, &u, 3*v, &tmp)
			addAS(&tm, &u, 3*m, &tmp)
			addAS(&p, f.Add(&s, &sv), v, &tmp)
			addAS(&q, &sv, 2*m, &tmp)
			addAS(&q, &t, 2*v, &tmp)
			addAS(&r, f.Add(&t, &tm), m, &tmp)
			if reverse {
				p.Neg(&p)
				q.Neg(&q)
				r.Neg(&r)
				u.Neg(&u)
			}
			// Subtract each strip's increment over its missing prefix.
			// r,t stay divisible by three. The parity of r-q-t survives
			// substitution and the next r-q-t equals twice sv.
			f.Quo(&r, big.NewInt(3))
			s.Sub(&r, &q).Sub(&s, &tm).Rsh(&s, 1)
			p.Sub(&f, &p).Sub(&p, &sv).Sub(&p, &u).Sub(&p, &s)
			r.Mul(&u, big.NewInt(-3))
			q.Sub(&tm, &sv).Sub(&q, &sv).Add(&q, &r)
			t.Neg(&tm)
			u.Neg(&f)
		} else if mixed {
			// In the quadratic case q begins even and becomes -2*s.
			addAS(&p, &s, 2*v, &tmp)
			addAS(&q, &s, 2*m, &tmp)
			if reverse {
				p.Neg(&p)
				q.Neg(&q)
			}
			f.Rsh(&q, 1)
			p.Sub(&f, &p).Sub(&p, &s)
			q.Lsh(&s, 1).Neg(&q)
			s.Neg(&f)
		}
		// Each prefix width is the new floor line. Positive h implies
		// ar > 0 and reflection guarantees ar <= d/2.
		a, b, d = d, d-br+ar-1, ar
		if n <= boundAS {
			// All remaining widths are below the current n, even if
			// their coefficients have already grown beyond a word.
			l := smallAS(h, a, b, d)
			addAS(sum, &p, l[2], &tmp)
			addAS(sum, &q, l[4], &tmp)
			addAS(sum, &r, l[7], &tmp)
			addAS(sum, &s, l[5], &tmp)
			addAS(sum, &t, l[8], &tmp)
			addAS(sum, &u, l[9], &tmp)
			break
		}
		n = h
	}
	if mixed {
		sum.Quo(sum, big.NewInt(scale))
	}
	return sum
}
