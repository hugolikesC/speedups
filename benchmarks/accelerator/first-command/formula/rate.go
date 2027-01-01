// First-pass selection from formula-sums/native/rates/rate_CO.go.
package formula

import (
	"math"
	"math/big"
	"math/bits"
)

// Signed base 2^64, least significant limb first. Up to three
// differences of prefixes fit comfortably in 256 bits (below 2^225).
type totalCO [4]uint64

func scalarCO(a int64) totalCO {
	s := uint64(a >> 63)
	return totalCO{uint64(a), s, s, s}
}

func (t totalCO) plusCO(u totalCO) totalCO {
	var c uint64
	for i := range t {
		t[i], c = bits.Add64(t[i], u[i], c)
	}
	return t
}

func (t totalCO) minusCO(u totalCO) totalCO {
	var b uint64
	for i := range t {
		t[i], b = bits.Sub64(t[i], u[i], b)
	}
	return t
}

func (t totalCO) integerCO() *big.Int {
	x := int64(t[0])
	if t == scalarCO(x) {
		return big.NewInt(x)
	}
	negative := int64(t[3]) < 0
	if negative {
		t = totalCO{}.minusCO(t)
	}
	var words [256 / bits.UintSize]big.Word
	for i := range words {
		bit := i * bits.UintSize
		words[i] = big.Word(t[bit/64] >> (bit % 64))
	}
	v := new(big.Int).SetBits(words[:])
	if negative {
		v.Neg(v)
	}
	return v
}

// Form x*n+k, allowing a signed carry k. Even 4*a is at most 8*10^15.
func digitCO(x uint64, n, k int64) (uint64, int64) {
	hi, lo := bits.Mul64(x, uint64(n))
	lo, bit := bits.Add64(lo, uint64(k), 0)
	return lo, int64(hi+bit) + (k >> 63)
}

// The top limb is signed, so remove the extra 2^64*n for negative x.
func leadCO(x, n, k int64) (uint64, int64) {
	lo, hi := digitCO(uint64(x), n, k)
	return lo, hi - ((x >> 63) & n)
}

// Horner evaluation. The leading coefficient is at most 6*10^6
// in magnitude. Two steps fit signed 128 bits, the third fits 192.
func cubicCO(n, a, b, c, d int64) (uint64, uint64, int64) {
	lo, top := leadCO(a, n, b)
	lo, carry := digitCO(lo, n, c)
	top = top*n + carry
	lo, carry = digitCO(lo, n, d)
	mid, top := leadCO(top, n, carry)
	return lo, mid, top
}

func prefixCO(n int64, p [4]int64) totalCO {
	// Twelve times the sum to n-1 is n*Q(n), for this cubic Q.
	a, b := 3*p[3], 4*p[2]-6*p[3]
	c, d := 6*(p[1]-p[2])+a, 12*p[0]-6*p[1]+2*p[2]
	if n <= 1024 {
		// Even the sum of absolute terms stays below 6.7e18.
		return scalarCO((((a*n+b)*n+c)*n + d) * n / 12)
	}
	if a|b|c == 0 {
		lo, hi := leadCO(p[0], n, 0)
		sign := uint64(hi >> 63)
		return totalCO{lo, uint64(hi), sign, sign}
	}
	// Synthetic division gives n*Q(n) = (n-r)*P(n) + r*Q(r).
	// Both terms divide by 12 exactly. Only small integers need division.
	r := n % 12
	b += a * r
	c += b * r
	d += c * r
	lo, mid, top := cubicCO(n, a, b, c, d)
	q := n / 12
	lo, carry := digitCO(lo, q, r*d/12)
	mid, carry = digitCO(mid, q, carry)
	high, last := leadCO(top, q, carry)
	return totalCO{lo, mid, high, uint64(last)}
}

// For positive a, return floor(sqrt(b*b-4*a*c)) and flag a
// perfect square. A negative discriminant has no real root.
func rootCO(a, b, c int64) (int64, bool) {
	if b < 0 {
		b = -b
	}
	if c == 0 {
		return b, true
	}
	u, v := leadCO(-c, 4*a, 0)
	high, low := bits.Mul64(uint64(b), uint64(b))
	low, carry := bits.Add64(low, u, 0)
	h := int64(high+carry) + v
	if h < 0 {
		return -1, false
	}
	// Certify the estimate with an exact 105-bit discriminant.
	// A difference in [-2r+1,-1] puts the root at r-1.
	r := uint64(math.Sqrt(float64(h)*0x1p64 + float64(low)))
	rh, rl := bits.Mul64(r, r)
	diff, borrow := bits.Sub64(low, rl, 0)
	upper := h - int64(rh+borrow)
	if upper == 0 && diff <= 2*r {
		return int64(r), diff == 0
	}
	if upper == -1 && diff != 0 && -diff < 2*r {
		return int64(r) - 1, -diff == 2*r-1
	}
	// An uncertified estimate never determines the answer.
	d := totalCO{low, uint64(h)}.integerCO()
	k := new(big.Int).Sqrt(d)
	return k.Int64(), new(big.Int).Mul(k, k).Cmp(d) == 0
}

func prices(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	if n == 0 {
		return new(big.Int)
	}
	if yes == no {
		return prefixCO(n, yes).integerCO()
	}
	c, b, a := guard[0], guard[1], guard[2]
	// Reduce to equality, < or <=. Negating a decreasing line or
	// concave quadratic also complements the inequality.
	eq := op == "==" || op == "!="
	strict := op == "<" || op == ">="
	if op == "!=" || op == ">" || op == ">=" {
		yes, no = no, yes
	}
	if a < 0 || (a == 0 && b < 0) {
		a, b, c = -a, -b, -c
		if !eq {
			yes, no = no, yes
			strict = !strict
		}
	}
	if strict {
		c++
	}
	if (a == 0 && b == 0) || n == 1 {
		if c == 0 || (!eq && c < 0) {
			no = yes
		}
		if n == 1 {
			return big.NewInt(no[0])
		}
		return prefixCO(n, no).integerCO()
	}
	change := [4]int64{yes[0] - no[0], yes[1] - no[1], yes[2] - no[2], yes[3] - no[3]}
	// If already positive and rising at x=2, no later x can qualify.
	one, two := a+b+c, 4*a+2*b+c
	if n == 2 || (two > 0 && two >= one) {
		var adjust int64
		if c == 0 || (!eq && c < 0) {
			adjust = change[0]
		}
		if one == 0 || (!eq && one < 0) {
			adjust += change[0] + change[1] + change[2] + change[3]
		}
		return prefixCO(n, no).plusCO(scalarCO(adjust)).integerCO()
	}
	// A line has one upper cut. For a quadratic, (2ax+b)^2 <= D
	// becomes -floor(sqrt(D)) <= 2ax+b <= floor(sqrt(D)).
	l, r, den := int64(0), -c, b
	if a != 0 {
		s, square := rootCO(a, b, c)
		if s < 0 || (eq && !square) {
			return prefixCO(n, no).integerCO()
		}
		l, r, den = -b-s, -b+s, 2*a
	} else if eq {
		l = r
	}
	if eq {
		answer := prefixCO(n, no)
		for i, z := range [2]int64{l, r} {
			if z < 0 || (i == 1 && l == r) {
				continue
			}
			x := z / den
			if x < n && x*den == z {
				lo, mid, hi := cubicCO(x, change[3], change[2], change[1], change[0])
				answer = answer.plusCO(totalCO{lo, mid, uint64(hi), uint64(hi >> 63)})
			}
		}
		return answer.integerCO()
	}
	if r < 0 {
		return prefixCO(n, no).integerCO()
	}
	hi := min(n, r/den+1)
	if l <= 0 {
		if hi == n {
			return prefixCO(n, yes).integerCO()
		}
		return prefixCO(n, no).plusCO(prefixCO(hi, change)).integerCO()
	}
	lo := (l + den - 1) / den
	if hi <= lo {
		return prefixCO(n, no).integerCO()
	}
	if hi == n {
		return prefixCO(n, yes).minusCO(prefixCO(lo, change)).integerCO()
	}
	return prefixCO(n, no).plusCO(prefixCO(hi, change)).minusCO(prefixCO(lo, change)).integerCO()
}
