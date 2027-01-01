package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// Correct the unsigned product for signed inputs. Narrow only on sign extension.
func fastBTmad(a, b, c int64) (int64, bool) {
	hi, lo := bits.Mul64(uint64(a), uint64(b))
	hi -= (uint64(a>>63) & uint64(b)) + (uint64(b>>63) & uint64(a))
	lo, carry := bits.Add64(lo, uint64(c), 0)
	hi += uint64(c>>63) + carry
	return int64(lo), int64(hi) == int64(lo)>>63
}

func fastBTtest(v *node, x int64) bool {
	s := int64(v.c.Sign())
	if x != 0 {
		ok := v.a.IsInt64() && v.b.IsInt64() && v.c.IsInt64()
		if ok {
			s, ok = fastBTmad(v.a.Int64(), x, v.b.Int64())
		}
		if ok {
			s, ok = fastBTmad(s, x, v.c.Int64())
		}
		if !ok {
			var t big.Int
			z := big.NewInt(x)
			t.Mul(v.a, z).Add(&t, v.b).Mul(&t, z).Add(&t, v.c)
			s = int64(t.Sign())
		}
	}
	if s == 0 {
		return v.test == "==" || v.test == "<=" || v.test == ">="
	}
	return v.test == "!=" || (s < 0 && v.test[0] == '<') || (s > 0 && v.test[0] == '>')
}

// Expand the active branches in ascending powers into a zeroed buffer.
func fastBTbuild(v *node, x int64, point bool, c *[9]int64) int {
	for v.op == "if" {
		if fastBTtest(v, x) {
			v = v.left
		} else {
			v = v.right
		}
	}
	if v.op == "int" {
		c[0] = v.c.Int64()
		return 0
	}
	if v.op == "x" {
		if !point {
			c[1] = 1
			return 1
		}
		c[0] = x
		return 0
	}
	d := fastBTbuild(v.left, x, point, c)
	if d < 0 || (v.op == "*" && d == 0 && c[0] == 0) {
		return d
	}
	var right [9]int64
	r := fastBTbuild(v.right, x, point, &right)
	if r < 0 {
		return -1
	}
	var ok bool
	if v.op != "*" {
		sign := int64(1)
		if v.op == "-" {
			sign = -1
		}
		for j := 0; j <= r; j++ {
			c[j], ok = fastBTmad(sign, right[j], c[j])
			if !ok {
				return -1
			}
		}
		return max(d, r)
	}
	// Descending order preserves all unread coefficients of the left input.
	for i := d; i >= 0; i-- {
		a := c[i]
		c[i] = 0
		for j := 0; j <= r; j++ {
			c[i+j], ok = fastBTmad(a, right[j], c[i+j])
			if !ok {
				return -1
			}
		}
	}
	return d + r
}

// Solve F(x+1)-F(x)=scale*P(x) from the highest power down.
// On return c[i] is the coefficient of x^(i+1) in F, with F(0)=0.
func fastBTprimitive(c *[9]int64, d int, scale int64) bool {
	for i := d; i >= 0; i-- {
		v, ok := fastBTmad(scale, c[i], 0)
		bin := int64(i + 1)
		for j := i + 1; ok && j <= d; j++ {
			bin = bin * int64(j+1) / int64(j+1-i) // choose(j+1,i)
			v, ok = fastBTmad(-bin, c[j], v)
		}
		if !ok {
			return false
		}
		c[i] = v / int64(i+1)
	}
	return true
}

// Widen only the current endpoint when Horner evaluation or addition overflows.
func fastBTendpoint(c *[9]int64, d int, x, factor, small int64, wide *big.Int) int64 {
	v, ok := c[d], true
	for j := d - 1; j >= 0 && ok; j-- {
		v, ok = fastBTmad(v, x, c[j])
	}
	if next, fits := fastBTmad(v, factor, small); ok && fits {
		return next
	}
	var a, b, t big.Int
	a.SetInt64(c[d])
	b.SetInt64(x)
	for j := d - 1; j >= 0; j-- {
		a.Mul(&a, &b).Add(&a, t.SetInt64(c[j]))
	}
	wide.Add(wide, a.Mul(&a, b.SetInt64(factor)))
	return small
}

func fastBT(p *problem, tree *node) *big.Int {
	slices.Sort(p.cuts)
	// LCM(1,...,degree+1) clears the denominators since each falling
	// factorial sums to the next falling factorial divided by its degree.
	scale := [...]int64{1, 2, 6, 12, 60, 60, 420, 840, 2520}[tree.deg]
	var small, lo int64
	var wide big.Int
	for _, hi := range p.cuts {
		if hi == lo {
			continue
		}
		var c [9]int64
		d := fastBTbuild(tree, lo, hi-lo == 1, &c)
		if d < 0 || (scale != 1 && !fastBTprimitive(&c, d, scale)) {
			// Coefficient overflow requires the original exact evaluator.
			return p.sum(tree)
		}
		if d == 0 {
			small = fastBTendpoint(&c, 0, 0, hi-lo, small, &wide)
		} else {
			small = fastBTendpoint(&c, d, hi, hi, small, &wide)
			if lo != 0 {
				small = fastBTendpoint(&c, d, lo, -lo, small, &wide)
			}
		}
		lo = hi
	}
	if wide.Sign() == 0 {
		return big.NewInt(small / scale)
	}
	wide.Add(&wide, big.NewInt(small))
	return wide.Quo(&wide, big.NewInt(scale))
}
