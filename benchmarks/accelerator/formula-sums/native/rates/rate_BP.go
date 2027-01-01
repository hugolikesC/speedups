package main

import (
	"math"
	"math/big"
	"math/bits"
)

// Accumulate twelve times the total in four little-endian limbs.
// Even three scaled prefixes with |coefficient| <= 2*10^6 are below
// 3*12*4*2*10^6*(10^15)^4 < 2^228 in magnitude. Two's complement
// arithmetic therefore gives exact signed results at every step.
type amountBP [4]uint64

func signedBP(v int64) amountBP {
	s := uint64(v >> 63)
	return amountBP{uint64(v), s, s, s}
}

func (z *amountBP) addBP(y amountBP) {
	var carry uint64
	for i := range z {
		z[i], carry = bits.Add64(z[i], y[i], carry)
	}
}

// One Horner step z = z*m+k. The multiplier is nonnegative. Sign
// extend k into the high limb, leaving a carry between -1 and m.
func (z *amountBP) stepBP(m, k int64) {
	for i, u := range z {
		hi, lo := bits.Mul64(u, uint64(m))
		digit, carry := bits.Add64(lo, uint64(k), 0)
		z[i] = digit
		k = int64(hi) + int64(carry) + (k >> 63)
	}
}

func (z amountBP) resultBP() *big.Int {
	v := int64(z[0])
	s := uint64(v >> 63)
	if z[1] == s && z[2] == s && z[3] == s {
		return big.NewInt(v / 12)
	}
	neg := z[3]>>63 != 0
	if neg {
		carry := uint64(1)
		for i, u := range z {
			z[i], carry = bits.Add64(^u, 0, carry)
		}
	}
	var words [256 / bits.UintSize]big.Word
	for i, u := range z {
		if bits.UintSize == 64 {
			words[i] = big.Word(u)
		} else {
			words[2*i], words[2*i+1] = big.Word(u), big.Word(u>>32)
		}
	}
	out := new(big.Int).SetBits(words[:])
	if neg {
		out.Neg(out)
	}
	return out.Quo(out, big.NewInt(12))
}

// Sum the powers by factoring n and its predecessor out of
// 12*n*c0 + 6*n*(n-1)*c1 + 2*n*(n-1)*(2*n-1)*c2 + 3*n²*(n-1)²*c3.
func prefixBP(n int64, c [4]int64) amountBP {
	if n == 0 || c == [4]int64{} {
		return amountBP{}
	}
	k := n - 1
	a, b, d, e := 12*c[0], 6*c[1]-2*c[2], 4*c[2], 3*c[3]
	if n <= 1024 {
		// Absolute Horner bound with the largest coefficients < 6.7e18.
		return signedBP(n * (a + k*(b+n*(d+k*e))))
	}
	z := signedBP(a)
	if b != 0 || d != 0 || e != 0 {
		z = signedBP(b)
		if d != 0 || e != 0 {
			z = signedBP(e)
			z.stepBP(k, d)
			z.stepBP(n, b)
		}
		z.stepBP(k, a)
	}
	z.stepBP(n, 0)
	return z
}

func pointBP(x int64, c [4]int64) amountBP {
	if x <= 1024 {
		return signedBP(12 * (c[0] + x*(c[1]+x*(c[2]+x*c[3]))))
	}
	z := signedBP(12 * c[3])
	for i := 2; i >= 0; i-- {
		z.stepBP(x, 12*c[i])
	}
	return z
}

// Return floor(sqrt(b*b-4*a*c)) and whether it is exact. A negative
// discriminant gives -1. The discriminant magnitude is below 2^104.
func rootBP(a, b, c int64) (int64, bool) {
	u := uint64(max(b, -b))
	hi, lo := bits.Mul64(u, u)
	h, l := bits.Mul64(uint64(4*a), uint64(max(c, -c)))
	var carry uint64
	if c < 0 {
		lo, carry = bits.Add64(lo, l, 0)
		hi += h + carry
	} else {
		lo, carry = bits.Sub64(lo, l, 0)
		hi, carry = bits.Sub64(hi, h, carry)
		if carry != 0 {
			return -1, false
		}
	}
	// The estimate is accepted only when 0 <= D-s² <= 2*s.
	s := uint64(math.Sqrt(float64(hi)*0x1p64 + float64(lo)))
	// Test the adjacent integer too when rounding crossed a square.
	for attempt := 0; attempt < 2; attempt++ {
		h, l = bits.Mul64(s, s)
		rem, borrow := bits.Sub64(lo, l, 0)
		tail, borrow := bits.Sub64(hi, h, borrow)
		if borrow != 0 {
			s--
		} else if tail == 0 && rem <= 2*s {
			return int64(s), rem == 0
		} else {
			s++
		}
	}
	s = 1 << 52
	// Exact Newton descent from an upper bound. Every iterate is
	// >= floor(sqrt(D)) > hi here, so the division always fits.
	for {
		q, r := bits.Div64(hi, lo, s)
		if q >= s {
			return int64(s), q == s && r == 0
		}
		s = (s + q) / 2
	}
}

func rateBP(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	if yes == no {
		return prefixBP(n, yes).resultBP()
	}
	c, b, a := guard[0], guard[1], guard[2]
	// Reduce to equality or <= 0. For integral values g<0 iff g+1<=0.
	equal := op == "==" || op == "!="
	if op == ">" || op == ">=" || op == "!=" {
		yes, no = no, yes
	}
	if op == "<" || op == ">=" {
		c++
	}
	if a < 0 || a == 0 && b < 0 {
		a, b, c = -a, -b, -c
		if !equal {
			c++
			yes, no = no, yes
		}
	}
	if n <= 8 {
		// |g| <= 57*2*10^15+1 and the total magnitude is below 4*10^9.
		var sum int64
		for x := int64(0); x < n; x++ {
			g := c + x*(b+a*x)
			w := no
			if g == 0 || !equal && g < 0 {
				w = yes
			}
			sum += w[0] + x*(w[1]+x*(w[2]+x*w[3]))
		}
		return big.NewInt(sum)
	}
	if a == 0 && b == 0 {
		if c == 0 || !equal && c < 0 {
			no = yes
		}
		return prefixBP(n, no).resultBP()
	}
	if c > 0 && a+b >= 0 {
		return prefixBP(n, no).resultBP()
	}

	// With a>0, g(x)<=0 iff (2*a*x+b)^2 <= D. The integer root
	// bounds both ends exactly, including nonintegral real roots.
	lo, hi, den := -c, -c, b
	if a != 0 {
		s, exact := rootBP(a, b, c)
		if s < 0 || equal && !exact {
			return prefixBP(n, no).resultBP()
		}
		lo, hi, den = -b-s, -b+s, 2*a
	} else if !equal {
		lo = 0
	}
	if hi < 0 {
		return prefixBP(n, no).resultBP()
	}
	var delta [4]int64
	for i := range delta {
		delta[i] = yes[i] - no[i]
	}
	if equal {
		total := prefixBP(n, no)
		if lo >= 0 && lo%den == 0 && lo/den < n {
			total.addBP(pointBP(lo/den, delta))
		}
		if hi != lo && hi%den == 0 && hi/den < n {
			total.addBP(pointBP(hi/den, delta))
		}
		return total.resultBP()
	}
	// Numerators including ceiling adjustment are below 1.1*10^16.
	l := (max(lo, 0) + den - 1) / den
	r := min(n, hi/den+1)
	if l >= r {
		return prefixBP(n, no).resultBP()
	}
	if l+1 == r {
		total := prefixBP(n, no)
		total.addBP(pointBP(l, delta))
		return total.resultBP()
	}
	// Use the final price on the whole prefix and correct only at
	// transitions. A transition at n needs no separate subtraction.
	var total amountBP
	if r == n {
		total = prefixBP(n, yes)
	} else {
		total = prefixBP(n, no)
		total.addBP(prefixBP(r, delta))
	}
	if l != 0 {
		for i := range delta {
			delta[i] = -delta[i]
		}
		total.addBP(prefixBP(l, delta))
	}
	return total.resultBP()
}
