package main

import (
	"math/big"
	"math/bits"
	"slices"
)

// Correct the unsigned high word for each negative operand. A signed
// product fits exactly when the high word sign-extends the low word.
func fastRMul(a, b int64) (int64, bool) {
	hi, lo := bits.Mul64(uint64(a), uint64(b))
	hi -= uint64(a>>63) & uint64(b)
	hi -= uint64(b>>63) & uint64(a)
	return int64(lo), hi == uint64(int64(lo)>>63)
}

func fastRAdd(a, b int64) (int64, bool) {
	s := a + b
	return s, (s^a)&(s^b) >= 0
}

// Only the sign is consumed. If a Horner intermediate overflows, redo
// this one predicate from its original coefficients in full precision.
func fastRTestValue(v *node, x int64) int64 {
	if x == 0 {
		return int64(v.c.Sign())
	}
	if v.a.IsInt64() && v.b.IsInt64() && v.c.IsInt64() {
		u, ok1 := fastRMul(v.a.Int64(), x)
		w, ok2 := fastRAdd(u, v.b.Int64())
		y, ok3 := fastRMul(w, x)
		z, ok4 := fastRAdd(y, v.c.Int64())
		if ok1 && ok2 && ok3 && ok4 {
			return z
		}
	}
	var arg, t big.Int
	arg.SetInt64(x)
	t.Mul(v.a, &arg).Add(&t, v.b).Mul(&t, &arg).Add(&t, v.c)
	return int64(t.Sign())
}

// Return twice the active polynomial at twiceMid/2. Decide all tests
// at lo, an actual integer in the span. The midpoint can be fractional
// and its predicate signs need not match those at integer positions.
func fastRTwice(v *node, lo, twiceMid int64) (int64, bool) {
	for v.op == "if" {
		z := fastRTestValue(v, lo)
		var pass bool
		switch {
		case z < 0:
			pass = v.test == "<" || v.test == "<=" || v.test == "!="
		case z > 0:
			pass = v.test == ">" || v.test == ">=" || v.test == "!="
		default:
			pass = v.test == "==" || v.test == "<=" || v.test == ">="
		}
		if pass {
			v = v.left
		} else {
			v = v.right
		}
	}
	switch v.op {
	case "int":
		return 2 * v.c.Int64(), true
	case "x":
		return twiceMid, true
	}
	a, ok := fastRTwice(v.left, lo, twiceMid)
	if !ok || (a == 0 && v.op == "*") {
		return a, ok
	}
	b, ok := fastRTwice(v.right, lo, twiceMid)
	if !ok {
		return 0, false
	}
	switch v.op {
	case "+":
		return fastRAdd(a, b)
	case "-":
		d := a - b
		return d, (a^b)&(a^d) >= 0
	default:
		// At integer points both values are doubled integers. For
		// affine products at least one operand has degree zero.
		if a&1 == 0 {
			return fastRMul(a/2, b)
		}
		return fastRMul(a, b/2)
	}
}

func fastR(p *problem, tree *node) *big.Int {
	if p.length == 0 {
		return new(big.Int)
	}
	if p.length <= 2 {
		// With two positions on a single affine span, the doubled
		// midpoint already gives the entire answer.
		if p.length == 2 && tree.deg <= 1 && len(p.cuts) == 1 {
			if sum, ok := fastRTwice(tree, 0, 1); ok {
				return big.NewInt(sum)
			}
		} else if a, ok := fastRTwice(tree, 0, 0); ok {
			if p.length == 1 {
				return big.NewInt(a / 2)
			}
			// Two halved signed values always sum in int64.
			if b, fits := fastRTwice(tree, 1, 2); fits {
				return big.NewInt(a/2 + b/2)
			}
		}
		exact := new(big.Int).Set(tree.value(new(big.Int)))
		if p.length == 2 {
			exact.Add(exact, tree.value(big.NewInt(1)))
		}
		return exact
	}
	if tree.deg > 1 {
		return p.sum(tree)
	}

	// The sum over a span is its width times the affine midpoint value.
	// Accumulate small terms separately and widen only exceptional spans.
	slices.Sort(p.cuts)
	var lo, small int64
	var wide, term, arg big.Int
	for _, hi := range p.cuts {
		if hi == lo {
			continue
		}
		width := hi - lo
		twice, ok := fastRTwice(tree, lo, lo+hi-1)
		if ok {
			if width&1 == 0 {
				width /= 2
			} else {
				twice /= 2
			}
			part, fit := fastRMul(width, twice)
			sum, safe := fastRAdd(small, part)
			if fit && safe {
				small = sum
				lo = hi
				continue
			}
			term.SetInt64(width)
			term.Mul(&term, arg.SetInt64(twice))
		} else {
			// The endpoint sum equals twice the midpoint value. Each
			// endpoint may return its argument, so keep the inputs apart.
			left := tree.value(big.NewInt(lo))
			right := tree.value(big.NewInt(hi - 1))
			term.Add(left, right)
			term.Mul(&term, arg.SetInt64(width)).Rsh(&term, 1)
		}
		wide.Add(&wide, &term)
		lo = hi
	}
	if wide.Sign() == 0 {
		return wide.SetInt64(small)
	}
	return wide.Add(&wide, term.SetInt64(small))
}
