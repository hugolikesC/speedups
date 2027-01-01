package main

import (
	"math"
	"math/big"
	"math/bits"
)

// For a positive quadratic coefficient, g(x) <= 0 is equivalent to
// (2*a*x+b)^2 <= b*b-4*a*c. A negative radius means an empty interval.
func radiusAS(a, b, c int64) (int64, bool) {
	if b < 0 {
		b = -b
	}
	if c == 0 {
		return b, true
	}
	hi, lo := bits.Mul64(uint64(b), uint64(b))
	subtract := c > 0
	if c < 0 {
		c = -c
	}
	h, l := bits.Mul64(uint64(4*a), uint64(c))
	var k uint64
	if subtract {
		lo, k = bits.Sub64(lo, l, 0)
		hi, k = bits.Sub64(hi, h, k)
		if k != 0 {
			return -1, false
		}
	} else {
		lo, k = bits.Add64(lo, l, 0)
		hi, _ = bits.Add64(hi, h, k)
	}
	// D fits in 104 bits. Use a floating estimate only as a starting
	// point and certify the exact integer remainder 0 <= D-r*r <= 2*r.
	r := uint64(math.Sqrt(float64(hi)*0x1p64 + float64(lo)))
	for {
		h, l = bits.Mul64(r, r)
		l, k = bits.Sub64(lo, l, 0)
		h, k = bits.Sub64(hi, h, k)
		switch {
		case k != 0:
			r--
		case h != 0 || l > 2*r:
			r++
		default:
			return int64(r), l == 0
		}
	}
}

// Signed two's complement, least significant word first. Each scaled
// prefix, even for differences of charges, is bounded by
// 12 * 4 * 2e6 * (1e15)^4. Combining three fits comfortably in 256 bits.
type wideAS [4]uint64

func signedAS(v int64) wideAS {
	mask := uint64(v >> 63)
	return wideAS{uint64(v), mask, mask, mask}
}

func (z *wideAS) stepAS(x uint64, add int64, top int) {
	// The initial carry is signed. Each next carry lies in [-1,x].
	carry := uint64(add)
	for i := 0; i < top; i++ {
		hi, lo := bits.Mul64(z[i], x)
		v, bit := bits.Add64(lo, carry, 0)
		z[i] = v
		carry = hi + bit + uint64(int64(carry)>>63)
	}
	z[top] = z[top]*x + carry
}

func (z *wideAS) addAS(v wideAS) {
	var carry uint64
	for i := range z {
		z[i], carry = bits.Add64(z[i], v[i], carry)
	}
}

func (z *wideAS) subAS(v wideAS) {
	var borrow uint64
	for i := range z {
		z[i], borrow = bits.Sub64(z[i], v[i], borrow)
	}
}

// Return 12 times the sum on [0,x), or 12 times the charge at x.
// Combining the power sums before evaluation leaves one Horner chain.
func valueAS(x int64, charge [4]int64, point bool) wideAS {
	a, b, c, d := charge[0], charge[1], charge[2], charge[3]
	last := x
	if point {
		a, b, c, d = 12*a, 12*b, 12*c, 12*d
		last = 1
	} else {
		a, b, c, d = 12*a-6*b+2*c, 6*b-6*c+3*d, 4*c-6*d, 3*d
	}
	// The largest leading coefficient for a prefix is 6e6.
	// Through x=1000, even all absolute terms sum to less than 6.1e18.
	if x <= 1000 {
		return signedAS((((d*x+c)*x+b)*x + a) * last)
	}
	// The first two steps fit in 128 bits (at most 2.5e37),
	// or in int64 through x=500000. The third fits in 192 bits.
	var z wideAS
	if x <= 500000 || d == 0 && c == 0 {
		z = signedAS((d*x+c)*x + b)
	} else {
		z = signedAS(d)
		z.stepAS(uint64(x), c, 1)
		z.stepAS(uint64(x), b, 1)
		z[2] = uint64(int64(z[1]) >> 63)
	}
	z.stepAS(uint64(x), a, 2)
	z[3] = uint64(int64(z[2]) >> 63)
	if !point {
		z.stepAS(uint64(x), 0, 3)
	}
	return z
}

func (z wideAS) resultAS() *big.Int {
	negative := int64(z[3]) < 0
	if negative {
		var magnitude wideAS
		magnitude.subAS(z)
		z = magnitude
	}
	var out big.Int
	if z[3]|z[2]|z[1] == 0 {
		out.SetUint64(z[0] / 12)
	} else {
		// Since 2^64 = 12*q+4, even the carry between words
		// needs only single-word division by a constant.
		const q = ^uint64(0) / 12
		var rem uint64
		for i := 3; i >= 0; i-- {
			tail := 4*rem + z[i]%12
			z[i], rem = rem*q+z[i]/12+tail/12, tail%12
		}
		if bits.UintSize == 64 {
			out.SetBits([]big.Word{big.Word(z[0]), big.Word(z[1]), big.Word(z[2]), big.Word(z[3])})
		} else {
			var w [8]big.Word
			for i, x := range z {
				w[2*i], w[2*i+1] = big.Word(x), big.Word(x>>32)
			}
			out.SetBits(w[:])
		}
	}
	if negative {
		out.Neg(&out)
	}
	return &out
}

func rateAS(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	if yes == no {
		return valueAS(n, yes, false).resultAS()
	}
	// Normalize to equality or a sublevel set of a convex polynomial.
	// For strict inequality the integer test g+1 <= 0 is exact.
	c, b, a := guard[0], guard[1], guard[2]
	equal := op == "==" || op == "!="
	strict := op == "<" || op == ">="
	swap := op == ">" || op == ">=" || op == "!="
	if a < 0 || a == 0 && b < 0 {
		a, b, c = -a, -b, -c
		if !equal {
			strict, swap = !strict, !swap
		}
	}
	if swap {
		yes, no = no, yes
	}
	if strict {
		c++
	}
	if a == 0 && b == 0 || n == 1 {
		if c > 0 || equal && c != 0 {
			yes = no
		}
		if n == 1 {
			return big.NewInt(yes[0])
		}
		return valueAS(n, yes, false).resultAS()
	}
	if b >= 0 && c > 0 {
		return valueAS(n, no, false).resultAS()
	}

	// In the inequality case the inclusive bounds are left/den
	// and right/den. For equality only exact integral roots qualify.
	left, right, den := -c, -c, b
	if a != 0 {
		r, square := radiusAS(a, b, c)
		if r < 0 || equal && !square {
			return valueAS(n, no, false).resultAS()
		}
		left, right, den = -b-r, -b+r, 2*a
	} else if !equal {
		left = 0
	}
	if right < 0 {
		return valueAS(n, no, false).resultAS()
	}
	// Correct a full-domain sum only at the roots or on one interval.
	var delta [4]int64
	for i := range delta {
		delta[i] = yes[i] - no[i]
	}
	if equal {
		total := valueAS(n, no, false)
		if left >= 0 && left != right && left%den == 0 && left/den < n {
			total.addAS(valueAS(left/den, delta, true))
		}
		if right%den == 0 && right/den < n {
			total.addAS(valueAS(right/den, delta, true))
		}
		return total.resultAS()
	}
	lo := int64(0)
	if left > 0 {
		lo = (left + den - 1) / den
	}
	hi := min(n, right/den+1)
	if lo >= hi {
		return valueAS(n, no, false).resultAS()
	}
	var total wideAS
	if hi == n {
		total = valueAS(n, yes, false)
	} else {
		total = valueAS(n, no, false)
		total.addAS(valueAS(hi, delta, false))
	}
	if lo > 0 {
		total.subAS(valueAS(lo, delta, false))
	}
	return total.resultAS()
}
