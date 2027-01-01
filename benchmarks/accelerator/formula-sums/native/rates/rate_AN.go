package main

import (
	"math"
	"math/big"
	"math/bits"
)

// Compute the nonnegative square root rounded down and mark perfect
// squares. The floating seed is only a hint. Accept a candidate s iff
// the full two-word remainder satisfies 0 <= D-s*s <= 2*s.
func rootAN(hi, lo uint64) (int64, bool) {
	s := uint64(math.Sqrt(float64(hi)*0x1p64 + float64(lo)))
	h, l := bits.Mul64(s, s)
	if h > hi || h == hi && l > lo {
		s--
		h, l = bits.Mul64(s, s)
	}
	r, borrow := bits.Sub64(lo, l, 0)
	upper, borrow := bits.Sub64(hi, h, borrow)
	if borrow == 0 && upper == 0 && r <= 2*s {
		return int64(s), r == 0
	}

	// Independent exact fallback if the estimate misses the bracket.
	var d, t big.Int
	d.Lsh(d.SetUint64(hi), 64)
	d.Add(&d, t.SetUint64(lo))
	value := t.Sqrt(&d).Int64()
	return value, t.Mul(&t, &t).Cmp(&d) == 0
}

// Given a nonconstant guard with positive leading coefficient, return
// either an inclusive interval (<=) or its exact integer roots (==).
// A single root is repeated. An inverted interval denotes no match.
func hitsAN(n, a, b, c int64, eq bool) (int64, int64) {
	if b >= 0 && c > 0 {
		return 0, -1
	}
	if a == 0 {
		k := -c / b
		if eq {
			if c%b != 0 || k >= n {
				return 0, -1
			}
			return k, k
		}
		return 0, min(n-1, k)
	}
	if c == 0 {
		if b >= 0 {
			return 0, 0
		}
		k := -b / a
		if eq && (b%a != 0 || k >= n) {
			return 0, 0
		}
		return 0, min(n-1, k)
	}

	// 4*a*g(x) = (2*a*x+b)^2 - D. With a positive, testing g<=0
	// needs only the integer radius floor(sqrt(D)). The adjusted
	// constant has magnitude <= 2*10^15+1, so |D|<2^104.
	u, v := b, c
	if u < 0 {
		u = -u
	}
	if v < 0 {
		v = -v
	}
	hi, lo := bits.Mul64(uint64(u), uint64(u))
	h, l := bits.Mul64(uint64(4*a), uint64(v))
	var carry uint64
	if c > 0 {
		lo, carry = bits.Sub64(lo, l, 0)
		hi, carry = bits.Sub64(hi, h, carry)
		if carry != 0 {
			return 0, -1
		}
	} else {
		lo, carry = bits.Add64(lo, l, 0)
		hi, _ = bits.Add64(hi, h, carry)
	}
	s, square := rootAN(hi, lo)
	p, q, d := -b-s, -b+s, 2*a
	if q < 0 || eq && !square {
		return 0, -1
	}
	if !eq {
		// p+d-1 fits in int64. Clamp to the nonnegative domain so
		// truncating division is also safe for negative p.
		return max(int64(0), (p+d-1)/d), min(n-1, q/d)
	}
	x, y := p/d, q/d
	first := p >= 0 && p%d == 0 && x < n
	last := q%d == 0 && y < n
	if !first {
		if !last {
			return 0, -1
		}
		return y, y
	}
	if !last {
		return x, x
	}
	return x, y
}

// A piece is either a sum over [0,x) or a charge at x.
type pieceAN struct {
	x     int64
	c     [4]int64
	point bool
}

func totalAN(parts *[3]pieceAN) *big.Int {
	out := new(big.Int)
	var small int64
	var x, v, tmp big.Int
	for _, part := range parts {
		k, c := part.x, part.c
		if c == [4]int64{} {
			continue
		}
		// Each cutoff bounds a piece by 3*10^18 for |c|<=2*10^6.
		// Even the three largest pieces therefore fit together in int64.
		// For nonconstant prefixes k<=2^20 also gives t*(2*k-1)<2^60.
		constant := c[1]|c[2]|c[3] == 0
		if k <= 1<<10 || c[3] == 0 && k <= 1<<14 ||
			c[2]|c[3] == 0 && k <= 1<<20 || constant && k <= 1<<40 {
			if part.point {
				small += c[0] + k*(c[1]+k*(c[2]+k*c[3]))
			} else if constant {
				small += k * c[0]
			} else {
				t := k * (k - 1) / 2
				small += k*c[0] + t*(c[1]+t*c[3]) + t*(2*k-1)/3*c[2]
			}
			continue
		}

		// Twelve times the cubic power sum is a quartic with a factor
		// of k. Horner evaluation keeps one factor of every product
		// word-sized. Share the one exact division across all pieces.
		p := [4]int64{12 * c[0], 12 * c[1], 12 * c[2], 12 * c[3]}
		if !part.point {
			p = [4]int64{12*c[0] - 6*c[1] + 2*c[2], 6*c[1] - 6*c[2] + 3*c[3], 4*c[2] - 6*c[3], 3 * c[3]}
		}
		x.SetInt64(k)
		v.SetInt64(p[3])
		for i := 2; i >= 0; i-- {
			if v.Sign() != 0 {
				v.Mul(&v, &x)
			}
			if p[i] != 0 {
				v.Add(&v, tmp.SetInt64(p[i]))
			}
		}
		if !part.point {
			v.Mul(&v, &x)
		}
		out.Add(out, &v)
	}
	if out.Sign() == 0 {
		return out.SetInt64(small)
	}
	out.Quo(out, big.NewInt(12))
	if small != 0 {
		out.Add(out, tmp.SetInt64(small))
	}
	return out
}

// rateAN computes one base charge and at most two corrections.
func rateAN(n int64, guard [3]int64, op string, yes, no [4]int64) *big.Int {
	c, b, a := guard[0], guard[1], guard[2]
	// Reduce to g<=0 or g==0. On integers, g<0 means g+1<=0.
	eq := op == "==" || op == "!="
	if op == ">" || op == ">=" || op == "!=" {
		yes, no = no, yes
	}
	if op == "<" || op == ">=" {
		c++
	}

	if n <= 8 {
		// At x<=7 the guard fits below 1.2*10^17 and the total below 4*10^9.
		var result int64
		for x := int64(0); x < n; x++ {
			g := c + x*(b+x*a)
			p := yes
			if g > 0 || eq && g != 0 {
				p = no
			}
			result += p[0] + x*(p[1]+x*(p[2]+x*p[3]))
		}
		return big.NewInt(result)
	}

	if yes == no || a == 0 && b == 0 {
		if c == 0 || c < 0 && !eq {
			no = yes
		}
		return totalAN(&[3]pieceAN{{n, no, false}})
	}
	if a < 0 || a == 0 && b < 0 {
		a, b, c = -a, -b, -c
		if !eq {
			// Complement the comparison to make the leading term positive.
			c++
			yes, no = no, yes
		}
	}
	lo, hi := hitsAN(n, a, b, c, eq)
	if !eq && lo <= hi && hi == n-1 {
		// A suffix correction becomes one prefix instead of two.
		yes, no = no, yes
		lo, hi = 0, lo-1
	}
	parts := [3]pieceAN{{n, no, false}}
	if lo <= hi {
		// Pay the baseline once. Equal coefficients disappear exactly
		// from the correction, often leaving only a constant difference.
		for i, v := range no {
			yes[i] -= v
		}
		if yes[1]|yes[2]|yes[3] == 0 {
			count := hi - lo + 1
			if eq {
				count = min(count, 2)
			}
			parts[1] = pieceAN{count, yes, false}
		} else if eq || lo == hi {
			parts[1] = pieceAN{lo, yes, true}
			if lo != hi {
				parts[2] = pieceAN{hi, yes, true}
			}
		} else {
			parts[1] = pieceAN{hi + 1, yes, false}
			if lo != 0 {
				neg := [4]int64{-yes[0], -yes[1], -yes[2], -yes[3]}
				parts[2] = pieceAN{lo, neg, false}
			}
		}
	}
	return totalAN(&parts)
}
