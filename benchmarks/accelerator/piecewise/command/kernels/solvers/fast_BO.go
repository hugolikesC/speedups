package main

import (
	"math/big"
	"slices"
)

// Every guard has a fixed sign on this interval, so decide it just once.
func fastBOChoose(v *node, start, t *big.Int) *node {
	for v.op == "if" {
		t.Mul(v.a, start).Add(t, v.b).Mul(t, start).Add(t, v.c)
		var yes bool
		switch t.Sign() {
		case -1:
			yes = v.test == "<" || v.test == "<=" || v.test == "!="
		case 0:
			yes = v.test == "==" || v.test == "<=" || v.test == ">="
		case 1:
			yes = v.test == ">" || v.test == ">=" || v.test == "!="
		}
		if yes {
			v = v.left
		} else {
			v = v.right
		}
	}
	return v
}

// Write m consecutive samples, or one for a constant. The left child
// writes in place, and the right child uses the next row.
func fastBOValues(v *node, start *big.Int, m int, buf []big.Int) int {
	if v.op == "if" {
		v = fastBOChoose(v, start, &buf[0])
	}
	switch v.op {
	case "int":
		buf[0].Set(v.c)
		return 1
	case "x":
		lo := start.Int64()
		for i := 0; i < m; i++ {
			buf[i].SetInt64(lo + int64(i))
		}
		return m
	}

	l := fastBOValues(v.left, start, m, buf)
	if l == 1 && v.op == "*" && buf[0].Sign() == 0 {
		return 1
	}
	right := buf[m:]
	r := fastBOValues(v.right, start, m, right)
	if r == 1 && v.op == "*" && right[0].Sign() == 0 {
		buf[0].SetInt64(0)
		return 1
	}
	// Run backwards to keep a broadcast left operand intact until index zero.
	for i := max(l, r) - 1; i >= 0; i-- {
		a, b := &buf[min(i, l-1)], &right[min(i, r-1)]
		switch v.op {
		case "+":
			buf[i].Add(a, b)
		case "-":
			buf[i].Sub(a, b)
		case "*":
			buf[i].Mul(a, b)
		}
	}
	return max(l, r)
}

// fastBO uses a common denominator (degree+1)! across all wide intervals.
// The recurrence avoids constructing binomial coefficients at each cut.
func fastBO(p *problem, tree *node) *big.Int {
	if p.length == 0 {
		return new(big.Int)
	}
	if tree.op == "int" {
		return new(big.Int).Mul(tree.c, big.NewInt(p.length))
	}
	if tree.op == "x" {
		z := big.NewInt(p.length)
		z.Mul(z, big.NewInt(p.length-1))
		return z.Rsh(z, 1)
	}
	slices.Sort(p.cuts)
	// Each pending right child needs one more row, up to depth 24.
	if tree.deg == 0 || p.length == 1 {
		var small [24]big.Int
		return fastBOIntervals(p, tree, small[:])
	}
	var rows [24 * 9]big.Int
	return fastBOIntervals(p, tree, rows[:])
}

func fastBOIntervals(p *problem, tree *node, row []big.Int) *big.Int {
	// weight[k] = (degree+1)! / (k+1)! and even 9! fits in int64.
	var weight [9]int64
	weight[tree.deg] = 1
	for k := tree.deg; k > 0; k-- {
		weight[k-1] = weight[k] * int64(k+1)
	}
	total := new(big.Int)
	var scaled, acc, factor big.Int
	lo := int64(0)
	for _, hi := range p.cuts {
		if hi == lo {
			continue
		}
		width := hi - lo
		// Trim the root before sampling. Inactive branches deeper in
		// products may still inflate the sample count, capped at nine.
		start := factor.SetInt64(lo)
		active := tree
		if tree.op == "if" {
			active = fastBOChoose(tree, start, &row[0])
		}
		m := int(min(width, int64(active.deg+1)))
		m = fastBOValues(active, start, m, row)
		lo = hi
		if int64(m) == width {
			// Short spans already contain every sample.
			for i := 0; i < m; i++ {
				total.Add(total, &row[i])
			}
			continue
		}

		// The backward sweep leaves the leading kth difference in slot k.
		// Stop only for a whole zero layer, never just a zero first entry.
		for k := 1; k < m; k++ {
			zero := true
			for i := m - 1; i >= k; i-- {
				row[i].Sub(&row[i], &row[i-1])
				zero = zero && row[i].Sign() == 0
			}
			if zero {
				m = k
				break
			}
		}
		if m == 1 {
			total.Add(total, acc.Mul(&row[0], factor.SetInt64(width)))
			continue
		}

		// Horner's rule multiplies difference k by width*(width-1)*...
		// *(width-k). Zero differences need no coefficient arithmetic.
		acc.SetInt64(0)
		for k := m - 1; k >= 0; k-- {
			if row[k].Sign() != 0 {
				if weight[k] != 1 {
					row[k].Mul(&row[k], factor.SetInt64(weight[k]))
				}
				acc.Add(&acc, &row[k])
			}
			acc.Mul(&acc, factor.SetInt64(width-int64(k)))
		}
		scaled.Add(&scaled, &acc)
	}
	if scaled.Sign() != 0 {
		total.Add(total, scaled.Quo(&scaled, factor.SetInt64(weight[0])))
	}
	return total
}
