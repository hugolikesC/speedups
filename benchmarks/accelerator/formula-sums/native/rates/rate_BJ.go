package main

import (
	"math"
	"math/big"
	"math/bits"
)

// One unsigned limb times x plus signed k, with a signed carry.
// Here x <= 10^15, so the carry always fits in int64.
func limbBJ(v uint64, x, k int64) (uint64, int64) {
	hi, lo := bits.Mul64(v, uint64(x))
	lo, carry := bits.Add64(lo, uint64(k), 0)
	return lo, int64(hi+carry) + (k >> 63)
}

// All contributions have a common denominator of 12. Even three
// prefix sums of differences have magnitude below 2^225 before division.
type totalBJ [4]uint64

// Add 12 times the sum on [0,x), or 12 times just the charge at x.
func (s *totalBJ) addBJ(x int64, c [4]int64, point bool) {
	a, b, d, e, last := 3*c[3], 4*c[2]-6*c[3], 6*c[1]-6*c[2]+3*c[3], 12*c[0]-6*c[1]+2*c[2], x
	if point {
		a, b, d, e, last = 12*c[3], 12*c[2], 12*c[1], 12*c[0], 1
	}
	var w totalBJ
	if x <= 1024 {
		// Each input coefficient is at most 2*10^6 including differences.
		// The scaled prefix at 1024 is bounded by 6.7*10^18.
		t := (((a*x+b)*x+d)*x + e) * last
		sign := uint64(t >> 63)
		w = totalBJ{uint64(t), sign, sign, sign}
	} else {
		// Horner in signed limbs. After two steps the magnitude is below
		// 2.5*10^37, within 128 bits. A negative top limb needs a correction
		// of -x in the next limb when we widen the product.
		low, top := limbBJ(uint64(a), x, b)
		top -= (a >> 63) & x
		low, carry := limbBJ(low, x, d)
		top = top*x + carry
		low, carry = limbBJ(low, x, e)
		mid, carry := limbBJ(uint64(top), x, carry)
		top = carry - ((top >> 63) & x)
		w[0], carry = limbBJ(low, last, 0)
		w[1], carry = limbBJ(mid, last, carry)
		w[2], carry = limbBJ(uint64(top), last, carry)
		w[3] = uint64(carry - ((top >> 63) & last))
	}
	var carry uint64
	for i, v := range w {
		s[i], carry = bits.Add64(s[i], v, carry)
	}
}

func (s totalBJ) resultBJ() *big.Int {
	sign := uint64(int64(s[0]) >> 63)
	if s[1] == sign && s[2] == sign && s[3] == sign {
		return big.NewInt(int64(s[0]) / 12)
	}
	negative := s[3]>>63 != 0
	if negative {
		carry := uint64(1)
		for i, v := range s {
			s[i], carry = bits.Add64(^v, 0, carry)
		}
	}
	var rem uint64
	words := make([]big.Word, 256/bits.UintSize)
	for i := 3; i >= 0; i-- {
		// Two half words let each constant division use native-width inputs.
		h := rem<<32 | s[i]>>32
		l := h%12<<32 | (s[i] & 0xffffffff)
		q := h/12<<32 | l/12
		rem = l % 12
		if bits.UintSize == 64 {
			words[i] = big.Word(q)
		} else {
			words[2*i], words[2*i+1] = big.Word(q), big.Word(q>>32)
		}
	}
	result := new(big.Int).SetBits(words)
	if negative {
		result.Neg(result)
	}
	return result
}

func prefixBJ(n int64, c [4]int64) *big.Int {
	if n <= 2048 { // Undifferenced coefficients give a sum below 4.5*10^18.
		h := n * (n - 1) / 2
		return big.NewInt(n*c[0] + h*c[1] + h*(2*n-1)/3*c[2] + h*h*c[3])
	}
	var s totalBJ
	s.addBJ(n, c, false)
	return s.resultBJ()
}

// Sign of g(x) for x >= 1 and a >= 0. Once a*x+b exceeds 2^52,
// even the most negative constant cannot change the sign.
func endBJ(a, b, c, x int64) int {
	lo, hi := limbBJ(uint64(a), x, b)
	if hi > 0 || hi == 0 && lo > 1<<52 {
		return 1
	}
	t := int64(lo)
	lo, hi = limbBJ(lo, x, c)
	hi -= (t >> 63) & x
	if hi < 0 {
		return -1
	}
	if hi == 0 && lo == 0 {
		return 0
	}
	return 1
}

// Return floor(sqrt(b²-4ac)) and whether the root is exact.
// A negative discriminant returns -1. All products fit in 105 bits.
func rootBJ(a, b, c int64) (int64, bool) {
	b = max(b, -b)
	if c == 0 {
		return b, true
	}
	h, l := bits.Mul64(uint64(b), uint64(b))
	k, t := bits.Mul64(uint64(4*a), uint64(max(c, -c)))
	var carry uint64
	if c < 0 {
		l, carry = bits.Add64(l, t, 0)
		h += k + carry
	} else {
		l, carry = bits.Sub64(l, t, 0)
		h, carry = bits.Sub64(h, k, carry)
		if carry != 0 {
			return -1, false
		}
	}
	// The estimate is only a starting point. Certify 0 <= D-r² <= 2r.
	r := uint64(math.Sqrt(float64(h)*0x1p64 + float64(l)))
	for {
		u, v := bits.Mul64(r, r)
		lo, borrow := bits.Sub64(l, v, 0)
		hi, borrow := bits.Sub64(h, u, borrow)
		if borrow != 0 {
			r--
			continue
		}
		if hi != 0 || lo > 2*r {
			r++
			continue
		}
		return int64(r), lo == 0
	}
}

func rateBJ(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	if yes == no {
		return prefixBJ(n, yes)
	}
	c, b, a := guard[0], guard[1], guard[2]
	// Normalize to a convex quadratic or nondecreasing line. The chosen
	// branch is now either equality or <= 0, using integrality for < 0.
	flip := a < 0 || a == 0 && b < 0
	if flip {
		a, b, c = -a, -b, -c
	}
	equal := op == "==" || op == "!="
	if equal {
		if op == "!=" {
			yes, no = no, yes
		}
	} else {
		swap := (op[0] == '>') != flip
		if swap {
			yes, no = no, yes
		}
		if (len(op) == 1) != swap {
			c++
		}
	}
	if n == 1 || a == 0 && b == 0 {
		if c == 0 || c < 0 && !equal {
			return prefixBJ(n, yes)
		}
		return prefixBJ(n, no)
	}
	if c > 0 && b >= 0 {
		return prefixBJ(n, no)
	}
	// Convexity bounds every interior value by the larger endpoint.
	if a != 0 && c <= 0 {
		end := endBJ(a, b, c, n-1)
		if !equal && end <= 0 {
			return prefixBJ(n, yes)
		}
		if equal && c < 0 && end < 0 {
			return prefixBJ(n, no)
		}
	}

	left, right, den := int64(-1), -c, b // A rising line has no lower cut.
	if a != 0 {
		// g(x)<=0 iff |2ax+b|<=floor(sqrt(D)). Equality additionally
		// requires a square D and an integral root in the requested range.
		r, square := rootBJ(a, b, c)
		if r < 0 || equal && !square {
			return prefixBJ(n, no)
		}
		left, right, den = -b-r, -b+r, 2*a
	}
	// The upper numerator is nonnegative since b<0 or c<=0.
	delta := [4]int64{yes[0] - no[0], yes[1] - no[1], yes[2] - no[2], yes[3] - no[3]}
	var s totalBJ
	if equal {
		s.addBJ(n, no, false)
		if left >= 0 && left != right && left%den == 0 && left/den < n {
			s.addBJ(left/den, delta, true)
		}
		if right%den == 0 && right/den < n {
			s.addBJ(right/den, delta, true)
		}
		return s.resultBJ()
	}
	lo, hi := int64(0), min(n, right/den+1)
	if left > 0 {
		lo = (left + den - 1) / den
	}
	if lo >= hi {
		return prefixBJ(n, no)
	}
	// At a shared endpoint the base prefix and correction coalesce.
	if hi == n {
		s.addBJ(n, yes, false)
	} else {
		s.addBJ(n, no, false)
		s.addBJ(hi, delta, false)
	}
	if lo > 0 {
		for i := range delta {
			delta[i] = -delta[i]
		}
		s.addBJ(lo, delta, false)
	}
	return s.resultBJ()
}
