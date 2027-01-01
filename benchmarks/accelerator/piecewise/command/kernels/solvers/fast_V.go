package main

import (
	"math/big"
	"slices"
)

// Live polynomials represent disjoint subtrees. Their degrees sum to at
// most 48 (the leaf limit), with one constant per stack entry (at most 24).
type fastVWork struct {
	coeff               [72]big.Int
	buf                 [9]big.Int
	x, y, u, v, a, b, c big.Int
}

// Every predicate has constant sign on [lo,hi). Resolve it just at lo.
func fastVBranch(w *fastVWork, n *node) *node {
	s := n.c.Sign()
	if w.x.Sign() != 0 {
		w.u.Mul(n.a, &w.x).Add(&w.u, n.b)
		s = w.v.Mul(&w.u, &w.x).Add(&w.v, n.c).Sign()
	}
	test := n.test
	if (s < 0 && (test == "<" || test == "<=" || test == "!=")) ||
		(s == 0 && (test == "==" || test == "<=" || test == ">=")) ||
		(s > 0 && (test == ">" || test == ">=" || test == "!=")) {
		return n.left
	}
	return n.right
}

// Replace adjacent coefficient vectors by their sum, difference or product.
func fastVReduce(w *fastVWork, op byte, z []big.Int, split int) int {
	l, r := z[:split], z[split:]
	if op != '*' {
		// Ascending writes can only overwrite already consumed right terms.
		for i := range r {
			if i >= split {
				z[i].SetInt64(0)
			}
			if op == '+' {
				z[i].Add(&z[i], &r[i])
			} else {
				z[i].Sub(&z[i], &r[i])
			}
		}
		return max(len(l), len(r))
	}
	size := len(z) - 1
	for k := 0; k < size; k++ {
		i := max(0, k-len(r)+1)
		t := w.buf[k].Mul(&l[i], &r[k-i])
		for j := i + 1; j <= k && j < split; j++ {
			t.Add(t, w.u.Mul(&l[j], &r[k-j]))
		}
	}
	for k := 0; k < size; k++ {
		z[k].Set(&w.buf[k])
	}
	return size
}

// Reuse the convolution buffer for M[k] = sum(x^k) on the current span.
// Summing (x+1)^(k+1)-x^(k+1) gives hi^(k+1)-lo^(k+1). Subtract all
// lower moments, leaving exactly (k+1)*M[k]. High degrees take O(d^2).
func fastVAdd(w *fastVWork, total *big.Int, size int, lo, hi int64) {
	if hi-lo == 1 {
		total.Add(total, &w.coeff[0])
		return
	}
	for size > 1 && w.coeff[size-1].Sign() == 0 {
		size--
	}
	m := &w.buf
	m[0].SetInt64(hi - lo)
	if size > 1 {
		m[1].Mul(&m[0], w.u.SetInt64(lo+hi-1))
		m[1].Rsh(&m[1], 1)
	}
	if size > 2 {
		w.y.SetInt64(hi)
		a, b, c := &w.a, &w.b, &w.c
		a.Mul(&w.x, &w.x)
		b.Mul(&w.y, &w.y)
		for k := 2; k < size; k++ {
			c.Mul(a, &w.x)
			a, c = c, a
			c.Mul(b, &w.y)
			b, c = c, b
			t := m[k].Sub(b, a)
			t.Sub(t, &m[0])
			choose := int64(k + 1)
			for j := 1; j < k; j++ {
				t.Sub(t, w.v.Mul(&m[j], w.u.SetInt64(choose)))
				choose = choose * int64(k+1-j) / int64(j+1)
			}
			t.Quo(t, w.u.SetInt64(int64(k+1)))
		}
	}
	for i := 0; i < size; i++ {
		total.Add(total, w.u.Mul(&m[i], &w.coeff[i]))
	}
}

func fastV(p *problem, tree *node) *big.Int {
	total := new(big.Int)
	if p.length == 0 {
		return total
	}
	slices.Sort(p.cuts)
	// An unfinished binary node adds one pending right child and one
	// reduction. Depth 24 bounds the task stack by 2*23+1.
	type task struct {
		n  *node
		op byte
	}
	var todo [47]task
	var start [25]int
	var w fastVWork
	lo := int64(0)
	for _, hi := range p.cuts {
		if hi == lo {
			continue
		}
		w.x.SetInt64(lo)
		todo[0] = task{n: tree}
		top := 0
		for pending := 1; pending > 0; {
			pending--
			job := todo[pending]
			if job.op != 0 {
				top--
				base := start[top-1]
				z := w.coeff[base:start[top+1]]
				start[top] = base + fastVReduce(&w, job.op, z, start[top]-base)
				continue
			}
			v := job.n
			for v.op == "if" {
				v = fastVBranch(&w, v)
			}
			pos := start[top]
			switch v.op {
			case "int":
				w.coeff[pos].Set(v.c)
			case "x":
				if hi-lo == 1 {
					w.coeff[pos].Set(&w.x)
				} else {
					w.coeff[pos].SetInt64(0)
					pos++
					w.coeff[pos].SetInt64(1)
				}
			default:
				todo[pending] = task{op: v.op[0]}
				todo[pending+1] = task{n: v.right}
				todo[pending+2] = task{n: v.left}
				pending += 3
				continue
			}
			top++
			start[top] = pos + 1
		}
		fastVAdd(&w, total, start[1], lo, hi)
		lo = hi
	}
	return total
}
