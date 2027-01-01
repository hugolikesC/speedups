package main

import (
	"math/big"
	"math/bits"
	"slices"
	"sort"
)

// Unvisited factors of a product. An addition shares this immutable tail
// between its two terms, with no product of breakpoint lists.
type fastAMTail struct {
	v    *node
	next *fastAMTail
}

// Prefix moments for indices below t. The sum of cubes is the square
// of the triangular number.
func fastAMMoment(t int64, degree int) int64 {
	switch degree {
	case 0:
		return t
	case 1:
		return t * (t - 1) / 2
	case 2:
		return t * (t - 1) * (2*t - 1) / 6
	default:
		u := t * (t - 1) / 2
		return u * u
	}
}

func fastAM(p *problem, tree *node) *big.Int {
	if p.length == 0 {
		return new(big.Int)
	}
	if tree.op == "int" {
		return new(big.Int).Mul(tree.c, big.NewInt(p.length))
	}
	if p.length <= 2 {
		z := new(big.Int).Set(tree.value(big.NewInt(0)))
		if p.length == 2 {
			z.Add(z, tree.value(big.NewInt(1)))
		}
		return z
	}
	// Bound n^(degree+1) by 2^62. Even the undivided square-sum
	// numerator is then strictly below 2^63.
	width := bits.Len64(uint64(p.length - 1))
	if tree.deg > 3 || (tree.deg+1)*width > 62 {
		return p.sum(tree)
	}
	ends := p.cuts
	slices.Sort(ends)
	at := func(i int) int64 {
		if i == 0 {
			return 0
		}
		return ends[i-1]
	}
	// Products of many sums can expand exponentially. Bound work before
	// discarding the partial result and using the general evaluator.
	budget := 5 * p.count
	var total, term, weight big.Int
	var visit func(*node, int, int, int64, int, *fastAMTail) bool
	visit = func(v *node, lo, hi int, scale int64, degree int, rest *fastAMTail) bool {
		if lo == hi {
			return true
		}
		budget--
		if budget < 0 {
			return false
		}
		switch v.op {
		case "+", "-":
			if !visit(v.left, lo, hi, scale, degree, rest) {
				return false
			}
			if v.op == "-" {
				scale = -scale
			}
			return visit(v.right, lo, hi, scale, degree, rest)
		case "*":
			return visit(v.left, lo, hi, scale, degree, &fastAMTail{v.right, rest})
		case "if":
			// Each term in the predicate has magnitude below 2^60.
			if (v.a.Sign() != 0 && v.a.BitLen()+2*width > 60) ||
				v.b.BitLen()+width > 60 || v.c.BitLen() > 60 {
				return false
			}
			a, b, c := v.a.Int64(), v.b.Int64(), v.c.Int64()
			flip := a < 0 || (a == 0 && b < 0)
			if flip {
				a, b, c = -a, -b, -c
			}
			// On the decreasing side of a convex quadratic, enter its
			// sublevel set. On the increasing side, leave it. Both search
			// predicates are monotone even if the set is empty. The parser
			// has already isolated every zero, so sample each span at end-1.
			find := func(exit bool, limit int64) int {
				return lo + sort.Search(hi-lo, func(i int) bool {
					x := ends[lo+i] - 1
					t := a*x + b
					right := t+a*x >= 0
					inside := t*x+c <= limit
					if exit {
						return right && !inside
					}
					return right || inside
				})
			}
			run := func(child *node, i, j int) bool {
				return visit(child, i, j, scale, degree, rest)
			}
			yes, no := v.left, v.right
			if v.test == "==" || v.test == "!=" {
				if v.test == "!=" {
					yes, no = no, yes
				}
				// Zero is the closed sublevel set minus the open one.
				i, j := find(false, 0), find(true, 0)
				k, l := find(false, -1), find(true, -1)
				if i == k && j == l {
					return run(no, lo, hi)
				}
				return run(no, lo, i) && run(yes, i, k) && run(no, k, l) &&
					run(yes, l, j) && run(no, j, hi)
			}
			swap := (v.test[0] == '>') != flip
			if swap {
				yes, no = no, yes
			}
			limit := int64(0)
			if (len(v.test) == 1) != swap {
				limit = -1
			}
			i, j := find(false, limit), find(true, limit)
			if i == j {
				return run(no, lo, hi)
			}
			return run(no, lo, i) && run(yes, i, j) && run(no, j, hi)
		case "x":
			degree++
		case "int":
			factor := v.c.Int64()
			if factor == 0 {
				return true
			}
			product := scale * factor
			// Keep negation exact too, including before a later subtraction.
			if product == -1<<63 || product/factor != scale {
				return false
			}
			scale = product
		}
		if rest != nil {
			return visit(rest.v, lo, hi, scale, degree, rest.next)
		}
		mass := fastAMMoment(at(hi), degree) - fastAMMoment(at(lo), degree)
		term.Mul(term.SetInt64(scale), weight.SetInt64(mass))
		total.Add(&total, &term)
		return true
	}
	if !visit(tree, 0, len(ends), 1, 0, nil) {
		return p.sum(tree)
	}
	return &total
}
