package main

import (
	"math/big"
	"slices"
)

// Samples start at the inclusive ends. Then take the next pair inward
// or the center for an odd-width cubic.
// Equal pointers in the first two slots mark a broadcast constant.
type fastGPoints [4]*big.Int

type fastGWork struct {
	x    [4]big.Int
	test big.Int
	rows [24][4]big.Int
}

// Every predicate has constant sign between consecutive cuts. Choose an
// arm once, even when the arithmetic needs several samples from that arm.
func fastGEval(v *node, w *fastGWork, row, count int) fastGPoints {
	for v.op == "if" {
		s := v.c.Sign()
		if x := &w.x[0]; x.Sign() != 0 {
			q := &w.test
			q.Mul(v.a, x).Add(q, v.b).Mul(q, x).Add(q, v.c)
			s = q.Sign()
		}
		var take bool
		switch v.test {
		case "<":
			take = s < 0
		case "<=":
			take = s <= 0
		case "==":
			take = s == 0
		case "!=":
			take = s != 0
		case ">=":
			take = s >= 0
		case ">":
			take = s > 0
		}
		if take {
			v = v.left
		} else {
			v = v.right
		}
	}
	switch v.op {
	case "int":
		return fastGPoints{v.c, v.c, v.c, v.c}
	case "x":
		return fastGPoints{&w.x[0], &w.x[1], &w.x[2], &w.x[3]}
	}

	// Only the left result stays live while computing the right. Operations
	// write to scratch, never to a borrowed literal or coordinate.
	a := fastGEval(v.left, w, row, count)
	b := fastGEval(v.right, w, row+1, count)
	if a[0] == a[1] && b[0] == b[1] {
		count = 1
	}
	// A computed constant on the left can occupy row[0] in every lane.
	// Consume its other uses before overwriting that cell.
	for i := count - 1; i >= 0; i-- {
		z := &w.rows[row][i]
		switch v.op {
		case "+":
			z.Add(a[i], b[i])
		case "-":
			z.Sub(a[i], b[i])
		case "*":
			z.Mul(a[i], b[i])
		}
		a[i] = z
	}
	if count == 1 {
		return fastGPoints{a[0], a[0], a[0], a[0]}
	}
	return a
}

// fastG sums polynomials through degree three by exact endpoint weights.
// Higher degrees use the original method unless four samples cover the row.
func fastG(p *problem, tree *node) *big.Int {
	if p.length == 0 {
		return new(big.Int)
	}
	if tree.deg > 3 && p.length > 4 {
		return p.sum(tree)
	}
	if tree.op == "int" {
		return new(big.Int).Mul(tree.c, big.NewInt(p.length))
	}
	if tree.op == "x" {
		n := big.NewInt(p.length)
		return n.Mul(n, big.NewInt(p.length-1)).Rsh(n, 1)
	}
	slices.Sort(p.cuts)
	total := new(big.Int)
	var w fastGWork
	var s, t big.Int
	lo := int64(0)
	for _, hi := range p.cuts {
		width := hi - lo
		if width == 0 {
			continue
		}
		m := int(min(int64(tree.deg+1), width))
		w.x[0].SetInt64(lo)
		if m > 1 {
			w.x[1].SetInt64(hi - 1)
		}
		centered := m == 4 && width&1 != 0
		if centered {
			m = 3
			w.x[2].SetInt64(lo + width/2)
		} else if m > 2 {
			w.x[2].SetInt64(lo + 1)
		}
		if m > 3 {
			w.x[3].SetInt64(hi - 2)
		}
		f := fastGEval(tree, &w, 0, m)
		lo = hi

		switch {
		case int64(m) == width:
			// All samples are distinct and cover this narrow interval.
			for i := 0; i < m; i++ {
				total.Add(total, f[i])
			}
			continue
		case m == 1 || f[0] == f[1]:
			s.Mul(f[0], big.NewInt(width))
		case m == 2:
			s.Add(f[0], f[1])
			s.Mul(&s, big.NewInt(width)).Rsh(&s, 1)
		case centered:
			// Odd powers about the center cancel. Match the constant
			// and square moments on -k..k with just three samples.
			k := width / 2
			s.Add(f[0], f[1]).Mul(&s, big.NewInt(k+1))
			t.Mul(f[2], big.NewInt(4*k-2))
			s.Add(&s, &t).Mul(&s, big.NewInt(width)).Quo(&s, big.NewInt(6*k))
		case m == 3:
			// Sum the three Lagrange basis functions on 0..width-1.
			s.Mul(f[0], big.NewInt(5-width))
			t.Mul(f[2], big.NewInt(width-1))
			s.Add(&s, &t)
			t.Lsh(f[1], 1)
			s.Add(&s, &t).Mul(&s, big.NewInt(width)).Quo(&s, big.NewInt(6))
		case m == 4:
			// Reflecting a cubic cancels the cubic term. The reflected pair
			// at i equals E + (N-E)*i*(width-1-i)/(width-2), where E is
			// the endpoint pair and N the next pair inward.
			s.Add(f[0], f[1])
			t.Add(f[2], f[3])
			s.Mul(&s, big.NewInt(7-width))
			t.Mul(&t, big.NewInt(width-1))
			s.Add(&s, &t).Mul(&s, big.NewInt(width)).Quo(&s, big.NewInt(12))
		}
		total.Add(total, &s)
	}
	return total
}
