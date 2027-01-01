package main

import (
	"math"
	"math/big"
	"math/bits"
)

// Four little-endian limbs in two's complement. Even for a difference
// of two charges, the absolute sum is below 4*2*10^6*(10^15)^4 < 2^223.
// This leaves room for intermediate prefix terms. Limb carries beyond
// bit 255 are discarded, and only the final answer needs a big.Int.
type wideD [4]uint64

func signedD(x int64) wideD {
	s := uint64(x >> 63)
	return wideD{uint64(x), s, s, s}
}

// Sign-correct the upper word of a signed 64 by 64 bit product.
func productD(x, y int64) wideD {
	h, l := bits.Mul64(uint64(x), uint64(y))
	h -= uint64(x>>63) & uint64(y)
	h -= uint64(y>>63) & uint64(x)
	s := uint64(int64(h) >> 63)
	return wideD{l, h, s, s}
}

func (v wideD) addD(w wideD) wideD {
	var carry uint64
	v[0], carry = bits.Add64(v[0], w[0], 0)
	v[1], carry = bits.Add64(v[1], w[1], carry)
	v[2], carry = bits.Add64(v[2], w[2], carry)
	v[3], _ = bits.Add64(v[3], w[3], carry)
	return v
}

func (v wideD) subD(w wideD) wideD {
	var borrow uint64
	v[0], borrow = bits.Sub64(v[0], w[0], 0)
	v[1], borrow = bits.Sub64(v[1], w[1], borrow)
	v[2], borrow = bits.Sub64(v[2], w[2], borrow)
	v[3], _ = bits.Sub64(v[3], w[3], borrow)
	return v
}

// Multiply by a nonnegative factor. Add the high halves one word over.
func (v wideD) timesD(k int64) wideD {
	x := uint64(k)
	h0, l0 := bits.Mul64(v[0], x)
	h1, l1 := bits.Mul64(v[1], x)
	h2, l2 := bits.Mul64(v[2], x)
	var carry uint64
	v[0] = l0
	v[1], carry = bits.Add64(l1, h0, 0)
	v[2], carry = bits.Add64(l2, h1, carry)
	v[3], _ = bits.Add64(v[3]*x, h2, carry)
	return v
}

func (v wideD) integerD() *big.Int {
	s := uint64(int64(v[0]) >> 63)
	if v[1] == s && v[2] == s && v[3] == s {
		return big.NewInt(int64(v[0]))
	}
	negative := int64(v[3]) < 0
	if negative {
		v = wideD{}.subD(v)
	}
	// SetBits takes ownership of this result's private words.
	words := make([]big.Word, 256/bits.UintSize)
	for i := range words {
		pos := i * bits.UintSize
		words[i] = big.Word(v[pos/64] >> uint(pos%64))
	}
	out := new(big.Int).SetBits(words)
	if negative {
		out.Neg(out)
	}
	return out
}

// For T=n*(n-1)/2 the four power sums on [0,n) are n, T,
// T*(2*n-1)/3 and T*T. Factoring T outside the inner expression
// permits division by three on a single small factor.
func prefixD(n int64, p [4]int64) wideD {
	if n == 0 || p == [4]int64{} {
		return wideD{}
	}
	if n <= 2048 {
		// 2*10^6 times (2^11+2^21+2^33+2^42) fits in int64.
		t := n * (n - 1) / 2
		return signedD(n*p[0] + t*p[1] + (t*(2*n-1)/3)*p[2] + t*t*p[3])
	}
	base := productD(n, p[0])
	if p[1] == 0 && p[2] == 0 && p[3] == 0 {
		return base
	}
	// Halve the even member of n and n-1, retaining the odd one.
	u, v := n/2, (n-1)|1
	if p[2] == 0 && p[3] == 0 {
		return base.addD(productD(p[1], u).timesD(v))
	}
	// u*v=T. Move a factor of 3 from T into the bracket unless
	// the quadratic multiplier itself is divisible by 3.
	scale, k, x, y := int64(3), 2*n-1, u, v
	switch {
	case k%3 == 0:
		scale, k = 1, k/3
	case u%3 == 0:
		x /= 3
	default:
		y /= 3
	}
	inner := productD(scale*p[3], u).timesD(v)
	inner = inner.addD(productD(k, p[2])).addD(signedD(scale * p[1]))
	return base.addD(inner.timesD(x).timesD(y))
}

func pointD(x int64, p [4]int64) wideD {
	if x <= 16384 { // Each coefficient is at most 2*10^6, and x^3 <= 2^42.
		return signedD(p[0] + x*(p[1]+x*(p[2]+x*p[3])))
	}
	v := productD(x, p[3]).addD(signedD(p[2]))
	v = v.timesD(x).addD(signedD(p[1]))
	return v.timesD(x).addD(signedD(p[0]))
}

// Return floor(sqrt(b*b-4*a*c)) and whether the discriminant is
// square. A negative discriminant returns -1. Its magnitude is below
// 2^105 even after shifting the constant to handle strict inequalities.
func radiusD(a, b, c int64) (int64, bool) {
	if c == 0 {
		return max(b, -b), true
	}
	delta := productD(b, b).subD(productD(4*a, c))
	hi, lo := delta[1], delta[0]
	if int64(hi) < 0 {
		return -1, false
	}
	// Floating point only proposes a root. Accept it or its predecessor
	// only on the exact certificate 0 <= delta - r*r <= 2*r.
	r := uint64(math.Sqrt(float64(hi)*0x1p64 + float64(lo)))
	h, l := bits.Mul64(r, r)
	if h > hi || h == hi && l > lo {
		r--
		h, l = bits.Mul64(r, r)
	}
	rem, br := bits.Sub64(lo, l, 0)
	upper, br := bits.Sub64(hi, h, br)
	if br == 0 && upper == 0 && rem <= 2*r {
		return int64(r), rem == 0
	}
	// Integer Newton fallback from a strict upper bound. Each divisor
	// is at least the floor root and greater than hi, so Div64 fits.
	r = 1 << 53
	for r > 0 {
		q, remainder := bits.Div64(hi, lo, r)
		if q >= r {
			return int64(r), q == r && remainder == 0
		}
		r = (r + q) / 2
	}
	return 0, true
}

func rateD(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	if n == 0 || yes == no {
		return prefixD(n, yes).integerD()
	}
	c, b, a := guard[0], guard[1], guard[2]
	// Reduce to a zero test or a closed sublevel set. Since g is
	// integral, strict negativity is equivalent to g+1 <= 0.
	equal := op == "==" || op == "!="
	if op == "!=" || op == ">" || op == ">=" {
		yes, no = no, yes
	}
	if op == "<" || op == ">=" {
		c++
	}
	if n <= 8 {
		// At x<=7, |g| <= 57*2*10^15+1 and the sum fits easily.
		var sum int64
		for x := int64(0); x < n; x++ {
			g := c + x*(b+x*a)
			p := no
			if g == 0 || !equal && g < 0 {
				p = yes
			}
			sum += p[0] + x*(p[1]+x*(p[2]+x*p[3]))
		}
		return big.NewInt(sum)
	}
	if a < 0 || a == 0 && b < 0 {
		a, b, c = -a, -b, -c
		if !equal {
			c++
			yes, no = no, yes
		}
	}
	if a == 0 && b == 0 {
		if c == 0 || !equal && c < 0 {
			no = yes
		}
		return prefixD(n, no).integerD()
	}
	// For an increasing line only the right boundary matters. For
	// a positive quadratic, (2*a*x+b)^2 <= b^2-4*a*c is exact.
	low, high, den := int64(-1), -c, b
	if a > 0 {
		if c > 0 && a+b >= 0 {
			return prefixD(n, no).integerD()
		}
		radius, square := radiusD(a, b, c)
		if radius < 0 || equal && !square {
			return prefixD(n, no).integerD()
		}
		low, high, den = -b-radius, -b+radius, 2*a
	}
	if high < 0 {
		return prefixD(n, no).integerD()
	}
	// Both endpoint numerators have magnitude below 7*10^15.
	// After clipping, lo*den <= max(0,low)+den and (hi-1)*den <= high.
	lo, hi := (max(int64(0), low)+den-1)/den, min(n, high/den+1)
	if lo >= hi {
		return prefixD(n, no).integerD()
	}
	if !equal && hi == n { // Make a suffix into a prefix.
		lo, hi, yes, no = 0, lo, no, yes
	}
	sum := prefixD(n, no)
	for i := range yes {
		yes[i] -= no[i]
	}
	if equal {
		if low != high && low == lo*den {
			sum = sum.addD(pointD(lo, yes))
		}
		if high == (hi-1)*den {
			sum = sum.addD(pointD(hi-1, yes))
		}
	} else if hi-lo == 1 {
		sum = sum.addD(pointD(lo, yes))
	} else if hi > lo {
		sum = sum.addD(prefixD(hi, yes)).subD(prefixD(lo, yes))
	}
	return sum.integerD()
}
