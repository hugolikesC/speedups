package main

import (
	"math"
	"math/big"
	"math/bits"
)

// Return floor(sqrt(b²-4ac)), or -1 for a negative discriminant or
// a nonsquare when exact is requested. Here a>0. The discriminant is
// below 2^104. Only the initial guess uses floating point.
func rootCJ(a, b, c int64, exact bool) int64 {
	if b < 0 {
		b = -b
	}
	h, l := bits.Mul64(uint64(b), uint64(b))
	u, v := bits.Mul64(uint64(4*a), uint64(c))
	u -= uint64((c >> 63) & (4 * a)) // sign-extend the product for negative c
	l, borrow := bits.Sub64(l, v, 0)
	h -= u + borrow
	// A square modulo 16 is 0, 1, 4 or 9.
	if int64(h) < 0 || exact && (0x213>>(l&15))&1 == 0 {
		return -1
	}
	q := uint64(math.Sqrt(float64(h)*0x1p64 + float64(l)))
	lo, hi := uint64(0), uint64(1)<<52
	for first := true; ; first = false {
		u, v := bits.Mul64(q, q)
		r, borrow := bits.Sub64(l, v, 0)
		s, borrow := bits.Sub64(h, u, borrow)
		// q is valid exactly when 0 <= D-q² <= 2q. Correct
		// an adjacent miss immediately, then bisect if needed.
		if borrow != 0 {
			hi, q = q, q-1
		} else if s != 0 || r > 2*q {
			lo, q = q+1, q+1
		} else {
			if exact && r != 0 {
				return -1
			}
			return int64(q)
		}
		if !first {
			q = (lo + hi) / 2
		}
	}
}

// g is convex or increasing linear, with m the final index.
// Return the inclusive sublevel interval, or just its integral roots
// for equality. A single root has l==r. An empty result has l>r.
func spanCJ(m, a, b, c int64, exact bool) (int64, int64) {
	if a == 0 {
		if c > 0 {
			return 1, 0
		}
		x := -c / b
		if !exact {
			return 0, min(x, m)
		}
		if x <= m && c%b == 0 {
			return x, x
		}
		return 1, 0
	}
	if c == 0 {
		x := -b / a
		if x <= 0 || exact && (b%a != 0 || x > m) {
			return 0, 0
		}
		return 0, min(x, m)
	}
	if c > 0 && a+b >= 0 {
		return 1, 0
	}

	// g(m)=m*k+c. Use integer quotients to test the last
	// endpoint without multiplying m*k. Leave ties to the root test.
	h, l := bits.Mul64(uint64(a), uint64(m))
	if h == 0 && l <= 4_000_000_000_000_001 {
		k := int64(l) + b
		if c < 0 && k <= (-c-1)/m {
			if exact {
				return 1, 0
			}
			return 0, m
		}
		// If the last step is nonpositive, the minimum is at m.
		if c > 0 && k+int64(l) <= a && k >= -(c-1)/m {
			return 1, 0
		}
	}

	// 4a*g(x) = (2ax+b)² - D. Never square a large endpoint.
	s := rootCJ(a, b, c, exact)
	if s < 0 || s < b {
		return 1, 0
	}
	d := 2 * a
	if !exact {
		return max(int64(0), (d-1-b-s)/d), min(m, (s-b)/d)
	}
	left, right := m+1, int64(-1)
	for _, v := range [...]int64{-b - s, -b + s} {
		if v >= 0 && v%d == 0 && v/d <= m {
			left = min(left, v/d)
			right = max(right, v/d)
		}
	}
	return left, right
}

// Signed two's complement. Even for a difference of charges, every
// Horner coefficient below has magnitude below 2^32. Four products
// by factors below 2^50 and three combined totals fit in 256 bits.
type totalCJ [4]uint64

func fromCJ(v int64) totalCJ {
	s := uint64(v >> 63)
	return totalCJ{uint64(v), s, s, s}
}

func (z *totalCJ) stepCJ(m uint64, carry int64) {
	for i, x := range z {
		h, l := bits.Mul64(x, m)
		v, c := bits.Add64(l, uint64(carry), 0)
		z[i] = v
		carry = int64(h+c) + (carry >> 63)
	}
}

func (z *totalCJ) addCJ(t totalCJ) {
	var c uint64
	for i, v := range t {
		z[i], c = bits.Add64(z[i], v, c)
	}
}

func (z totalCJ) bigCJ() *big.Int {
	if z == fromCJ(int64(z[0])) {
		return big.NewInt(int64(z[0]))
	}
	neg := z[3]>>63 != 0
	if neg {
		c := uint64(1)
		for i, v := range z {
			z[i], c = bits.Add64(^v, 0, c)
		}
	}
	var words [256 / bits.UintSize]big.Word
	for i := range words {
		k := i * bits.UintSize
		words[i] = big.Word(z[k/64] >> (k % 64))
	}
	out := new(big.Int).SetBits(words[:])
	if neg {
		out.Neg(out)
	}
	return out
}

func pointCJ(x int64, c [4]int64) totalCJ {
	if x <= 10000 { // Even 2*10^6 times the sum of powers fits int64.
		return fromCJ(c[0] + x*(c[1]+x*(c[2]+x*c[3])))
	}
	z := fromCJ(c[3])
	for i := 2; i >= 0; i-- {
		z.stepCJ(uint64(x), c[i])
	}
	return z
}

// Sum over [0,n). Write n=6m+r. The polynomial for the first
// 6m charges has integral coefficients in m. Expand the last r
// terms about 6m using sums 1, x, x² and x³ on [0,r).
func prefixCJ(n int64, c [4]int64) totalCJ {
	a, b, d, e := c[0], c[1], c[2], c[3]
	if n <= 2048 { // At the largest charge difference the sum is below 8.8e18.
		t := n * (n - 1) / 2
		return fromCJ(n*a + t*(b+t*e) + t*(2*n-1)/3*d)
	}
	m, r := uint64(n/6), n%6
	u := r * (r - 1) / 2
	v := u * (2*r - 1) / 3
	z := fromCJ(324 * e)
	z.stepCJ(m, 72*d+(216*r-108)*e)
	z.stepCJ(m, 18*b+(36*r-18)*d+(9+108*u)*e)
	z.stepCJ(m, 6*a+(6*r-3)*b+(1+12*u)*d+18*v*e)
	z.stepCJ(m, r*a+u*b+v*d+u*u*e)
	return z
}

func rateCJ(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	if n == 0 || yes == no {
		return prefixCJ(n, yes).bigCJ()
	}
	c, b, a := guard[0], guard[1], guard[2]
	exact := op == "==" || op == "!="
	// Use an equality or a non-strict sublevel test on integers.
	if op == ">" || op == ">=" || op == "!=" {
		yes, no = no, yes
	}
	if op == "<" || op == ">=" {
		c++
	}
	if n == 1 || a == 0 && b == 0 {
		if c == 0 || !exact && c < 0 {
			return prefixCJ(n, yes).bigCJ()
		}
		return prefixCJ(n, no).bigCJ()
	}
	if a < 0 || a == 0 && b < 0 {
		a, b, c = -a, -b, -c
		if !exact {
			c++
			yes, no = no, yes
		}
	}
	l, r := spanCJ(n-1, a, b, c, exact)
	if !exact && r == n-1 && l <= r {
		// A suffix can be charged as a full run minus its prefix.
		yes, no, l, r = no, yes, 0, l-1
	}
	if l > r {
		return prefixCJ(n, no).bigCJ()
	}
	z := prefixCJ(n, no)
	var delta [4]int64
	for i := range delta {
		delta[i] = yes[i] - no[i]
	}
	if exact || l == r {
		z.addCJ(pointCJ(l, delta))
		if r != l {
			z.addCJ(pointCJ(r, delta))
		}
		return z.bigCJ()
	}
	z.addCJ(prefixCJ(r+1, delta))
	if l > 0 {
		for i := range delta {
			delta[i] = -delta[i]
		}
		z.addCJ(prefixCJ(l, delta))
	}
	return z.bigCJ()
}
