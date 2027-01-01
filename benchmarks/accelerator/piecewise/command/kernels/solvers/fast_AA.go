package main

import (
	"math/big"
	"slices"
)

// fastAAPoly writes the active polynomial in ascending powers and returns
// its actual degree. The parser's cuts isolate even exact integer roots,
// so each reachable condition needs just one test at the left endpoint.
func fastAAPoly(v *node, row []big.Int, x, tmp *big.Int, single bool) int {
	for v.op == "if" {
		sign := v.c.Sign()
		if x.Sign() != 0 && (v.a.Sign() != 0 || v.b.Sign() != 0) {
			sign = tmp.Mul(v.a, x).Add(tmp, v.b).Mul(tmp, x).Add(tmp, v.c).Sign()
		}
		var take bool
		switch sign {
		case -1:
			take = v.test == "<" || v.test == "<=" || v.test == "!="
		case 0:
			take = v.test == "==" || v.test == "<=" || v.test == ">="
		case 1:
			take = v.test == ">" || v.test == ">=" || v.test == "!="
		}
		if take {
			v = v.left
		} else {
			v = v.right
		}
	}
	if v.op == "int" {
		row[0].Set(v.c)
		return 0
	}
	if v.op == "x" {
		if single {
			row[0].Set(x)
			return 0
		}
		row[0].SetInt64(0)
		row[1].SetInt64(1)
		return 1
	}

	left := fastAAPoly(v.left, row, x, tmp, single)
	if v.op == "*" && left == 0 && row[0].Sign() == 0 {
		return 0
	}
	right := row[v.deg+1:]
	r := fastAAPoly(v.right, right, x, tmp, single)
	d := max(left, r)
	if v.op == "*" {
		// Descending convolution leaves all lower left coefficients intact.
		d = left + r
		for k := d; k >= 0; k-- {
			if k > left {
				row[k].SetInt64(0)
			} else {
				row[k].Mul(&row[k], &right[0])
			}
			for j := max(1, k-left); j <= min(k, r); j++ {
				if right[j].Sign() != 0 && row[k-j].Sign() != 0 {
					row[k].Add(&row[k], tmp.Mul(&row[k-j], &right[j]))
				}
			}
		}
	} else {
		for k := 0; k <= r; k++ {
			if k > left {
				row[k].SetInt64(0)
			}
			if v.op == "+" {
				row[k].Add(&row[k], &right[k])
			} else {
				row[k].Sub(&row[k], &right[k])
			}
		}
	}
	for d > 0 && row[d].Sign() == 0 {
		d--
	}
	return d
}

// fastAA sums coefficients against exact interval power sums. It avoids
// sampling each polynomial repeatedly. Dense high degrees still need
// quadratic work and cuts from inactive branches can split an interval.
func fastAA(p *problem, tree *node) *big.Int {
	total := new(big.Int)
	if p.length == 0 {
		return total
	}
	if tree.op == "int" {
		return total.Mul(tree.c, big.NewInt(p.length))
	}
	if tree.op == "x" {
		return total.Mul(big.NewInt(p.length), big.NewInt(p.length-1)).Rsh(total, 1)
	}
	if p.length == 1 {
		return total.Set(tree.value(new(big.Int)))
	}
	slices.Sort(p.cuts)
	// Each right descent reserves one row. A binary tree has at most
	// count/2 internal nodes, and no path exceeds the depth limit.
	levels := 24
	if p.count > 0 {
		levels = min(levels, p.count/2+1)
	}
	work := make([]big.Int, levels*(tree.deg+1))
	var moment [9]big.Int
	var x, y, low, high, factor, tmp big.Int
	lo := int64(0)
	for _, hi := range p.cuts {
		if lo == hi {
			continue
		}
		x.SetInt64(lo)
		degree := fastAAPoly(tree, work, &x, &tmp, hi-lo == 1)
		if hi-lo == 1 {
			total.Add(total, &work[0])
			lo = hi
			continue
		}
		// For narrow pieces, Horner evaluation avoids building high moments.
		if degree > 1 && hi-lo <= 3 {
			for ; lo < hi; lo++ {
				x.SetInt64(lo)
				tmp.Set(&work[degree])
				for k := degree - 1; k >= 0; k-- {
					tmp.Mul(&tmp, &x).Add(&tmp, &work[k])
				}
				total.Add(total, &tmp)
			}
			continue
		}
		moment[0].SetInt64(hi - lo)
		if degree >= 1 {
			moment[1].Mul(&moment[0], factor.SetInt64(hi+lo-1))
			moment[1].Rsh(&moment[1], 1)
		}
		if degree >= 2 {
			y.SetInt64(hi)
			low.Mul(&x, &x)
			high.Mul(&y, &y)
		}
		// Sum (x+1)^(k+1) - x^(k+1) from lo through hi-1. Subtract
		// the known lower powers to leave exactly (k+1) times moment k.
		for k := 2; k <= degree; k++ {
			high.Mul(&high, &y)
			low.Mul(&low, &x)
			m := &moment[k]
			m.Sub(&high, &low).Sub(m, &moment[0])
			choose := int64(1)
			for j := 1; j < k; j++ {
				choose = choose * int64(k+2-j) / int64(j)
				m.Sub(m, tmp.Mul(&moment[j], factor.SetInt64(choose)))
			}
			m.Quo(m, factor.SetInt64(int64(k+1)))
		}
		for k := 0; k <= degree; k++ {
			if work[k].Sign() != 0 {
				total.Add(total, tmp.Mul(&work[k], &moment[k]))
			}
		}
		lo = hi
	}
	return total
}
