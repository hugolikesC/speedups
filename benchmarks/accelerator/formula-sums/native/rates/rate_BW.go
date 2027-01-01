package main

import (
	"math"
	"math/big"
	"math/bits"
)

// Return floor(sqrt(b^2-4ac)) and whether the discriminant is a square.
// A negative discriminant returns -1. Here a>0 and |c| may include a
// one-unit adjustment. Each product and their sum fit in 104 bits.
func discriminantBW(a, b, c int64) (int64, bool) {
	u := uint64(max(b, -b))
	if c == 0 {
		return int64(u), true
	}
	h, l := bits.Mul64(u, u)
	j, k := bits.Mul64(uint64(4*a), uint64(max(c, -c)))
	var carry uint64
	if c < 0 {
		l, carry = bits.Add64(l, k, 0)
		h, _ = bits.Add64(h, j, carry)
	} else {
		l, carry = bits.Sub64(l, k, 0)
		h, carry = bits.Sub64(h, j, carry)
		if carry != 0 {
			return -1, false
		}
	}

	// Only the initial guess uses floating point. Correct in either
	// direction until exact subtraction proves 0 <= D-s^2 <= 2s.
	s := uint64(math.Sqrt(float64(h)*0x1p64 + float64(l)))
	for {
		hi, lo := bits.Mul64(s, s)
		rem, borrow := bits.Sub64(l, lo, 0)
		top, borrow := bits.Sub64(h, hi, borrow)
		if borrow != 0 {
			s--
		} else if top != 0 || rem > 2*s {
			s++
		} else {
			return int64(s), rem == 0
		}
	}
}

// Signed two's complement, in units of 1/12. Even the difference of
// two prices has coefficients bounded by 2e6. Each scaled prefix is
// at most 24e6 * sum_{i=1}^n i^3 < 6.1e66. Three terms fit in 225
// signed bits. Allocate the returned big.Int only after combining them.
type totalBW [4]uint64

func signedBW(v int64) totalBW {
	s := uint64(v >> 63)
	return totalBW{uint64(v), s, s, s}
}

func (z totalBW) addBW(v totalBW) totalBW {
	var carry uint64
	for i := range z {
		z[i], carry = bits.Add64(z[i], v[i], carry)
	}
	return z
}

func (z totalBW) subBW(v totalBW) totalBW {
	var borrow uint64
	for i := range z {
		z[i], borrow = bits.Sub64(z[i], v[i], borrow)
	}
	return z
}

func (z totalBW) mulBW(x uint64) totalBW {
	var carry uint64
	for i := 0; i < 3; i++ {
		hi, lo := bits.Mul64(z[i], x)
		var bit uint64
		z[i], bit = bits.Add64(lo, carry, 0)
		carry = hi + bit // at most x, which never exceeds 10^15
	}
	z[3] = z[3]*x + carry
	return z
}

func (z totalBW) exactBW() *big.Int {
	if z == signedBW(int64(z[0])) {
		return big.NewInt(int64(z[0]) / 12)
	}
	neg := z[3]>>63 != 0
	if neg {
		z = totalBW{}.subBW(z)
	}
	// Divide the magnitude once. Each partial remainder is < 12.
	var rem uint64
	for i := 3; i >= 0; i-- {
		z[i], rem = bits.Div64(rem, z[i], 12)
	}
	var words [256 / bits.UintSize]big.Word
	for i := range words {
		offset := i * bits.UintSize
		words[i] = big.Word(z[offset/64] >> (offset % 64))
	}
	out := new(big.Int).SetBits(words[:])
	if neg {
		out.Neg(out)
	}
	return out
}

// The power sums give 12 times the prefix over [0,x) as x times
// a cubic. Isolated roots need just the original point charge.
func chargeBW(x int64, c [4]int64, prefix bool) totalBW {
	if prefix && x == 0 || c == [4]int64{} {
		return totalBW{}
	}
	scale := int64(12)
	if prefix {
		c = [4]int64{12*c[0] - 6*c[1] + 2*c[2], 6*c[1] - 6*c[2] + 3*c[3], 4*c[2] - 6*c[3], 3 * c[3]}
		scale = x
	}
	if x <= 1024 { // absolute scaled prefix < 6.7e18
		return signedBW((((c[3]*x+c[2])*x+c[1])*x + c[0]) * scale)
	}
	i := 3
	for i > 0 && c[i] == 0 {
		i--
	}
	v := signedBW(c[i])
	for i--; i >= 0; i-- {
		v = v.mulBW(uint64(x)).addBW(signedBW(c[i]))
	}
	return v.mulBW(uint64(scale))
}

func rateBW(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	if yes == no {
		return chargeBW(n, yes, true).exactBW()
	}
	c, b, a := guard[0], guard[1], guard[2]
	// Reduce all predicates to equality or a nonpositive test with
	// positive leading coefficient. A strict test uses g+1 <= 0.
	equal := op == "==" || op == "!="
	strict := op == "<" || op == ">="
	swap := op == "!=" || op == ">" || op == ">="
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

	if n <= 6 {
		var sum int64
		for x := int64(0); x < n; x++ {
			g := (a*x+b)*x + c
			q := no
			if g == 0 || !equal && g < 0 {
				q = yes
			}
			sum += ((q[3]*x+q[2])*x+q[1])*x + q[0]
		}
		return big.NewInt(sum)
	}
	if b >= 0 && c > 0 {
		return chargeBW(n, no, true).exactBW()
	}
	if a == 0 && b == 0 {
		if c == 0 || !equal && c < 0 {
			return chargeBW(n, yes, true).exactBW()
		}
		return chargeBW(n, no, true).exactBW()
	}

	// For a quadratic, 4a*g(x) = (2ax+b)^2-D. With integral x,
	// testing the square against D is equivalent to bounding its
	// base by +/- floor(sqrt(D)). Equality also needs D square.
	left, right, den := int64(0), -c, b
	if a != 0 {
		s, square := discriminantBW(a, b, c)
		if s < 0 || equal && !square {
			return chargeBW(n, no, true).exactBW()
		}
		left, right, den = -b-s, -b+s, 2*a
	} else if equal {
		left = right
	}
	if right < 0 {
		return chargeBW(n, no, true).exactBW()
	}

	delta := yes
	for i, v := range no {
		delta[i] -= v
	}
	if equal {
		// Only integral endpoints count. A tangent contributes once.
		ans := chargeBW(n, no, true)
		if left >= 0 && left%den == 0 && left/den < n {
			ans = ans.addBW(chargeBW(left/den, delta, false))
		}
		if right != left && right%den == 0 && right/den < n {
			ans = ans.addBW(chargeBW(right/den, delta, false))
		}
		return ans.exactBW()
	}

	lo := (max(left, 0) + den - 1) / den
	hi := min(n, right/den+1)
	if lo >= hi {
		return chargeBW(n, no, true).exactBW()
	}
	if hi == n {
		ans := chargeBW(n, yes, true)
		if lo != 0 {
			ans = ans.subBW(chargeBW(lo, delta, true))
		}
		return ans.exactBW()
	}
	ans := chargeBW(n, no, true)
	if lo+1 == hi {
		return ans.addBW(chargeBW(lo, delta, false)).exactBW()
	}
	ans = ans.addBW(chargeBW(hi, delta, true))
	if lo != 0 {
		ans = ans.subBW(chargeBW(lo, delta, true))
	}
	return ans.exactBW()
}
