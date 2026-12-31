package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

func number(v int64) *Expr { return &Expr{Op: "int", Value: v} }
func index(i int) *Expr    { return &Expr{Op: "var", Index: i} }
func binary(op string, a, b *Expr) *Expr {
	return &Expr{Op: op, L: a, R: b}
}

func powerOf(base *Expr, exponent int) *Expr {
	if exponent == 0 {
		return number(1)
	}
	p := base
	for k := 1; k < exponent; k++ {
		p = binary("*", p, base)
	}
	return p
}

func literalCost(e *Expr, values []int64) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "var":
		return big.NewInt(values[e.Index])
	}
	a, b := literalCost(e.L, values), literalCost(e.R, values)
	switch e.Op {
	case "+":
		return new(big.Int).Add(a, b)
	case "-":
		return new(big.Int).Sub(a, b)
	default:
		return new(big.Int).Mul(a, b)
	}
}

// Used only with tiny bounds. No closed forms enter this reference.
func enumerateSmall(bounds [][]int64, e *Expr) *big.Int {
	values := make([]int64, len(bounds))
	answer := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(bounds) {
			answer.Add(answer, literalCost(e, values))
			return
		}
		stop := bounds[i][0]
		for j, a := range bounds[i][1:] {
			stop += a * values[j]
		}
		if stop > 64 {
			panic("oversized literal test")
		}
		for x := int64(0); x < stop; x++ {
			values[i] = x
			visit(i + 1)
		}
	}
	visit(0)
	return answer
}

func expectSum(t *testing.T, bounds [][]int64, e *Expr, want *big.Int) {
	t.Helper()
	copyRows := make([][]int64, len(bounds))
	for i, row := range bounds {
		copyRows[i] = slices.Clone(row)
	}
	nodes := make(map[*Expr]Expr)
	var save func(*Expr)
	save = func(x *Expr) {
		if x == nil {
			return
		}
		if _, ok := nodes[x]; ok {
			return
		}
		nodes[x] = *x
		save(x.L)
		save(x.R)
	}
	save(e)
	got := Solve(bounds, e)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("bounds %v, got %v want %v", bounds, got, want)
	}
	for i, row := range bounds {
		if !slices.Equal(row, copyRows[i]) {
			t.Fatal("mutated stop")
		}
	}
	for node, before := range nodes {
		if *node != before {
			t.Fatal("mutated expression")
		}
	}
}

func randomTree(r *rand.Rand, d, height, degree int) *Expr {
	if height == 0 || r.Intn(6) == 0 {
		if degree > 0 && r.Intn(2) == 0 {
			return index(r.Intn(d))
		}
		return number([...]int64{-1000000, -7, -1, 0, 1, 5, 1000000}[r.Intn(7)])
	}
	op := [...]string{"+", "-", "*"}[r.Intn(3)]
	a, b := degree, degree
	if op == "*" {
		a = r.Intn(degree + 1)
		b -= a
	}
	return binary(op, randomTree(r, d, height-1, a), randomTree(r, d, height-1, b))
}

func TestSmallNestedTotals(t *testing.T) {
	r := rand.New(rand.NewSource(270091))
	for sample := 0; sample < 350; sample++ {
		d := 1 + sample%5
		bounds := make([][]int64, d)
		for i := range bounds {
			row := make([]int64, i+1)
			row[0] = int64(1 + r.Intn(3))
			if sample%7 == 0 {
				row[0]--
			}
			if i > 0 && sample%4 != 0 {
				row[1+r.Intn(i)]++
				if i == d-1 && i > 1 {
					row[1+r.Intn(i)]++
				}
			}
			bounds[i] = row
		}
		e := randomTree(r, d, 1+r.Intn(5), 10-d)
		expectSum(t, bounds, e, enumerateSmall(bounds, e))
	}
}

func TestPowerIdentities(t *testing.T) {
	for degree := 0; degree <= 9; degree++ {
		for b := int64(0); b <= 14; b++ {
			rows := [][]int64{{b}}
			term := powerOf(index(0), degree)
			expectSum(t, rows, term, enumerateSmall(rows, term))
			if degree <= 8 {
				term = powerOf(index(1), degree)
				rows = [][]int64{{b}, {0, 2}}
				expectSum(t, rows, term, enumerateSmall(rows, term))
			}
		}
	}
}

func TestEmptyAndShared(t *testing.T) {
	common := binary("-", index(1), index(0))
	squared := binary("*", common, common)
	for _, rows := range [][][]int64{
		{{0}, {3, 8}}, {{1}, {0, 8}}, {{1}, {7, 8}},
		{{6}, {1, 0}}, {{3}, {0, 8}}, {{3}, {2, 3}, {1, 2, 5}},
	} {
		expectSum(t, rows, squared, enumerateSmall(rows, squared))
		expectSum(t, rows, binary("-", squared, squared), new(big.Int))
	}
	rows := [][]int64{{4}, {3, 2}}
	a, b := Solve(rows, squared), Solve(rows, squared)
	a.SetInt64(-1)
	if b.Cmp(enumerateSmall(rows, squared)) != 0 {
		t.Fatal("shared result")
	}
}

func TestDenseDegreeLimit(t *testing.T) {
	// All 252 monomials of degree at most five appear after expansion.
	base := number(1)
	for i := 0; i < 5; i++ {
		base = binary("+", base, index(i))
	}
	e := powerOf(base, 5)
	rows := [][]int64{{2}, {2, 0}, {2, 0, 0}, {2, 0, 0, 0}, {0, 8, 8, 8, 8}}
	expectSum(t, rows, e, enumerateSmall(rows, e))
}

// The total of x_i^8 over 0 <= y <= 2x has degree at most ten in
// the outer stop. Interpolate from eleven literal sums.
func degreeTenControl(n int64, e *Expr) *big.Int {
	var samples [11]*big.Int
	for i := range samples {
		samples[i] = enumerateSmall([][]int64{{int64(i)}, {1, 2}}, e)
	}
	answer := new(big.Int)
	for j := range samples {
		basis := new(big.Int).Binomial(n, int64(j))
		answer.Add(answer, new(big.Int).Mul(samples[0], basis))
		for i := 1; i < len(samples)-j; i++ {
			samples[i-1] = new(big.Int).Sub(samples[i], samples[i-1])
		}
	}
	return answer
}

func TestLargeNestedTotals(t *testing.T) {
	const n int64 = 1_000_000_000_000_000
	N := big.NewInt(n)
	x := index(0)
	telescope := binary("-", powerOf(binary("+", x, number(1)), 9), powerOf(x, 9))
	expectSum(t, [][]int64{{n}}, telescope, new(big.Int).Exp(N, big.NewInt(9), nil))

	for i := 0; i < 2; i++ {
		e := powerOf(index(i), 8)
		expectSum(t, [][]int64{{n}, {1, 2}}, e, degreeTenControl(n, e))
	}

	// Nonincreasing five-tuples are multisets of size five.
	chain := [][]int64{{n}, {1, 1}, {1, 0, 1}, {1, 0, 0, 1}, {1, 0, 0, 0, 1}}
	multisets := new(big.Int).Binomial(n+4, 5)
	expectSum(t, chain, number(-37), new(big.Int).Mul(multisets, big.NewInt(-37)))

	// The last index contributes 120 times choose(x[4],5). Each inclusive
	// inner sum raises the lower binomial argument by one.
	last := index(4)
	falling := last
	for k := int64(1); k < 5; k++ {
		falling = binary("*", falling, binary("-", last, number(k)))
	}
	marked := new(big.Int).Binomial(n+4, 10)
	expectSum(t, chain, falling, new(big.Int).Mul(big.NewInt(120), marked))

	// In the square, swapping x and y cancels the symmetric part of the
	// height. The remaining sum is n^2*(n^2-1)/12 before the signed weight.
	square := new(big.Int).Mul(N, N)
	numerator := new(big.Int).Mul(square, new(big.Int).Sub(square, big.NewInt(1)))
	weight := number(-12345)
	signed := new(big.Int).Mul(big.NewInt(weight.Value), numerator)
	expectSum(t, [][]int64{{n}, {n, 0}, {n, 8, 7}},
		binary("*", weight, binary("-", x, index(1))),
		new(big.Int).Quo(signed, big.NewInt(12)))

	box := make([][]int64, 5)
	e := number(1)
	for i := range box {
		box[i] = make([]int64, i+1)
		box[i][0] = n
		e = binary("*", e, binary("+", index(i), number(1)))
	}
	triangle := new(big.Int).Binomial(n+1, 2)
	expectSum(t, box, e, new(big.Int).Exp(triangle, big.NewInt(5), nil))

	largeConstant := powerOf(number(-1000000), 19)
	coefficient := new(big.Int).Exp(big.NewInt(-1000000), big.NewInt(19), nil)
	expectSum(t, [][]int64{{n}}, largeConstant, new(big.Int).Mul(coefficient, N))
	expectSum(t, [][]int64{{1}, {n, 8}, {0, 5, 0}}, index(1), new(big.Int))
}
