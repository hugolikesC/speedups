package main

import (
	"math/big"
	"slices"
)

// fastDExpand evaluates at x and carries the coefficients of t in F(x+t).
// The first coefficient is the sample itself. Return the actual active degree.
// A frame holds the left result while the next frame evaluates the right.
func fastDExpand(v *node, x *big.Int, frames [][9]big.Int, tmp *big.Int) int {
	for v.op == "if" {
		// The parser's cuts make the sign constant on this integer interval.
		sign := v.c.Sign()
		if x.Sign() != 0 {
			tmp.Mul(v.a, x).Add(tmp, v.b).Mul(tmp, x).Add(tmp, v.c)
			sign = tmp.Sign()
		}
		test := v.test
		var yes bool
		switch sign {
		case -1:
			yes = test == "<" || test == "<=" || test == "!="
		case 0:
			yes = test == "==" || test == "<=" || test == ">="
		default:
			yes = test == ">" || test == ">=" || test == "!="
		}
		if yes {
			v = v.left
		} else {
			v = v.right
		}
	}

	left := &frames[0]
	switch v.op {
	case "int":
		left[0].Set(v.c)
		return 0
	case "x":
		left[0].Set(x)
		left[1].SetInt64(1)
		return 1
	}

	a := fastDExpand(v.left, x, frames, tmp)
	if v.op == "*" && a == 0 && left[0].Sign() == 0 {
		return 0
	}
	b := fastDExpand(v.right, x, frames[1:], tmp)
	right := &frames[1]
	if v.op == "*" {
		if b == 0 && right[0].Sign() == 0 {
			left[0].SetInt64(0)
			return 0
		}
		// Descend so each old left coefficient is consumed before overwrite.
		for k := a + b; k >= 0; k-- {
			top := min(a, k)
			left[k].Mul(&left[top], &right[k-top])
			for i := top - 1; i >= max(0, k-b); i-- {
				tmp.Mul(&left[i], &right[k-i])
				left[k].Add(&left[k], tmp)
			}
		}
		return a + b
	}

	for i := 0; i <= b; i++ {
		if i > a {
			left[i].SetInt64(0)
		}
		if v.op == "+" {
			left[i].Add(&left[i], &right[i])
		} else {
			left[i].Sub(&left[i], &right[i])
		}
	}
	d := max(a, b)
	for d > 0 && left[d].Sign() == 0 {
		d--
	}
	return d
}

func fastD(p *problem, tree *node) *big.Int {
	total := new(big.Int)
	if p.length == 0 {
		return total
	}
	if p.length == 1 {
		return total.Set(tree.value(big.NewInt(0)))
	}
	if tree.deg == 0 && len(p.cuts) == 1 {
		return total.Mul(tree.value(big.NewInt(0)), big.NewInt(p.length))
	}
	if p.length == 2 {
		return total.Add(tree.value(big.NewInt(0)), tree.value(big.NewInt(1)))
	}
	slices.Sort(p.cuts)
	return fastDIntervals(p.cuts, tree, total)
}

// Reuse bounded scratch across intervals. Only coefficients through the
// returned degree are live. Dense products and power sums cost quadratic
// work in that degree, so one- and two-point intervals use direct values.
func fastDIntervals(cuts []int64, tree *node, total *big.Int) *big.Int {
	var frames [24][9]big.Int
	var sums [9]big.Int
	var x, power, factor, tmp big.Int
	lo := int64(0)
	for _, hi := range cuts {
		width := hi - lo
		if width == 0 {
			continue
		}
		x.SetInt64(lo)
		lo = hi
		if width <= 2 {
			value := tree.value(&x)
			total.Add(total, value)
			if width == 2 {
				if tree.deg > 0 {
					value = tree.value(x.SetInt64(hi - 1))
				}
				total.Add(total, value)
			}
			continue
		}

		d := fastDExpand(tree, &x, frames[:], &tmp)
		coeff := &frames[0]
		sums[0].SetInt64(width)
		total.Add(total, tmp.Mul(&coeff[0], &sums[0]))
		if d == 0 {
			continue
		}
		if d == 1 {
			// The slope contributes width*(width-1)/2 times its value.
			// Divide only after multiplying both consecutive integers.
			tmp.Mul(&coeff[1], factor.SetInt64(width-1))
			tmp.Mul(&tmp, &sums[0]).Rsh(&tmp, 1)
			total.Add(total, &tmp)
			continue
		}

		// S[k] sums t^k for 0 <= t < width. Telescope (t+1)^(k+1)-t^(k+1)
		// to solve for S[k] using the already known lower moments.
		power.Set(&sums[0])
		for k := 1; k <= d; k++ {
			power.Mul(&power, &sums[0])
			s := &sums[k]
			s.Sub(&power, &sums[0])
			choose := int64(k + 1)
			for j := 1; j < k; j++ {
				tmp.Mul(&sums[j], factor.SetInt64(choose))
				s.Sub(s, &tmp)
				choose = choose * int64(k+1-j) / int64(j+1)
			}
			s.Quo(s, factor.SetInt64(int64(k+1)))
			total.Add(total, tmp.Mul(s, &coeff[k]))
		}
	}
	return total
}
