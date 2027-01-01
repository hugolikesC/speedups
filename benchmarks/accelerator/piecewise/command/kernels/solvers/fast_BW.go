package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// Bound the sum of absolute polynomial coefficients. Two such vectors can
// be subtracted and transformed below since 4428 * 2^49 fits in int64.
const fastBWLimit = uint64(1) << 48

// The cuts make every test constant on this interval. Test only reached
// nodes at its first index. x and tmp are shared across the whole traversal.
// On entry dst is zero. Return a norm bound, or a value over the limit.
func fastBWPoly(v *node, x, tmp *big.Int, dst *[9]int64) uint64 {
	for v.op == "if" {
		s := v.c.Sign()
		if x.Sign() != 0 {
			if v.a.Sign() == 0 {
				tmp.Mul(v.b, x)
			} else {
				tmp.Mul(v.a, x).Add(tmp, v.b).Mul(tmp, x)
			}
			s = tmp.Add(tmp, v.c).Sign()
		}
		var yes bool
		switch v.test[0] {
		case '<':
			yes = s < 0 || (s == 0 && len(v.test) == 2)
		case '>':
			yes = s > 0 || (s == 0 && len(v.test) == 2)
		case '=':
			yes = s == 0
		case '!':
			yes = s != 0
		}
		if yes {
			v = v.left
		} else {
			v = v.right
		}
	}
	switch v.op {
	case "int":
		c := v.c.Int64()
		dst[0] = c
		if c < 0 {
			return uint64(-c)
		}
		return uint64(c)
	case "x":
		dst[1] = 1
		return 1
	}

	a := fastBWPoly(v.left, x, tmp, dst)
	if a > fastBWLimit || (a == 0 && v.op == "*") {
		return a
	}
	var right [9]int64
	b := fastBWPoly(v.right, x, tmp, &right)
	if b > fastBWLimit {
		return b
	}
	if v.op == "*" {
		hi, norm := bits.Mul64(a, b)
		if hi != 0 || norm > fastBWLimit {
			return fastBWLimit + 1
		}
		// Descending convolution keeps every unread left coefficient intact.
		for i := v.deg; i >= 0; i-- {
			var c int64
			for j := max(0, i-v.right.deg); j <= min(i, v.left.deg); j++ {
				c += dst[j] * right[i-j]
			}
			dst[i] = c
		}
		return norm
	}
	for i := 0; i <= v.right.deg; i++ {
		if v.op == "+" {
			dst[i] += right[i]
		} else {
			dst[i] -= right[i]
		}
	}
	return a + b
}

// Integer power sums. Entry k multiplies t^(k+1) in the polynomial F with
// F(0) = 0 and F(t+1) - F(t) = 2520 * P(t), where P has coefficients c.
// Divide once per job, or leave degree-zero jobs unscaled.
func fastBWWeights(c *[9]int64, degree int) [9]int64 {
	if degree == 0 {
		return *c
	}
	if degree <= 2 {
		return [9]int64{2520*c[0] - 1260*c[1] + 420*c[2], 1260 * (c[1] - c[2]), 840 * c[2]}
	}
	return [9]int64{
		2520*c[0] - 1260*c[1] + 420*c[2] - 84*c[4] + 60*c[6] - 84*c[8],
		1260*c[1] - 1260*c[2] + 630*c[3] - 210*c[5] + 210*c[7],
		840*c[2] - 1260*c[3] + 840*c[4] - 420*c[6] + 560*c[8],
		630*c[3] - 1260*c[4] + 1050*c[5] - 735*c[7],
		504*c[4] - 1260*c[5] + 1260*c[6] - 1176*c[8],
		420*c[5] - 1260*c[6] + 1470*c[7],
		360*c[6] - 1260*c[7] + 1680*c[8],
		315*c[7] - 1260*c[8],
		280 * c[8],
	}
}

func fastBW(p *problem, tree *node) *big.Int {
	total := new(big.Int)
	if p.length == 0 {
		return total
	}
	if tree.op == "int" {
		return total.Mul(tree.c, big.NewInt(p.length))
	}
	if p.length == 1 {
		return total.Set(tree.value(big.NewInt(0)))
	}

	// Sum polynomial differences at shared endpoints, with zero beyond n.
	slices.Sort(p.cuts)
	var next [9]int64
	var x, acc, tmp big.Int
	for i := len(p.cuts) - 1; i >= 0; i-- {
		hi, lo := p.cuts[i], int64(0)
		if i > 0 {
			lo = p.cuts[i-1]
		}
		if lo == hi {
			continue
		}
		var now [9]int64
		if fastBWPoly(tree, x.SetInt64(lo), &tmp, &now) > fastBWLimit {
			// Large intermediate coefficients can force a complete restart.
			return p.sum(tree)
		}
		if now == next {
			continue
		}
		for j := 0; j <= tree.deg; j++ {
			next[j] = now[j] - next[j]
		}
		w := fastBWWeights(&next, tree.deg)
		next = now
		x.SetInt64(hi)
		k := tree.deg
		for k > 0 && w[k] == 0 {
			k--
		}
		acc.SetInt64(w[k])
		for k > 0 {
			k--
			tmp.Mul(&acc, &x)
			acc.SetInt64(w[k]).Add(&acc, &tmp)
		}
		total.Add(total, tmp.Mul(&acc, &x))
	}
	if tree.deg != 0 {
		total.Quo(total, big.NewInt(2520))
	}
	return total
}
