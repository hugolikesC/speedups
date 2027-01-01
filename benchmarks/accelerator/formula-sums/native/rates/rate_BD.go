package main

import (
	"math"
	"math/big"
	"math/bits"
)

// Return the integer square root of b²-4ac (-1 if negative) and exactness.
// Even after shifting a strict guard, b²+4a|c| is below 2^104.
func rootBD(a, b, c int64) (int64, bool) {
	b = max(b, -b)
	if c == 0 {
		return b, true
	}
	hi, lo := bits.Mul64(uint64(b), uint64(b))
	u, v := bits.Mul64(uint64(4*a), uint64(max(c, -c)))
	var bit uint64
	if c > 0 {
		lo, bit = bits.Sub64(lo, v, 0)
		hi, bit = bits.Sub64(hi, u, bit)
		if bit != 0 {
			return -1, false
		}
	} else {
		lo, bit = bits.Add64(lo, v, 0)
		hi, _ = bits.Add64(hi, u, bit)
	}

	// Correct a possible upward rounding of sqrt(k²-1) before checking.
	r := uint64(math.Sqrt(float64(hi)*0x1p64 + float64(lo)))
	u, v = bits.Mul64(r, r)
	if u > hi || (u == hi && v > lo) {
		r--
		u, v = bits.Mul64(r, r)
	}
	// r is correct iff 0 <= D-r² <= 2r, and r is below 2^53.
	rest, borrow := bits.Sub64(lo, v, 0)
	top, borrow := bits.Sub64(hi, u, borrow)
	if borrow == 0 && top == 0 && rest <= 2*r {
		return int64(r), rest == 0
	}
	var exact, t big.Int
	exact.SetUint64(hi).Lsh(&exact, 64).Add(&exact, t.SetUint64(lo))
	t.Sqrt(&exact)
	result := t.Int64()
	return result, t.Mul(&t, &t).Cmp(&exact) == 0
}

// For n<=2048 even the charge differences fit the bound on total cost
// 2*10^6*(2^11 + 2^21 + 2^32 + 2^42) < 2^63.
func smallBD(n int64, c [4]int64) int64 {
	t := n * (n - 1) / 2
	return n*c[0] + t*(c[1]+t*c[3]) + t*(2*n-1)/3*c[2]
}

// Twelve times a total, in two's complement. Four Horner steps with
// |coefficients| < 2^26 and n < 2^50, summed up to three times, fit.
type amountBD [4]uint64

func fromBD(x int64) amountBD {
	sign := uint64(x >> 63)
	return amountBD{uint64(x), sign, sign, sign}
}

// z = n*z + carry. Sign extension plus the unsigned carry bit
// keeps each new signed carry in [-1,n].
func (z *amountBD) stepBD(n uint64, carry int64) {
	for i := range z {
		hi, lo := bits.Mul64(z[i], n)
		word, bit := bits.Add64(lo, uint64(carry), 0)
		z[i] = word
		carry = int64(hi) + int64(bit) + (carry >> 63)
	}
}

func (z *amountBD) addBD(x amountBD) {
	var bit uint64
	for i := range z {
		z[i], bit = bits.Add64(z[i], x[i], bit)
	}
}

func (z *amountBD) subBD(x amountBD) {
	var bit uint64
	for i := range z {
		z[i], bit = bits.Sub64(z[i], x[i], bit)
	}
}

// Divide once. Only the result needs a variable-sized representation.
func (z amountBD) integerBD() *big.Int {
	sign := int64(1)
	if z[3]>>63 != 0 {
		var magnitude amountBD
		magnitude.subBD(z)
		z, sign = magnitude, -1
	}
	if z[1]|z[2]|z[3] == 0 {
		return big.NewInt(sign * int64(z[0]/12))
	}
	var remainder uint64
	for i := 3; i >= 0; i-- {
		z[i], remainder = bits.Div64(remainder, z[i], 12)
	}
	var words [256 / bits.UintSize]big.Word
	for i := range words {
		offset := i * bits.UintSize
		words[i] = big.Word(z[offset/64] >> uint(offset%64))
	}
	out := new(big.Int).SetBits(words[:])
	if sign < 0 {
		out.Neg(out)
	}
	return out
}

// Scale the prefix by twelve to clear denominators and evaluate by Horner.
func primitiveBD(n int64, c [4]int64) amountBD {
	if n <= 1024 {
		return fromBD(12 * smallBD(n, c))
	}
	x := uint64(n)
	z := fromBD(6 * c[1])
	if c[2]|c[3] != 0 {
		z = fromBD(3 * c[3])
		z.stepBD(x, 4*c[2]-6*c[3])
		z.stepBD(x, 6*c[1]-6*c[2]+3*c[3])
	}
	z.stepBD(x, 12*c[0]-6*c[1]+2*c[2])
	z.stepBD(x, 0)
	return z
}

func prefixBD(n int64, c [4]int64) *big.Int {
	if n <= 2048 {
		return big.NewInt(smallBD(n, c))
	}
	return primitiveBD(n, c).integerBD()
}

func addPointBD(out *amountBD, x int64, c [4]int64) {
	if x <= 4096 {
		// 12*2*10^6*(1+2^12+2^24+2^36) < 2^63.
		v := c[0] + x*(c[1]+x*(c[2]+x*c[3]))
		out.addBD(fromBD(12 * v))
		return
	}
	v := fromBD(12 * c[3])
	for i := 2; i >= 0; i-- {
		v.stepBD(uint64(x), 12*c[i])
	}
	out.addBD(v)
}

func rateBD(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	if n == 0 || yes == no {
		return prefixBD(n, yes)
	}

	// Normalize to g<=0 or g==0 with positive leading term.
	c, b, a := guard[0], guard[1], guard[2]
	eq := op == "==" || op == "!="
	strict := op == "<" || op == ">="
	flip := op == ">" || op == ">=" || op == "!="
	if a < 0 || (a == 0 && b < 0) {
		a, b, c = -a, -b, -c
		if !eq {
			strict, flip = !strict, !flip
		}
	}
	if flip {
		yes, no = no, yes
	}
	// An integer g<0 iff g+1<=0.
	if strict {
		c++
	}
	if n == 1 || (a == 0 && b == 0) {
		if c == 0 || (!eq && c < 0) {
			return prefixBD(n, yes)
		}
		return prefixBD(n, no)
	}
	if c > 0 && b >= -a {
		// The first forward difference is nonnegative and only increases.
		return prefixBD(n, no)
	}

	// For a quadratic, (2ax+b)^2 = 4a*g(x)+D. For <= we need only
	// floor(sqrt(D)), while equality requires the exact square. A
	// linear inequality has just one upper endpoint.
	low, high, den := -c, -c, b
	if a > 0 {
		root, square := rootBD(a, b, c)
		if root < 0 || (eq && !square) {
			return prefixBD(n, no)
		}
		low, high, den = -b-root, -b+root, 2*a
	}
	if high < 0 {
		return prefixBD(n, no)
	}
	diff := [4]int64{yes[0] - no[0], yes[1] - no[1], yes[2] - no[2], yes[3] - no[3]}
	if eq {
		out := primitiveBD(n, no)
		if low >= 0 && low%den == 0 && low/den < n {
			addPointBD(&out, low/den, diff)
		}
		if high != low && high%den == 0 && high/den < n {
			addPointBD(&out, high/den, diff)
		}
		return out.integerBD()
	}

	// Both divisions have nonnegative numerators and root < 2^52.
	lo := int64(0)
	if a > 0 && low > 0 {
		lo = (low + den - 1) / den
	}
	hi := min(n, high/den+1)
	if lo >= hi {
		return prefixBD(n, no)
	}
	if lo == 0 && hi == n {
		return prefixBD(n, yes)
	}
	if n <= 2048 {
		// Subtract first so the intermediate is itself an interval sum.
		change := smallBD(hi, diff) - smallBD(lo, diff)
		return big.NewInt(smallBD(n, no) + change)
	}
	if hi == lo+1 {
		out := primitiveBD(n, no)
		addPointBD(&out, lo, diff)
		return out.integerBD()
	}
	var out amountBD
	if hi == n {
		out = primitiveBD(n, yes)
	} else {
		out = primitiveBD(n, no)
		out.addBD(primitiveBD(hi, diff))
	}
	if lo != 0 {
		out.subBD(primitiveBD(lo, diff))
	}
	return out.integerBD()
}
