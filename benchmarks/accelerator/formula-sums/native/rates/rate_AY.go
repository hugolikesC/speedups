package main

import (
	"math"
	"math/big"
	"math/bits"
)

// Return floor(sqrt(b²-4ac)) and whether the root is integral.
// A negative discriminant returns -1. Its magnitude is below 2^105.
func radicalAY(a, b, c int64) (int64, bool) {
	if b < 0 {
		b = -b
	}
	if c == 0 {
		return b, true
	}
	h, l := bits.Mul64(uint64(b), uint64(b))
	var carry uint64
	if c < 0 {
		u, v := bits.Mul64(uint64(4*a), uint64(-c))
		l, carry = bits.Add64(l, v, 0)
		h, _ = bits.Add64(h, u, carry)
	} else {
		u, v := bits.Mul64(uint64(4*a), uint64(c))
		l, carry = bits.Sub64(l, v, 0)
		h, carry = bits.Sub64(h, u, carry)
		if carry != 0 {
			return -1, false
		}
	}

	// Accept a floating estimate only if 0 <= D-s² <= 2s exactly.
	// Try its neighbour once, then bisect the remaining integer bracket.
	s := uint64(math.Sqrt(float64(h)*0x1p64 + float64(l)))
	lo, hi := uint64(0), uint64(1)<<53
	for attempt := 0; ; attempt++ {
		u, v := bits.Mul64(s, s)
		rem, borrow := bits.Sub64(l, v, 0)
		top, under := bits.Sub64(h, u, borrow)
		if under != 0 {
			hi = s
			s--
		} else if top != 0 || rem > 2*s {
			lo = s + 1
			s++
		} else {
			return int64(s), rem == 0
		}
		if attempt != 0 {
			s = (lo + hi) / 2
		}
	}
}

// With a positive leading coefficient, g<=0 selects an inclusive
// interval. For equality return just the root positions, repeating a
// single root. In either mode reversed endpoints denote an empty set.
func spanAY(n, a, b, c int64, equality bool) (int64, int64) {
	if a == 0 {
		if c > 0 {
			return 1, 0
		}
		r := -c / b
		if !equality {
			return 0, min(r, n-1)
		}
		if r >= n || r*b != -c {
			return 1, 0
		}
		return r, r
	}
	// Successive integer differences start at a+b and increase.
	if a+b >= 0 && a+b+c > 0 {
		if c > 0 || equality && c != 0 {
			return 1, 0
		}
		return 0, 0
	}
	// 4a*g(x)=(2ax+b)²-D. The square is of an integer, so
	// floor(sqrt(D)) supplies both endpoints without rounding error.
	s, square := radicalAY(a, b, c)
	if s < 0 || s < b || equality && !square {
		return 1, 0
	}
	u, v, d := -b-s, -b+s, 2*a
	if !equality {
		return (max(u, 0) + d - 1) / d, min(v/d, n-1)
	}
	first, last := int64(n), int64(-1)
	if u >= 0 && u%d == 0 && u/d < n {
		first, last = u/d, u/d
	}
	if v%d == 0 && v/d < n {
		first, last = min(first, v/d), v/d
	}
	return first, last
}

// Coefficients of twelve times the sum for 0 <= x < k, by degree in k.
func prefixAY(c [4]int64) [5]int64 {
	return [5]int64{0, 12*c[0] - 6*c[1] + 2*c[2], 6*c[1] - 6*c[2] + 3*c[3],
		4*c[2] - 6*c[3], 3 * c[3]}
}

// Scaled prefix differences have magnitude below 2^225 even with
// twice the charge bound. Four little-endian two's-complement words
// suffice for the entire sum, including all Horner intermediates.
type totalAY [4]uint64

func evalAY(k int64, p [5]int64) totalAY {
	// For k<=1024 even the absolute Horner bound is below 6.7e18.
	if k <= 1024 {
		x := p[0] + k*(p[1]+k*(p[2]+k*(p[3]+k*p[4])))
		sign := uint64(x >> 63)
		return totalAY{uint64(x), sign, sign, sign}
	}
	i := 4
	for i > 0 && p[i] == 0 {
		i--
	}
	sign := uint64(p[i] >> 63)
	w := totalAY{uint64(p[i]), sign, sign, sign}
	for i--; i >= 0; i-- {
		// w = k*w + p[i]. A negative carry contributes -1 to
		// the next word before including the unsigned carry bit.
		carry := p[i]
		for j := range w {
			h, l := bits.Mul64(w[j], uint64(k))
			v, c := bits.Add64(l, uint64(carry), 0)
			w[j] = v
			carry = int64(h+c) + (carry >> 63)
		}
	}
	return w
}

func (t *totalAY) addAY(x totalAY) {
	var carry uint64
	for i := range t {
		t[i], carry = bits.Add64(t[i], x[i], carry)
	}
}

func (t *totalAY) subAY(x totalAY) {
	var borrow uint64
	for i := range t {
		t[i], borrow = bits.Sub64(t[i], x[i], borrow)
	}
}

func (t totalAY) resultAY() *big.Int {
	sign := uint64(int64(t[0]) >> 63)
	if t[1] == sign && t[2] == sign && t[3] == sign {
		return big.NewInt(int64(t[0]) / 12)
	}
	negative := int64(t[3]) < 0
	if negative {
		var magnitude totalAY
		magnitude.subAY(t)
		t = magnitude
	}
	var words [256 / bits.UintSize]big.Word
	for i := range words {
		offset := i * bits.UintSize
		words[i] = big.Word(t[offset/64] >> (offset % 64))
	}
	z := new(big.Int).SetBits(words[:])
	z.Quo(z, big.NewInt(12))
	if negative {
		z.Neg(z)
	}
	return z
}

func rateAY(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	c, b, a := guard[0], guard[1], guard[2]
	reversed := a < 0 || a == 0 && b < 0
	if reversed {
		a, b, c = -a, -b, -c
	}
	// Reduce every condition to g==0 or g<=0. Selecting the upper
	// side complements a lower test and exchanges strict and inclusive.
	equality := op == "==" || op == "!="
	inside, outside := &yes, &no
	if equality {
		if op == "!=" {
			inside, outside = outside, inside
		}
	} else {
		upper := (op == ">" || op == ">=") != reversed
		strict := op == "<" || op == ">"
		if upper {
			inside, outside = outside, inside
		}
		if strict != upper {
			c++ // g<0 iff g+1<=0 for integer g.
		}
	}
	if n <= 8 {
		// At x<=7 the guard and the whole total both fit in int64.
		var sum int64
		for x := int64(0); x < n; x++ {
			g := c + x*(b+x*a)
			p := outside
			if g == 0 || !equality && g < 0 {
				p = inside
			}
			sum += p[0] + x*(p[1]+x*(p[2]+x*p[3]))
		}
		return big.NewInt(sum)
	}
	if a == 0 && b == 0 || yes == no {
		if c == 0 || !equality && c < 0 {
			outside = inside
		}
		return evalAY(n, prefixAY(*outside)).resultAY()
	}
	lo, hi := spanAY(n, a, b, c, equality)
	if !equality && hi == n-1 && lo <= hi {
		// Correct a prefix instead of subtracting two long prefixes.
		inside, outside = outside, inside
		lo, hi = 0, lo-1
	}
	sum := evalAY(n, prefixAY(*outside))
	if lo <= hi {
		var d [4]int64
		for i := range d {
			d[i] = inside[i] - outside[i]
		}
		if equality || lo == hi {
			p := [5]int64{12 * d[0], 12 * d[1], 12 * d[2], 12 * d[3]}
			sum.addAY(evalAY(lo, p))
			if hi != lo {
				sum.addAY(evalAY(hi, p))
			}
		} else {
			p := prefixAY(d)
			sum.addAY(evalAY(hi+1, p))
			if lo > 0 {
				sum.subAY(evalAY(lo, p))
			}
		}
	}
	return sum.resultAY()
}
