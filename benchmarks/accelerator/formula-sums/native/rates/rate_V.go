package main

import (
	"math"
	"math/big"
	"math/bits"
)

// Even a prefix with charge differences is bounded by 8*10^6*n^4.
// Four two's-complement limbs leave room for all intermediate sums.
type amountV [4]uint64

func signedV(x int64) amountV {
	s := uint64(x >> 63)
	return amountV{uint64(x), s, s, s}
}

// x is signed, n is nonnegative. Correct the high word when the
// unsigned multiplication treated x as x + 2^64.
func productV(x, n int64) amountV {
	hi, lo := bits.Mul64(uint64(x), uint64(n))
	hi -= uint64((x >> 63) & n)
	s := uint64(int64(hi) >> 63)
	return amountV{lo, hi, s, s}
}

func (x amountV) addV(y amountV) amountV {
	a, carry := bits.Add64(x[0], y[0], 0)
	b, carry := bits.Add64(x[1], y[1], carry)
	c, carry := bits.Add64(x[2], y[2], carry)
	d, _ := bits.Add64(x[3], y[3], carry)
	return amountV{a, b, c, d}
}

func (x amountV) subV(y amountV) amountV {
	a, borrow := bits.Sub64(x[0], y[0], 0)
	b, borrow := bits.Sub64(x[1], y[1], borrow)
	c, borrow := bits.Sub64(x[2], y[2], borrow)
	d, _ := bits.Sub64(x[3], y[3], borrow)
	return amountV{a, b, c, d}
}

func (x amountV) mulV(n int64) amountV {
	v := uint64(n)
	h0, a := bits.Mul64(x[0], v)
	h1, b := bits.Mul64(x[1], v)
	h2, c := bits.Mul64(x[2], v)
	b, carry := bits.Add64(b, h0, 0)
	c, carry = bits.Add64(c, h1, carry)
	d, _ := bits.Add64(x[3]*v, h2, carry)
	return amountV{a, b, c, d}
}

func (x amountV) bigV() *big.Int {
	s := uint64(int64(x[0]) >> 63)
	if x[1] == s && x[2] == s && x[3] == s {
		return big.NewInt(int64(x[0]))
	}
	negative := int64(x[3]) < 0
	if negative {
		x = amountV{}.subV(x)
	}
	var words [256 / bits.UintSize]big.Word
	for i, v := range x {
		words[i*(64/bits.UintSize)] = big.Word(v)
		if bits.UintSize == 32 {
			words[2*i+1] = big.Word(v >> 32)
		}
	}
	z := new(big.Int).SetBits(words[:])
	if negative {
		z.Neg(z)
	}
	return z
}

// With T = n(n-1)/2, the moments are n, T, T(2n-1)/3 and T^2.
func prefixV(n int64, c [4]int64) amountV {
	if n <= 2048 {
		// Even for charge differences all intermediates are below 8.82e18 in magnitude.
		t := n * (n - 1) / 2
		return signedV(c[0]*n + t*(c[1]+c[3]*t) + c[2]*t*(2*n-1)/3)
	}
	base := productV(c[0], n)
	if c[1] == 0 && c[2] == 0 && c[3] == 0 {
		return base
	}
	// T is half the even factor times the odd factor of n and n-1.
	u, v := n/2, (n-1)|1
	// If 3 divides T, factor out T/3 and triple the other two terms.
	z, factor := 2*n-1, int64(1)
	if c[2] != 0 {
		if n%3 == 2 {
			z /= 3
		} else {
			factor = 3
		}
	}
	term := signedV(c[1] * factor)
	if c[3] != 0 {
		term = term.addV(productV(c[3]*factor, u).mulV(v))
	}
	if c[2] != 0 {
		term = term.addV(productV(c[2], z))
	}
	if factor == 3 {
		if u%3 == 0 {
			u /= 3
		} else {
			v /= 3
		}
	}
	return base.addV(term.mulV(u).mulV(v))
}

// Return floor(sqrt(b^2-4ac)) and whether the root is integral.
// A negative discriminant returns -1. Its magnitude fits in 105 bits.
func rootV(a, b, c int64) (int64, bool) {
	if b < 0 {
		b = -b
	}
	if c == 0 {
		return b, true
	}
	hi, lo := bits.Mul64(uint64(b), uint64(b))
	neg := c < 0
	if neg {
		c = -c
	}
	h, l := bits.Mul64(uint64(4*a), uint64(c))
	var carry uint64
	if neg {
		lo, carry = bits.Add64(lo, l, 0)
		hi, _ = bits.Add64(hi, h, carry)
	} else {
		lo, carry = bits.Sub64(lo, l, 0)
		hi, carry = bits.Sub64(hi, h, carry)
		if carry != 0 {
			return -1, false
		}
	}
	// The float only seeds the search. Verify 0 <= D-r^2 <= 2r
	// with integer arithmetic, correcting either rounding direction.
	r := uint64(math.Sqrt(float64(hi)*0x1p64 + float64(lo)))
	for {
		rh, rl := bits.Mul64(r, r)
		rem, borrow := bits.Sub64(lo, rl, 0)
		top, borrow := bits.Sub64(hi, rh, borrow)
		if borrow != 0 {
			r--
		} else if top != 0 || rem > 2*r {
			r++
		} else {
			return int64(r), rem == 0
		}
	}
}

func rateV(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	if yes == no {
		return prefixV(n, yes).bigV()
	}
	c, b, a := guard[0], guard[1], guard[2]
	// Orient the leading coefficient positively. Normalize to either
	// equality or <= by exchanging branches and moving strict cuts.
	reverse := a < 0 || (a == 0 && b < 0)
	if reverse {
		a, b, c = -a, -b, -c
	}
	equal := op == "==" || op == "!="
	if equal {
		if op == "!=" {
			yes, no = no, yes
		}
	} else {
		lower, strict := op == "<" || op == "<=", op == "<" || op == ">"
		if lower == reverse {
			yes, no = no, yes
			strict = !strict
		}
		if strict {
			c++
		}
	}
	if n == 1 || (a == 0 && b == 0) {
		if c == 0 || (!equal && c < 0) {
			no = yes
		}
		return prefixV(n, no).bigV()
	}
	if c > 0 && b >= -a {
		return prefixV(n, no).bigV()
	}

	// For a quadratic the normalized test is (2ax+b)^2 <= D.
	// Since 2ax+b is integral, rounding the square root down is exact.
	left, right, den := int64(0), -c, b
	if a != 0 {
		root, exact := rootV(a, b, c)
		if root < 0 || (equal && !exact) {
			return prefixV(n, no).bigV()
		}
		left, right, den = -b-root, -b+root, 2*a
	} else if equal {
		left = right
	}
	delta := yes
	for i := range delta {
		delta[i] -= no[i]
	}
	if equal {
		// Only distinct integral roots inside the request can contribute.
		out := prefixV(n, no)
		for i, num := range [2]int64{left, right} {
			if num < 0 || (i == 1 && left == right) {
				continue
			}
			x := num / den
			if x < n && x*den == num {
				v := productV(delta[3], x).addV(signedV(delta[2]))
				v = v.mulV(x).addV(signedV(delta[1]))
				out = out.addV(v.mulV(x).addV(signedV(delta[0])))
			}
		}
		return out.bigV()
	}
	if right < 0 {
		return prefixV(n, no).bigV()
	}
	hi := min(n, right/den+1)
	if left <= 0 {
		if hi == n {
			return prefixV(n, yes).bigV()
		}
		return prefixV(n, no).addV(prefixV(hi, delta)).bigV()
	}
	lo := (left + den - 1) / den
	if lo >= hi {
		return prefixV(n, no).bigV()
	}
	if hi == n {
		return prefixV(n, yes).subV(prefixV(lo, delta)).bigV()
	}
	return prefixV(n, no).addV(prefixV(hi, delta)).subV(prefixV(lo, delta)).bigV()
}
