package main

import (
	"math/big"
	"slices"
)

// Expand one active polynomial into initially zero coefficients. The parser's
// cuts guarantee that every selected branch is valid throughout this piece.
func fastBQExpand(dst []big.Int, v *node, x *big.Int) int {
	for v.op == "if" && v.deg != 0 {
		s := v.c.Sign()
		if x.Sign() != 0 {
			var t big.Int
			t.Mul(v.a, x).Add(&t, v.b).Mul(&t, x).Add(&t, v.c)
			s = t.Sign()
		}
		test := v.test
		if test == "<" && s < 0 || test == "<=" && s <= 0 ||
			test == "==" && s == 0 || test == "!=" && s != 0 ||
			test == ">=" && s >= 0 || test == ">" && s > 0 {
			v = v.left
		} else {
			v = v.right
		}
	}
	if v.deg == 0 {
		dst[0].Set(v.value(x))
		return 0
	}
	if v.op == "x" {
		dst[1].SetInt64(1)
		return 1
	}
	a, b := v.left, v.right
	if v.op == "*" {
		// Multiplication by x just offsets the coefficient slice.
		if b.op == "x" || b.deg == 0 && a.op != "x" {
			a, b = b, a
		}
		if a.op == "x" {
			return 1 + fastBQExpand(dst[1:], b, x)
		}
		if a.deg == 0 {
			scale := a.value(x)
			if scale.Sign() == 0 {
				return 0
			}
			d := fastBQExpand(dst, b, x)
			for i := 0; i <= d; i++ {
				dst[i].Mul(&dst[i], scale)
			}
			return d
		}
	}

	d := fastBQExpand(dst, a, x)
	var rhs [9]big.Int
	r := fastBQExpand(rhs[:], b, x)
	if v.op == "*" {
		// Descending source order allows convolution in the left buffer.
		var term big.Int
		for i := d; i >= 0; i-- {
			if dst[i].Sign() == 0 {
				continue
			}
			for j := 1; j <= r; j++ {
				if rhs[j].Sign() != 0 {
					dst[i+j].Add(&dst[i+j], term.Mul(&dst[i], &rhs[j]))
				}
			}
			dst[i].Mul(&dst[i], &rhs[0])
		}
		return d + r
	}
	for i := 0; i <= r; i++ {
		if v.op == "+" {
			dst[i].Add(&dst[i], &rhs[i])
		} else {
			dst[i].Sub(&dst[i], &rhs[i])
		}
	}
	return max(d, r)
}

// Faulhaber sums S[k] over 0 <= x < n. For k >= 4 factor out S[2]
// for even k and S[3] for odd k. Each row holds a divisor followed by
// the remaining polynomial's coefficients in u = n(n-1), low to high.
func fastBQPowers(s *[9]big.Int, n int64, d int) {
	var u, t big.Int
	s[0].SetInt64(n)
	if d > 0 {
		u.Mul(&s[0], t.SetInt64(n-1))
		s[1].Rsh(&u, 1)
	}
	if d > 1 {
		s[2].Mul(&u, t.SetInt64(2*n-1)).Quo(&s[2], t.SetInt64(6))
	}
	if d > 2 {
		s[3].Mul(&s[1], &s[1])
	}
	factors := [...][5]int64{
		{5, -1, 3}, {3, -1, 2}, {7, 1, -3, 3}, {6, 2, -4, 3}, {15, -3, 9, -10, 5},
	}
	for k := 4; k <= d; k++ {
		row, z := factors[k-4], &s[k]
		z.SetInt64(row[k/2])
		for j := k/2 - 1; j > 0; j-- {
			z.Mul(z, &u).Add(z, t.SetInt64(row[j]))
		}
		z.Mul(z, &s[2+k%2]).Quo(z, t.SetInt64(row[0]))
	}
}

func fastBQ(p *problem, tree *node) *big.Int {
	total := new(big.Int)
	switch p.length {
	case 0:
		return total
	case 1:
		return total.Set(tree.value(big.NewInt(0)))
	case 2:
		return total.Add(tree.value(big.NewInt(0)), tree.value(big.NewInt(1)))
	}

	// At each boundary hi, charge S(hi) times the polynomial to its
	// left minus the one to its right. This telescopes the interval sums.
	// Many irrelevant cuts can still cause repeated tree walks.
	slices.Sort(p.cuts)
	var a, b, sums [9]big.Int
	left, right := &a, &b
	var x, t big.Int
	prev := 0
	for i := len(p.cuts) - 1; i >= 0; i-- {
		hi, lo := p.cuts[i], int64(0)
		if i > 0 {
			lo = p.cuts[i-1]
		}
		if hi == lo {
			continue
		}
		x.SetInt64(lo)
		d := 0
		if tree.deg == 0 || hi-lo == 1 {
			// Count this piece immediately and leave its polynomial zero.
			total.Add(total, t.Mul(t.SetInt64(hi-lo), tree.value(&x)))
			if prev == 0 && right[0].Sign() == 0 {
				continue
			}
		} else {
			d = fastBQExpand(left[:], tree, &x)
		}
		top := max(d, prev)
		for top > 0 && left[top].Cmp(&right[top]) == 0 {
			top--
		}
		fastBQPowers(&sums, hi, top)
		for k := 0; k <= top; k++ {
			if t.Sub(&left[k], &right[k]).Sign() != 0 {
				total.Add(total, t.Mul(&t, &sums[k]))
			}
		}
		for j := 0; j <= prev; j++ {
			right[j].SetInt64(0)
		}
		left, right, prev = right, left, d
	}
	return total
}
