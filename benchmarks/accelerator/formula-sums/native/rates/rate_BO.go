package main

import (
	"math"
	"math/big"
	"math/bits"
)

// Normalize to an upward parabola (or a nondecreasing line) and
// either g <= 0 or g == 0. For integer values g < 0 means g+1 <= 0.
func rateBO(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	if yes == no {
		return prefixBO(n, no).bigBO()
	}
	c, b, a := guard[0], guard[1], guard[2]
	flip := a < 0 || (a == 0 && b < 0)
	if flip {
		a, b, c = -a, -b, -c
	}
	equal := op == "==" || op == "!="
	outside := op == "!=" || (!equal && (op[0] == '>') != flip)
	if outside {
		yes, no = no, yes
	}
	if !equal && (len(op) == 1) != outside {
		c++
	}

	// At x<=7 the guard is below 1.2*10^17 in magnitude.
	if n <= 8 {
		var sum int64
		for x := int64(0); x < n; x++ {
			g := (a*x+b)*x + c
			f := no
			if g == 0 || (!equal && g < 0) {
				f = yes
			}
			sum += ((f[3]*x+f[2])*x+f[1])*x + f[0]
		}
		return big.NewInt(sum)
	}
	// A positive start and a nonnegative first difference exclude all hits.
	if a == 0 && b == 0 || c > 0 && a+b >= 0 {
		if c == 0 || (!equal && c < 0) {
			no = yes
		}
		return prefixBO(n, no).bigBO()
	}

	var l, r, d int64
	if a == 0 {
		l, r, d = -c, -c, b
		if !equal {
			l = 0
		}
	} else {
		// (2*a*x+b)^2 <= b^2-4*a*c. Only the integer part of the
		// square root matters, except that equality requires a square.
		root, square := rootBO(a, b, c)
		if root < 0 || (equal && !square) {
			return prefixBO(n, no).bigBO()
		}
		l, r, d = -b-root, -b+root, 2*a
	}
	if r < 0 {
		return prefixBO(n, no).bigBO()
	}
	var delta [4]int64
	for i := range delta {
		delta[i] = yes[i] - no[i]
	}
	if equal {
		total := prefixBO(n, no)
		if l >= 0 && l%d == 0 && l/d < n {
			total.addBO(pointBO(l/d, delta))
		}
		if r != l && r%d == 0 && r/d < n {
			total.addBO(pointBO(r/d, delta))
		}
		return total.bigBO()
	}

	// The qualifying integer interval is [ceil(l/d), floor(r/d)].
	lo := max(int64(0), (l+d-1)/d)
	hi := min(n, 1+r/d)
	if lo >= hi {
		return prefixBO(n, no).bigBO()
	}
	var total numberBO
	if hi == n {
		total = prefixBO(n, yes)
	} else {
		total = prefixBO(n, no)
		total.addBO(prefixBO(hi, delta))
	}
	if lo > 0 {
		total.subBO(prefixBO(lo, delta))
	}
	return total.bigBO()
}

// The discriminant has magnitude below 2^105. The float operation
// only seeds an exact integer search. Accept s iff 0 <= D-s*s <= 2*s.
func rootBO(a, b, c int64) (int64, bool) {
	u := uint64(max(b, -b))
	if c == 0 {
		return int64(u), true
	}
	hi, lo := bits.Mul64(u, u)
	p, q := bits.Mul64(uint64(4*a), uint64(max(c, -c)))
	var carry uint64
	if c > 0 {
		lo, carry = bits.Sub64(lo, q, 0)
		hi, carry = bits.Sub64(hi, p, carry)
		if carry != 0 {
			return -1, false
		}
	} else {
		lo, carry = bits.Add64(lo, q, 0)
		hi, _ = bits.Add64(hi, p, carry)
	}
	s := uint64(math.Sqrt(float64(hi)*0x1p64 + float64(lo)))
	for {
		h, l := bits.Mul64(s, s)
		l, borrow := bits.Sub64(lo, l, 0)
		h, borrow = bits.Sub64(hi, h, borrow)
		if borrow != 0 {
			s--
		} else if h != 0 || l > 2*s {
			s++
		} else {
			return int64(s), l == 0
		}
	}
}

// Use four little-endian two's-complement limbs until the final answer.
// Even a difference charge is bounded by 2*10^6 per coefficient.
// At most three cubic prefixes with n<=10^15 fit within 225 bits.
type numberBO [4]uint64

func smallBO(v int64) numberBO {
	sign := uint64(v >> 63)
	return numberBO{uint64(v), sign, sign, sign}
}

// Product of a nonnegative index-sized factor and a signed coefficient.
func productBO(x, c int64) numberBO {
	hi, lo := bits.Mul64(uint64(x), uint64(c))
	hi -= uint64(x & (c >> 63))
	sign := uint64(int64(hi) >> 63)
	return numberBO{lo, hi, sign, sign}
}

func (v *numberBO) addBO(w numberBO) {
	var carry uint64
	for i := range v {
		v[i], carry = bits.Add64(v[i], w[i], carry)
	}
}

func (v *numberBO) subBO(w numberBO) {
	var borrow uint64
	for i := range v {
		v[i], borrow = bits.Sub64(v[i], w[i], borrow)
	}
}

// v <- v*x + c. The signed carry includes the sign extension of c.
// The high word of a limb product is below x<=10^15 for x>0.
func (v *numberBO) stepBO(x, c int64) {
	for i := range v {
		hi, lo := bits.Mul64(v[i], uint64(x))
		lo, carry := bits.Add64(lo, uint64(c), 0)
		c = int64(hi) + int64(carry) + (c >> 63)
		v[i] = lo
	}
}

// The short point and prefix paths below stay within 2^61 even for deltas.
func pointBO(x int64, c [4]int64) numberBO {
	if x <= 8192 {
		return smallBO(((c[3]*x+c[2])*x+c[1])*x + c[0])
	}
	v := smallBO(c[3])
	v.stepBO(x, c[2])
	v.stepBO(x, c[1])
	v.stepBO(x, c[0])
	return v
}

func prefixBO(t int64, c [4]int64) numberBO {
	if t <= 1024 {
		h := t * (t - 1) / 2
		return smallBO(t*c[0] + h*c[1] + h*(2*t-1)/3*c[2] + h*h*c[3])
	}
	out := productBO(t, c[0])
	if c[1] == 0 && c[2] == 0 && c[3] == 0 {
		return out
	}

	// H = t*(t-1)/2 = u*v. The nonconstant terms contribute
	// H*(c1 + (2*t-1)*c2/3 + H*c3). Divide one factor by three
	// before forming any wide product, since H*(2*t-1) is divisible.
	u, v := t/2, t-1+t%2
	m, n, q := u, v, 2*t-1
	if q%3 == 0 {
		q /= 3
	} else {
		if m%3 == 0 {
			m /= 3
		} else {
			n /= 3
		}
		c[1] *= 3
		c[3] *= 3
	}
	z := productBO(u, c[3])
	z.stepBO(v, c[1])
	if c[2] != 0 {
		z.addBO(productBO(q, c[2]))
	}
	z.stepBO(m, 0)
	z.stepBO(n, 0)
	out.addBO(z)
	return out
}

func (v numberBO) bigBO() *big.Int {
	if v == smallBO(int64(v[0])) {
		return big.NewInt(int64(v[0]))
	}
	negative := int64(v[3]) < 0
	if negative {
		var zero numberBO
		zero.subBO(v)
		v = zero
	}
	var words [256 / bits.UintSize]big.Word
	for i := range words {
		pos := i * bits.UintSize
		words[i] = big.Word(v[pos/64] >> (pos % 64))
	}
	answer := new(big.Int).SetBits(words[:])
	if negative {
		answer.Neg(answer)
	}
	return answer
}
