package main

import (
	"math"
	"math/big"
	"math/bits"
)

// For a > 0 return floor(sqrt(b^2-4ac)) and whether the root is exact.
// A negative discriminant is represented by -1.
func rootAM(a, b, c int64) (int64, bool) {
	if b < 0 {
		b = -b
	}
	if c == 0 {
		return b, true
	}
	hi, lo := bits.Mul64(uint64(b), uint64(b))
	if c > 0 {
		h, l := bits.Mul64(uint64(4*a), uint64(c))
		var borrow uint64
		lo, borrow = bits.Sub64(lo, l, 0)
		hi, borrow = bits.Sub64(hi, h, borrow)
		if borrow != 0 {
			return -1, false
		}
	} else {
		h, l := bits.Mul64(uint64(4*a), uint64(-c))
		var carry uint64
		lo, carry = bits.Add64(lo, l, 0)
		hi, _ = bits.Add64(hi, h, carry)
	}
	// D fits 104 bits. Only accept an estimate once the exact remainder
	// proves s^2 <= D < (s+1)^2, including just below a large square.
	s := uint64(math.Sqrt(float64(hi)*0x1p64 + float64(lo)))
	for {
		h, l := bits.Mul64(s, s)
		low, borrow := bits.Sub64(lo, l, 0)
		high, borrow := bits.Sub64(hi, h, borrow)
		if borrow != 0 {
			s--
		} else if high != 0 || low > 2*s {
			s++
		} else {
			return int64(s), low == 0
		}
	}
}

// Four little-endian words in two's complement. Even a charge difference
// summed over 10^15 points, scaled by 12, is below 2^225 in magnitude.
type totalAM [4]uint64

func signedAM(x int64) totalAM {
	m := uint64(x >> 63)
	return totalAM{uint64(x), m, m, m}
}

// Multiply by a nonnegative index and add one signed coefficient.
// The carry into the next word is between -1 and x.
func (s *totalAM) stepAM(x uint64, carry int64) {
	for i, v := range s {
		h, l := bits.Mul64(v, x)
		low, c := bits.Add64(l, uint64(carry), 0)
		s[i] = low
		carry = int64(h+c) + (carry >> 63)
	}
}

func (s *totalAM) addAM(t totalAM, subtract bool) {
	var mask, carry uint64
	if subtract {
		mask, carry = ^uint64(0), 1
	}
	for i, v := range t {
		s[i], carry = bits.Add64(s[i], v^mask, carry)
	}
}

// Evaluate 12 times the charge at x or its sum over [0,x).
// The prefix polynomial has a factor x and integer coefficients after scaling.
func valueAM(x int64, c [4]int64, point bool) totalAM {
	if c[0]|c[1]|c[2]|c[3] == 0 {
		return totalAM{}
	}
	if point {
		for i := range c {
			c[i] *= 12
		}
	} else {
		c = [4]int64{12*c[0] - 6*c[1] + 2*c[2], 6*c[1] - 6*c[2] + 3*c[3], 4*c[2] - 6*c[3], 3 * c[3]}
	}
	// With input differences at most 2*10^6 the short path fits int64.
	if x <= 1024 {
		v := ((c[3]*x+c[2])*x+c[1])*x + c[0]
		if !point {
			v *= x
		}
		return signedAM(v)
	}
	i := 3
	for i > 0 && c[i] == 0 {
		i--
	}
	s := signedAM(c[i])
	for i > 0 {
		i--
		s.stepAM(uint64(x), c[i])
	}
	if !point {
		s.stepAM(uint64(x), 0)
	}
	return s
}

func (s totalAM) resultAM() *big.Int {
	neg := s[3]>>63 != 0
	if neg {
		var mag totalAM
		mag.addAM(s, true)
		s = mag
	}
	if s[1]|s[2]|s[3] == 0 {
		v := int64(s[0] / 12)
		if neg {
			v = -v
		}
		return big.NewInt(v)
	}
	words := make([]big.Word, 256/bits.UintSize)
	var rem uint64
	// Divide in base 2^32 so the divisor stays a native constant.
	for i := 3; i >= 0; i-- {
		h := rem<<32 | s[i]>>32
		l := (h%12)<<32 | uint64(uint32(s[i]))
		rem = l % 12
		if bits.UintSize == 64 {
			words[i] = big.Word((h/12)<<32 | l/12)
		} else {
			words[2*i], words[2*i+1] = big.Word(l/12), big.Word(h/12)
		}
	}
	out := new(big.Int).SetBits(words)
	if neg {
		out.Neg(out)
	}
	return out
}

func rateAM(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	if yes == no {
		return valueAM(n, yes, false).resultAM()
	}
	c, b, a := guard[0], guard[1], guard[2]
	if n == 1 {
		a, b = 0, 0
	}
	// Normalize to an upward parabola or increasing line and either
	// equality or <= 0. A strict test shifts the integer constant by one.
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
		strict := op == "<" || op == ">"
		if (op == "<" || op == "<=") == flip {
			yes, no = no, yes
			strict = !strict
		}
		if strict {
			c++
		}
	}
	if a == 0 && b == 0 {
		if c == 0 || c < 0 && !equal {
			no = yes
		}
		return valueAM(n, no, false).resultAM()
	}
	if b >= 0 && c >= 0 {
		sum := valueAM(n, no, false)
		if c == 0 { // Only x=0 qualifies.
			sum.addAM(signedAM(12*(yes[0]-no[0])), false)
		}
		return sum.resultAM()
	}
	left, right, den := int64(0), -c, b
	if a != 0 {
		// 4ag(x) = (2ax+b)^2 - D. Integer coordinates let us
		// replace sqrt(D) by its floor on both inclusive sides.
		s, exact := rootAM(a, b, c)
		if s < 0 || equal && !exact {
			return valueAM(n, no, false).resultAM()
		}
		left, right, den = -b-s, -b+s, 2*a
	} else if equal {
		left = right
	}
	if right < 0 {
		return valueAM(n, no, false).resultAM()
	}
	if equal {
		sum := valueAM(n, no, false)
		for i := range yes {
			yes[i] -= no[i]
		}
		for i, num := range [2]int64{right, left} {
			if num < 0 || i == 1 && left == right {
				continue
			}
			if x := num / den; x < n && x*den == num {
				sum.addAM(valueAM(x, yes, true), false)
			}
		}
		return sum.resultAM()
	}
	lo, hi := int64(0), min(n, right/den+1)
	if left > 0 {
		lo = (left-1)/den + 1
	}
	if lo >= hi {
		return valueAM(n, no, false).resultAM()
	}
	if hi == n {
		if lo == 0 {
			return valueAM(n, yes, false).resultAM()
		}
		// Complement a suffix to save one prefix evaluation.
		yes, no = no, yes
		lo, hi = 0, lo
	}
	sum := valueAM(n, no, false)
	for i := range yes {
		yes[i] -= no[i]
	}
	sum.addAM(valueAM(hi, yes, false), false)
	if lo != 0 {
		sum.addAM(valueAM(lo, yes, false), true)
	}
	return sum.resultAM()
}
