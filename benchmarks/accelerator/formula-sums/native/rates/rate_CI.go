package main

import (
	"math"
	"math/big"
	"math/bits"
)

// Return floor(sqrt(b*b-4*a*c)) and whether it is exact, or -1
// for a negative discriminant. Here a>0 and |D| < 2^104.
func rootCI(a, b, c int64) (int64, bool) {
	u := uint64(max(b, -b))
	h, l := bits.Mul64(u, u)
	v, w := bits.Mul64(uint64(4*a), uint64(max(c, -c)))
	var k uint64
	if c < 0 {
		l, k = bits.Add64(l, w, 0)
		h, _ = bits.Add64(h, v, k)
	} else {
		l, k = bits.Sub64(l, w, 0)
		h, k = bits.Sub64(h, v, k)
		if k != 0 {
			return -1, false
		}
	}

	// The floating estimate is only a probe. Accept s exactly when
	// 0 <= D-s² <= 2s. Try a neighbor, then bisect the remaining range.
	lo, hi := uint64(0), uint64(1)<<52
	s := uint64(math.Sqrt(float64(h)*0x1p64 + float64(l)))
	for first := true; ; first = false {
		p, q := bits.Mul64(s, s)
		low, k := bits.Sub64(l, q, 0)
		high, k := bits.Sub64(h, p, k)
		if k != 0 {
			hi = s - 1
			s = hi
		} else if high == 0 && low <= 2*s {
			return int64(s), low == 0
		} else {
			lo = s + 1
			s = lo
		}
		if !first {
			s = (lo + hi) / 2
		}
	}
}

// Signed two's complement accumulator in units of 1/12. With |x|<=10^15
// each of at most three scaled cubic sums has magnitude below 10^68.
// Four words therefore also cover their intermediate additions.
type totalCI [4]uint64

// Add m times a cubic at x. Both factors x and m are nonnegative.
// m=x for a prefix, m=12 for a single price at an equality root.
func (t *totalCI) addCI(x, m int64, p [4]int64) {
	if m == 0 || p == [4]int64{} {
		return
	}
	var w totalCI
	if x <= 1024 {
		// The four coefficient bounds in millions are 40,30,20,6.
		// Thus even at 1024 the scaled term is below 6.7*10^18.
		v := m * (p[0] + x*(p[1]+x*(p[2]+x*p[3])))
		sign := uint64(v >> 63)
		w = totalCI{uint64(v), sign, sign, sign}
	} else {
		j := 3
		for p[j] == 0 {
			j--
		}
		sign := uint64(p[j] >> 63)
		w = totalCI{uint64(p[j]), sign, sign, sign}
		for ; j >= 0; j-- {
			var carry int64
			if j > 0 {
				carry = p[j-1]
			} else {
				x = m
			}
			// Add a signed carry to each unsigned product. Its sign
			// extends into the next word. The carry fits in int64.
			for i := range w {
				h, l := bits.Mul64(w[i], uint64(x))
				low, k := bits.Add64(l, uint64(carry), 0)
				w[i] = low
				carry = int64(h) + int64(k) + (carry >> 63)
			}
		}
	}
	var k uint64
	for i := range t {
		t[i], k = bits.Add64(t[i], w[i], k)
	}
}

// Twelve times the sum over [0,n), using the power sums for degrees
// zero to three. Only the final answer needs division.
func (t *totalCI) prefixCI(n int64, c [4]int64, sign int64) {
	if n == 0 {
		return
	}
	t.addCI(n, n, [4]int64{
		sign * (12*c[0] - 6*c[1] + 2*c[2]),
		sign * (6*c[1] - 6*c[2] + 3*c[3]),
		sign * (4*c[2] - 6*c[3]),
		sign * 3 * c[3],
	})
}

// Add the base charge and return an independent, unscaled integer.
func (t *totalCI) finishCI(n int64, c [4]int64) *big.Int {
	t.prefixCI(n, c, 1)
	sign := uint64(int64(t[0]) >> 63)
	if t[1] == sign && t[2] == sign && t[3] == sign {
		return big.NewInt(int64(t[0]) / 12)
	}
	neg := int64(t[3]) < 0
	if neg {
		var k uint64
		for i := range t {
			t[i], k = bits.Sub64(0, t[i], k)
		}
	}
	var words [256 / bits.UintSize]big.Word
	// Since 2^64 = 12*radixCI + 4, a carried remainder contributes
	// radixCI times itself plus at most 44 to the low-word residual.
	// Only single-word divisions by a constant are needed.
	const radixCI = (1 << 64) / 12
	var rem uint64
	for i := 3; i >= 0; i-- {
		residual := 4*rem + t[i]%12
		v := radixCI*rem + t[i]/12 + residual/12
		rem = residual % 12
		if bits.UintSize == 64 {
			words[i] = big.Word(v)
		} else {
			words[2*i], words[2*i+1] = big.Word(v), big.Word(v>>32)
		}
	}
	z := new(big.Int).SetBits(words[:])
	if neg {
		z.Neg(z)
	}
	return z
}

func rateCI(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	c, b, a := guard[0], guard[1], guard[2]
	// Make the leading coefficient positive. Swap charges to reduce
	// to <= or ==, shifting a strict test by one integer if needed.
	equal := op == "==" || op == "!="
	swap := op == ">" || op == ">=" || op == "!="
	if a < 0 || a == 0 && b < 0 {
		a, b, c = -a, -b, -c
		if !equal {
			swap = !swap
		}
	}
	if swap {
		yes, no = no, yes
	}
	// Complementing an inequality toggles strictness.
	if !equal && (len(op) == 1) != swap {
		c++
	}
	if n <= 8 {
		// At x<=7 even the adjusted guard fits in a signed word.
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
	var t totalCI
	if a == 0 && b == 0 {
		if c == 0 || !equal && c < 0 {
			no = yes
		}
		return t.finishCI(n, no)
	}
	// For x>=1 the test is positive if c>0 and a*x+b>=a+b>=0.
	if yes == no || c > 0 && b >= -a {
		return t.finishCI(n, no)
	}

	// For a positive quadratic, 4*a*g(x) = (2*a*x+b)^2 - D.
	// Thus the nonpositive integers lie between l/d and r/d
	// inclusive. For equality only exact, integral roots qualify.
	var l, r, d int64
	switch {
	case a == 0:
		r, d = -c, b
		if equal {
			l = r
		}
	case c == 0:
		l, r, d = min(-b, 0), max(-b, 0), a
	default:
		s, exact := rootCI(a, b, c)
		if s < 0 || equal && !exact {
			return t.finishCI(n, no)
		}
		l, r, d = -b-s, -b+s, 2*a
	}
	if r < 0 {
		return t.finishCI(n, no)
	}
	var delta [4]int64
	for i := range delta {
		delta[i] = yes[i] - no[i]
	}
	if equal {
		if l >= 0 && l%d == 0 && l/d < n {
			t.addCI(l/d, 12, delta)
		}
		if r != l && r%d == 0 && r/d < n {
			t.addCI(r/d, 12, delta)
		}
		return t.finishCI(n, no)
	}
	lo, hi := (max(l, 0)+d-1)/d, min(n, r/d+1)
	if lo < hi {
		t.prefixCI(lo, delta, -1)
		if hi == n {
			return t.finishCI(n, yes)
		}
		t.prefixCI(hi, delta, 1)
	}
	return t.finishCI(n, no)
}
