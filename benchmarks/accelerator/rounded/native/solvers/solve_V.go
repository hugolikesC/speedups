package main

import (
	"math/big"
	"math/bits"
)

// Each call owns the table and reuses its storage through the entire descent.
// m[j][i] is the sum of x^i y^j for i+j at most the requested degree.
type momentsV struct {
	m               [4][4]big.Int
	term, xz, third big.Int
}

// Even on the short path |x| <= 64*10^15. Positive d keeps the
// quotient within that bound and the adjusted remainder below d.
func floorV(x, d int64) (int64, int64) {
	q, r := x/d, x%d
	if r < 0 {
		q--
		r += d
	}
	return q, r
}

// After normalization, 0 <= a,b < d. The numerator is below 2^100
// and its quotient is at most n, so the two-word division always fits.
func heightV(n, a, b, d int64) (int64, int64) {
	if a == 0 {
		return 0, b
	}
	hi, lo := bits.Mul64(uint64(a), uint64(n))
	lo, carry := bits.Add64(lo, uint64(b), 0)
	h, r := bits.Div64(hi+carry, lo, uint64(d))
	return int64(h), int64(r)
}

func (s *momentsV) addV(dst, src *big.Int, k int64) {
	switch k {
	case 0:
		return
	case 1:
		dst.Add(dst, src)
	case -1:
		dst.Sub(dst, src)
	default:
		dst.Add(dst, s.term.Mul(src, big.NewInt(k)))
	}
}

func (s *momentsV) powersV(n int64, degree int) {
	p := &s.m[0]
	p[0].SetInt64(n)
	if degree == 0 {
		return
	}
	if n <= 2_000_000 {
		// Both n*(n-1) and sx*(2*n-1) are below n^3 <= 8*10^18.
		sx := n * (n - 1) / 2
		p[1].SetInt64(sx)
		if degree >= 2 {
			p[2].SetInt64(sx * (2*n - 1) / 3)
		}
	} else {
		p[1].Mul(&p[0], big.NewInt(n-1)).Rsh(&p[1], 1)
		if degree >= 2 {
			p[2].Mul(&p[1], big.NewInt(2*n-1)).Quo(&p[2], big.NewInt(3))
		}
	}
	if degree == 3 {
		p[3].Mul(&p[1], &p[1])
	}
}

// Convert child moments of strip widths w at index i into parent moments
// of z at x. Each strip covers [n-w,n) with vertical level h-i.
func (s *momentsV) stripsV(n, h int64, degree int) {
	w, iw, ww := &s.m[1][0], &s.m[1][1], &s.m[2][0]
	// The child length h never exceeds n, so both fit within 2*10^15.
	nx, nh := 2*n-1, 2*h-1
	// The sum of x over a suffix of width w is w*(2*n-1-w)/2.
	xz := &s.xz
	xz.Mul(w, big.NewInt(nx)).Sub(xz, ww).Rsh(xz, 1)
	if degree == 3 {
		iiw, iww, www := &s.m[1][2], &s.m[2][1], &s.m[3][0]
		// Weight each suffix by the difference of consecutive squares.
		s.addV(iww, xz, nh)
		s.addV(iww, iw, -nx)
		// Save the exactly divisible cubic term before overwriting www.
		s.third.Sub(www, w).Quo(&s.third, big.NewInt(3))
		// Consecutive cubes at level k differ by 3*k*(k-1)+1.
		www.Mul(w, big.NewInt(h)).Mul(www, big.NewInt(h-1))
		www.Add(www, iiw)
		s.addV(www, iw, -nh)
		www.Mul(www, big.NewInt(3)).Add(www, w)
		// Sum of x squared over the suffix by differencing square sums.
		iiw.Mul(w, big.NewInt(n)).Mul(iiw, big.NewInt(n-1))
		iiw.Sub(&s.third, iiw)
		s.addV(iiw, xz, nx)
	}
	ww.Mul(w, big.NewInt(nh))
	s.addV(ww, iw, -2)
	iw.Set(xz)
}

func (s *momentsV) shiftV(n, u, v int64, degree int) {
	s.powersV(n, degree)
	if degree == 1 {
		s.addV(&s.m[1][0], &s.m[0][1], u)
		s.addV(&s.m[1][0], &s.m[0][0], v)
		return
	}
	// Insert q = u*x+v in ascending powers. After pass k, row j>=k
	// represents z^(k-1)*(z+q)^(j-k+1) times the column's power of x.
	for k := degree; k > 0; k-- {
		for j := k; j <= degree; j++ {
			for i := 0; i <= degree-j; i++ {
				dst := &s.m[j][i]
				s.addV(dst, &s.m[j-1][i+1], u)
				s.addV(dst, &s.m[j-1][i], v)
			}
		}
	}
}

func (s *momentsV) collectV(n, a, b, d int64, degree int) {
	for {
		u, slope := floorV(a, d)
		v, offset := floorV(b, d)
		// For the residual line write slope*n+offset = d*h+r.
		// Level h-i covers floor((d*i+r)/slope) positions on the right.
		h, r := heightV(n, slope, offset, d)
		// At least one nonempty strip implies 0 < slope < d.
		more := h > 1 || h == 1 && r >= slope
		if more && degree > 1 {
			s.collectV(h, d, r, slope, degree)
			s.stripsV(n, h, degree)
		}
		if u != 0 || v != 0 {
			s.shiftV(n, u, v, degree)
		}
		if degree > 1 || !more {
			return
		}
		// Summing widths preserves the first moment. No return pass.
		n, a, b, d = h, d, r, slope
	}
}

func solveV(n, a, b, d int64, c [10]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	if n <= 64 {
		// Both endpoint numerators fit within 64*10^15. Monotonicity
		// bounds |y| by 2048, and every partial sum by
		// 64*10*10^6*2048^3 < 2^63. The limit itself is <= 2048*10^15.
		end, limit := a*(n-1)+b, 2048*d
		if b >= -limit && b <= limit && end >= -limit && end <= limit {
			var total int64
			for x := int64(0); x < n; x++ {
				y, _ := floorV(a*x+b, d)
				total += c[0] + x*(c[1]+x*(c[3]+x*c[6])) +
					y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9]))
			}
			return big.NewInt(total)
		}
	}
	var s momentsV
	degree, pure := 0, -1
	index := 0
	for k := 0; k <= 3; k++ {
		for j := 0; j <= k; j++ {
			if c[index] != 0 {
				if j == 0 {
					pure = k
				} else {
					degree = k
				}
			}
			index++
		}
	}
	if degree > 0 {
		s.collectV(n, a, b, d, degree)
	}
	if pure >= 0 {
		s.powersV(n, pure)
	}
	total := new(big.Int)
	index = 0
	for k := 0; k <= 3; k++ {
		for j := 0; j <= k; j++ {
			s.addV(total, &s.m[j][k-j], c[index])
			index++
		}
	}
	return total
}
