package main

import (
	"math"
	"math/big"
	"math/bits"
)

// Normalize to an upward-opening quadratic (or nondecreasing line)
// tested for <= 0 or == 0. Integer strictness costs a unit shift.
func rateG(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	if n == 0 || yes == no {
		return termG(n, yes, false).valueG()
	}
	c, b, a := guard[0], guard[1], guard[2]
	equal := op == "==" || op == "!="
	if op == "!=" || op == ">" || op == ">=" {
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

	// At x <= 7 even the largest guard fits in int64.
	if n <= 8 {
		var sum int64
		for x := int64(0); x < n; x++ {
			v := (a*x+b)*x + c
			p := &no
			if v == 0 || !equal && v < 0 {
				p = &yes
			}
			sum += ((p[3]*x+p[2])*x+p[1])*x + p[0]
		}
		return big.NewInt(sum)
	}
	if a == 0 && b == 0 {
		if c == 0 || !equal && c < 0 {
			no = yes
		}
		return termG(n, no, false).valueG()
	}
	if b >= 0 && c > 0 {
		return termG(n, no, false).valueG()
	}

	// For a line only the right endpoint matters. For a quadratic,
	// (2*a*x+b)^2 <= b*b-4*a*c gives two exact integer bounds.
	left, right, div := int64(-1), -c, b
	if a != 0 {
		r, square := rootG(a, b, c)
		if r < 0 || equal && !square {
			return termG(n, no, false).valueG()
		}
		left, right, div = -b-r, -b+r, 2*a
	}
	var delta [4]int64
	for i := range delta {
		delta[i] = yes[i] - no[i]
	}
	if equal {
		z := termG(n, no, false)
		if left >= 0 && left%div == 0 && left/div < n {
			z.addG(termG(left/div, delta, true))
		}
		if right != left && right >= 0 && right%div == 0 && right/div < n {
			z.addG(termG(right/div, delta, true))
		}
		return z.valueG()
	}

	// Clipping the lower bound at zero permits truncated division.
	lo := max(int64(0), (left+div-1)/div)
	hi := min(n, right/div+1)
	if right < 0 || lo >= hi {
		return termG(n, no, false).valueG()
	}
	var z totalG
	if hi == n {
		z = termG(n, yes, false)
	} else {
		z = termG(n, no, false)
		z.addG(termG(hi, delta, false))
	}
	if lo > 0 {
		z.subG(termG(lo, delta, false))
	}
	return z.valueG()
}

// Return floor(sqrt(discriminant)) and whether it is exact, or -1
// for a negative discriminant. The discriminant fits in 104 bits.
func rootG(a, b, c int64) (int64, bool) {
	if c == 0 {
		return max(b, -b), true
	}
	u := uint64(max(b, -b))
	hi, lo := bits.Mul64(u, u)
	h, l := bits.Mul64(uint64(4*a), uint64(max(c, -c)))
	var carry uint64
	if c > 0 {
		lo, carry = bits.Sub64(lo, l, 0)
		hi, carry = bits.Sub64(hi, h, carry)
		if carry != 0 {
			return -1, false
		}
	} else {
		lo, carry = bits.Add64(lo, l, 0)
		hi, _ = bits.Add64(hi, h, carry)
	}

	// The float is only a starting guess. Correct in integers until
	// 0 <= discriminant - r*r < 2*r+1, including at perfect squares.
	r := uint64(math.Sqrt(float64(hi)*0x1p64 + float64(lo)))
	for {
		h, l := bits.Mul64(r, r)
		v, borrow := bits.Sub64(lo, l, 0)
		w, borrow := bits.Sub64(hi, h, borrow)
		if borrow != 0 {
			r--
		} else if w != 0 || v > 2*r {
			r++
		} else {
			return int64(r), v == 0
		}
	}
}

// Signed two's complement, in units of 1/12. With |charge coefficient|
// <= 2*10^6 including differences, each scaled prefix at n <= 10^15
// has magnitude below 7*10^66. Three terms still fit in 225 bits.
type totalG [4]uint64

func signedG(v int64) totalG {
	s := uint64(v >> 63)
	return totalG{uint64(v), s, s, s}
}

func (z *totalG) addG(w totalG) {
	var carry uint64
	z[0], carry = bits.Add64(z[0], w[0], 0)
	z[1], carry = bits.Add64(z[1], w[1], carry)
	z[2], carry = bits.Add64(z[2], w[2], carry)
	z[3], _ = bits.Add64(z[3], w[3], carry)
}

func (z *totalG) subG(w totalG) {
	var borrow uint64
	z[0], borrow = bits.Sub64(z[0], w[0], 0)
	z[1], borrow = bits.Sub64(z[1], w[1], borrow)
	z[2], borrow = bits.Sub64(z[2], w[2], borrow)
	z[3], _ = bits.Sub64(z[3], w[3], borrow)
}

func (z *totalG) mulG(t uint64) {
	h0, l0 := bits.Mul64(z[0], t)
	h1, l1 := bits.Mul64(z[1], t)
	h2, l2 := bits.Mul64(z[2], t)
	var carry uint64
	z[0] = l0
	z[1], carry = bits.Add64(l1, h0, 0)
	z[2], carry = bits.Add64(l2, h1, carry)
	z[3], _ = bits.Add64(z[3]*t, h2, carry)
}

// Return 12 times either the prefix sum on [0,t) or the charge at t.
// Factoring t out of the prefix leaves a cubic for both cases.
func termG(t int64, p [4]int64, point bool) totalG {
	if p == [4]int64{} || t == 0 && !point {
		return totalG{}
	}
	a, b, c, d := p[0], p[1], p[2], p[3]
	if point {
		a, b, c, d = 12*a, 12*b, 12*c, 12*d
	} else {
		a, b, c, d = 12*a-6*b+2*c, 6*b-6*c+3*d, 4*c-6*d, 3*d
	}
	// The largest intermediate for this path is below 6.1*10^18.
	if t <= 1000 {
		value := ((d*t+c)*t+b)*t + a
		if !point {
			value *= t
		}
		return signedG(value)
	}
	x := uint64(t)
	z := signedG(b)
	if d|c != 0 {
		// (d*t+c)*t+b fits in 126 signed bits. A negative d
		// contributes -x to the high word of the first product.
		h, l := bits.Mul64(uint64(d), x)
		h -= x & uint64(d>>63)
		l, carry := bits.Add64(l, uint64(c), 0)
		h, _ = bits.Add64(h, uint64(c>>63), carry)
		m, l := bits.Mul64(l, x)
		l, carry = bits.Add64(l, uint64(b), 0)
		h, _ = bits.Add64(h*x+m, uint64(b>>63), carry)
		s := uint64(int64(h) >> 63)
		z = totalG{l, h, s, s}
	}
	if d|c|b != 0 {
		z.mulG(x)
		z.addG(signedG(a))
	} else {
		z = signedG(a)
	}
	if !point {
		z.mulG(x)
	}
	return z
}

func (z totalG) valueG() *big.Int {
	if v := int64(z[0]); z == signedG(v) {
		return big.NewInt(v / 12)
	}
	negative := int64(z[3]) < 0
	if negative {
		old := z
		z = totalG{}
		z.subG(old)
	}
	// Divide the magnitude by 12 in base 2^32. Each partial dividend
	// fits in uint64. SetBits uses this fresh array as result storage.
	var words [256 / bits.UintSize]big.Word
	var rem uint64
	for i := 3; i >= 0; i-- {
		h := rem<<32 | z[i]>>32
		l := (h%12)<<32 | uint64(uint32(z[i]))
		rem = l % 12
		if bits.UintSize == 64 {
			words[i] = big.Word((h/12)<<32 | l/12)
		} else {
			words[2*i], words[2*i+1] = big.Word(l/12), big.Word(h/12)
		}
	}
	out := new(big.Int).SetBits(words[:])
	if negative {
		out.Neg(out)
	}
	return out
}
