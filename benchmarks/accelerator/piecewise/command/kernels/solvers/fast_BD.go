package main

import (
	"math/big"
	"slices"
)

// fastBDWalk visits the live tree once for all samples, alternating the
// left and right ends of [lo,hi). One returned lane broadcasts a constant.
func fastBDWalk(v *node, lo, hi int64, m int, dst *[10]big.Int) int {
	for v.op == "if" {
		// Parsing already isolated every sign change, including singletons.
		sign := v.c.Sign()
		if lo != 0 {
			var t, x big.Int
			x.SetInt64(lo)
			t.Mul(v.a, &x).Add(&t, v.b).Mul(&t, &x).Add(&t, v.c)
			sign = t.Sign()
		}
		var pass bool
		switch v.test {
		case "<":
			pass = sign < 0
		case "<=":
			pass = sign <= 0
		case ">":
			pass = sign > 0
		case ">=":
			pass = sign >= 0
		case "==":
			pass = sign == 0
		case "!=":
			pass = sign != 0
		}
		if pass {
			v = v.left
		} else {
			v = v.right
		}
	}
	switch v.op {
	case "int":
		dst[0].Set(v.c)
		return 1
	case "x":
		for i := 0; i < m; i++ {
			x := lo + int64(i/2)
			if i&1 != 0 {
				x = hi - 1 - int64(i/2)
			}
			dst[i].SetInt64(x)
		}
		return m
	}
	l := fastBDWalk(v.left, lo, hi, m, dst)
	if l == 1 && dst[0].Sign() == 0 && v.op == "*" {
		return 1
	}
	var right [10]big.Int
	r, scalar := 1, v.right.c
	if v.right.op != "int" {
		r = fastBDWalk(v.right, lo, hi, m, &right)
		scalar = &right[0]
	}
	// Write backwards so a broadcast left operand survives until lane zero.
	for i := max(l, r) - 1; i >= 0; i-- {
		a, b := &dst[min(i, l-1)], scalar
		if r != 1 {
			b = &right[i]
		}
		switch v.op {
		case "+":
			dst[i].Add(a, b)
		case "-":
			dst[i].Sub(a, b)
		case "*":
			dst[i].Mul(a, b)
		}
	}
	return max(l, r)
}

// On a width w, let y=j*(w-1-j). Each pair f(j)+f(w-1-j) is an
// integer polynomial in y of degree at most floor(deg/2), since the
// arguments have constant sum. We need at most five pairs. Even degrees
// may require one extra sample in exchange for a smaller interpolation.
func fastBD(p *problem, tree *node) *big.Int {
	total := new(big.Int)
	if p.length == 0 {
		return total
	}
	if tree.op == "int" {
		return total.Mul(tree.c, big.NewInt(p.length))
	}
	if tree.op == "x" {
		total.Mul(big.NewInt(p.length), big.NewInt(p.length-1))
		return total.Rsh(total, 1)
	}
	slices.Sort(p.cuts)
	var row [10]big.Int
	var weight, term, sum, factor big.Int
	var lo int64
	for _, hi := range p.cuts {
		w := hi - lo
		if w == 0 {
			continue
		}
		m := int(min(w, int64(2*(tree.deg/2+1))))
		m = fastBDWalk(tree, lo, hi, m, &row)
		lo = hi
		if m == 1 {
			total.Add(total, term.Mul(&row[0], factor.SetInt64(w)))
			continue
		}
		if int64(m) == w {
			for i := 0; i < m; i++ {
				total.Add(total, &row[i])
			}
			continue
		}
		pairs := m / 2
		for i := 0; i < pairs; i++ {
			row[i].Add(&row[2*i], &row[2*i+1])
		}
		if pairs <= 2 {
			// Exact through cubics. Averaging y gives (w-1)*(w-2)/6.
			if pairs == 2 {
				term.Sub(&row[1], &row[0]).Mul(&term, factor.SetInt64(w-1))
				row[0].Mul(&row[0], factor.SetInt64(6)).Add(&row[0], &term)
			}
			sum.Mul(&row[0], factor.SetInt64(w))
			if pairs == 2 {
				sum.Quo(&sum, factor.SetInt64(6))
			}
		} else {
			// The kth Newton basis in y equals the product of the two
			// falling factorials of length k at j and w-1-j. Summing it
			// gives (k!)^2*C(w,2k+1). All divided differences are integral.
			weight.SetInt64(w)
			sum.Mul(&weight, &row[0])
			for k := 1; k < pairs; k++ {
				d := int64(k)
				for i := 0; i < pairs-k; i++ {
					gap := d * (w - 1 - 2*int64(i) - d)
					row[i].Sub(&row[i+1], &row[i]).Quo(&row[i], factor.SetInt64(gap))
				}
				weight.Mul(&weight, factor.SetInt64(d*(w-2*d+1)))
				weight.Mul(&weight, factor.SetInt64(w-2*d))
				weight.Quo(&weight, factor.SetInt64(2*(2*d+1)))
				sum.Add(&sum, term.Mul(&weight, &row[0]))
			}
		}
		// Pairing counted every position twice, including an odd midpoint.
		total.Add(total, sum.Rsh(&sum, 1))
	}
	return total
}
