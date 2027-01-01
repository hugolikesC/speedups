package main

import (
	"math"
	"math/big"
	"math/bits"
)

// Return floor(sqrt(b²-4ac)) and whether it is exact, or -1 for a
// negative discriminant. After strictness adjustment |c| <= 2*10^15+1,
// so the two-word discriminant has at most 104 bits.
func radicalBQ(a, b, c int64) (int64, bool) {
	u := uint64(max(b, -b))
	if c == 0 {
		return int64(u), true
	}
	h, l := bits.Mul64(u, u)
	p, q := bits.Mul64(uint64(4*a), uint64(max(c, -c)))
	var carry uint64
	if c > 0 {
		l, carry = bits.Sub64(l, q, 0)
		h, carry = bits.Sub64(h, p, carry)
		if carry != 0 {
			return -1, false
		}
	} else {
		l, carry = bits.Add64(l, q, 0)
		h, _ = bits.Add64(h, p, carry)
	}

	// Accept a floating estimate only with the integer certificate
	// 0 <= D-r² <= 2r. Try its neighbor before the exact fallback.
	r := uint64(math.Sqrt(float64(h)*0x1p64 + float64(l)))
	for range 2 {
		p, q = bits.Mul64(r, r)
		lo, borrow := bits.Sub64(l, q, 0)
		hi, borrow := bits.Sub64(h, p, borrow)
		if borrow != 0 {
			r--
		} else if hi == 0 && lo <= 2*r {
			return int64(r), lo == 0
		} else {
			r++
		}
	}
	var disc, root big.Int
	disc.SetUint64(h).Lsh(&disc, 64)
	disc.Add(&disc, root.SetUint64(l))
	root.Sqrt(&disc)
	s := root.Int64()
	return s, root.Mul(&root, &root).Cmp(&disc) == 0
}

// With a positive leading coefficient the nonpositive region is a
// single interval. Return its inclusive numerators and positive divisor.
// A negative right endpoint means no eligible nonnegative integer.
func intervalBQ(a, b, c int64, equal bool) (int64, int64, int64) {
	if a == 0 {
		if equal {
			return -c, -c, b
		}
		return 0, -c, b
	}
	// At nonnegative integer x, successive differences start at a+b.
	if c > 0 && b >= -a {
		return 0, -1, 1
	}
	// 4a*g(x)=(2ax+b)²-D. Replacing sqrt(D) by its integer floor
	// preserves the interval, but equality requires a perfect square.
	s, square := radicalBQ(a, b, c)
	if s < 0 || equal && !square {
		return 0, -1, 1
	}
	return -b - s, -b + s, 2 * a
}

// Signed little-endian two's complement. We accumulate twelve times
// the sum. With coefficient differences <= 2*10^6, even three scaled
// cubic prefixes have combined magnitude < 2^225. Four words suffice.
type totalBQ [4]uint64

func signedBQ(v int64) totalBQ {
	ext := uint64(v >> 63)
	return totalBQ{uint64(v), ext, ext, ext}
}

// Horner step z = z*x + c. The high product is below x <= 10^15.
// Adding a negative carry as an unsigned word also adds one radix,
// so subtract that radix from the carry forwarded to the next word.
func (z *totalBQ) stepBQ(x uint64, c int64) {
	for i, word := range z {
		h, l := bits.Mul64(word, x)
		low, carry := bits.Add64(l, uint64(c), 0)
		z[i] = low
		c = int64(h) + int64(carry) + (c >> 63)
	}
}

// Add either one value at t or the prefix on [0,t). With x=t-1 the
// scaled prefix is t*(12c0+x*(6c1-2c2+t*(4c2+x*3c3))).
func (s *totalBQ) chargeBQ(t int64, c [4]int64, sign int64, point bool) {
	if !point && t == 0 || c == [4]int64{} {
		return
	}
	x := t - 1
	a, b, d, e := 3*c[3], 4*c[2], 6*c[1]-2*c[2], 12*c[0]
	if point {
		x, a, b, d = t, 12*c[3], 12*c[2], 12*c[1]
	}
	var v totalBQ
	if t <= 1024 {
		// The scaled prefix is below 6.7*10^18 in absolute value.
		u := ((a*x+b)*t+d)*x + e
		if !point {
			u *= t
		}
		v = signedBQ(sign * u)
	} else {
		if a|b != 0 {
			v = signedBQ(sign * a)
			v.stepBQ(uint64(x), sign*b)
			v.stepBQ(uint64(t), sign*d)
			v.stepBQ(uint64(x), sign*e)
		} else if d != 0 {
			v = signedBQ(sign * d)
			v.stepBQ(uint64(x), sign*e)
		} else {
			v = signedBQ(sign * e)
		}
		if !point {
			v.stepBQ(uint64(t), 0)
		}
	}
	var carry uint64
	for i, w := range v {
		s[i], carry = bits.Add64(s[i], w, carry)
	}
}

// Divide the magnitude exactly once and transfer independent words to
// the result, including on platforms where a big.Word has 32 bits.
func (z totalBQ) resultBQ() *big.Int {
	ext := uint64(int64(z[0]) >> 63)
	if z[1] == ext && z[2] == ext && z[3] == ext {
		return big.NewInt(int64(z[0]) / 12)
	}
	negative := int64(z[3]) < 0
	if negative {
		var borrow uint64
		for i, w := range z {
			z[i], borrow = bits.Sub64(0, w, borrow)
		}
	}
	var rem uint64
	for i := 3; i >= 0; i-- {
		z[i], rem = bits.Div64(rem, z[i], 12)
	}
	var words [256 / bits.UintSize]big.Word
	for i := range words {
		k := i * bits.UintSize
		words[i] = big.Word(z[k/64] >> (k % 64))
	}
	v := new(big.Int).SetBits(words[:])
	if negative {
		v.Neg(v)
	}
	return v
}

func rateBQ(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	c, b, a := guard[0], guard[1], guard[2]
	// Convert the choice to equality or <= 0. Complementing a weak
	// inequality over integers replaces g by 1-g and swaps the charges.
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
	if n <= 6 {
		// Here |g(x)| < 7*10^16 and each charge is below 2*10^8.
		var sum int64
		for x := int64(0); x < n; x++ {
			g := (a*x+b)*x + c
			p := no
			if g == 0 || !equal && g < 0 {
				p = yes
			}
			sum += ((p[3]*x+p[2])*x+p[1])*x + p[0]
		}
		return big.NewInt(sum)
	}
	var sum totalBQ
	if a == 0 && b == 0 || yes == no {
		if c == 0 || !equal && c < 0 {
			no = yes
		}
		sum.chargeBQ(n, no, 1, false)
		return sum.resultBQ()
	}
	left, right, d := intervalBQ(a, b, c, equal)
	if right < 0 {
		sum.chargeBQ(n, no, 1, false)
		return sum.resultBQ()
	}
	var delta [4]int64
	for i := range delta {
		delta[i] = yes[i] - no[i]
	}
	if equal {
		sum.chargeBQ(n, no, 1, false)
		// Check divisibility before accepting a root. Count a double
		// root once and avoid the potentially overflowing product n*d.
		for i, r := range [2]int64{right, left} {
			if r >= 0 && (i == 0 || left != right) && r%d == 0 && r/d < n {
				sum.chargeBQ(r/d, delta, 1, true)
			}
		}
	} else {
		// Nonnegative left ceiling and exclusive right floor. All
		// numerators, including the rounding offset, fit below 2^54.
		lo := max(int64(0), (left+d-1)/d)
		hi := min(n, right/d+1)
		if lo >= hi {
			sum.chargeBQ(n, no, 1, false)
		} else if hi-lo == 1 {
			sum.chargeBQ(n, no, 1, false)
			sum.chargeBQ(lo, delta, 1, true)
		} else if hi == n {
			sum.chargeBQ(n, yes, 1, false)
			sum.chargeBQ(lo, delta, -1, false)
		} else {
			sum.chargeBQ(n, no, 1, false)
			sum.chargeBQ(hi, delta, 1, false)
			sum.chargeBQ(lo, delta, -1, false)
		}
	}
	return sum.resultBQ()
}
