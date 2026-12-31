package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

func number(n int64) *Expr               { return &Expr{Op: "int", Value: n} }
func variable(i int) *Expr               { return &Expr{Op: "var", Index: i} }
func op(symbol string, x, y *Expr) *Expr { return &Expr{Op: symbol, L: x, R: y} }

func raised(e *Expr, power int) *Expr {
	v := e
	for i := 1; i < power; i++ {
		v = op("*", v, e)
	}
	return v
}

// A position-by-position oracle for tiny domains only.
func at(e *Expr, indices []int64) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "var":
		return big.NewInt(indices[e.Index])
	}
	a, b := at(e.L, indices), at(e.R, indices)
	switch e.Op {
	case "+":
		return a.Add(a, b)
	case "-":
		return a.Sub(a, b)
	case "*":
		return a.Mul(a, b)
	}
	panic("invalid expression")
}

func literal(t *testing.T, bounds [][]int64, e *Expr) *big.Int {
	t.Helper()
	indices := make([]int64, len(bounds))
	sum := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(bounds) {
			sum.Add(sum, at(e, indices))
			return
		}
		row := bounds[i]
		// The tests below use tiny rows and reject any larger prefix.
		if row[0] > 32 {
			t.Fatal("non-tiny literal offset")
		}
		n := row[0]
		for j, c := range row[1:] {
			n += c * indices[j]
		}
		if n > 32 {
			t.Fatal("non-tiny literal limit")
		}
		for x := int64(0); x < n; x++ {
			indices[i] = x
			visit(i + 1)
		}
	}
	visit(0)
	return sum
}

func compare(t *testing.T, bounds [][]int64, e *Expr, want *big.Int) {
	t.Helper()
	got := Solve(bounds, e)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("bounds %v gave %v, want %v", bounds, got, want)
	}
}

func TestLiteralGrid(t *testing.T) {
	rng := rand.New(rand.NewSource(61061))
	for trial := 0; trial < 320; trial++ {
		d := 1 + trial%5
		bounds := make([][]int64, d)
		for i := 0; i < d; i++ {
			row := make([]int64, i+1)
			row[0] = 1 + rng.Int63n(2)
			switch (trial / 5) % 5 {
			case 0:
				row[0] = rng.Int63n(4)
			case 1:
				if i > 0 {
					row[i] = 1
				}
			case 2:
				if i > 0 {
					row[1+rng.Intn(i)] = 1
				}
			case 3:
				if i > 0 {
					row[0] = 1
					for j := 1; j <= i; j++ {
						row[j] = 1
					}
				}
			case 4:
				if i == d-1 && i > 0 {
					row[1] = 8
				}
			}
			bounds[i] = row
		}

		// Degree at most 10-d, at most 39 nodes, including repeated indices.
		degree := 1 + rng.Intn(10-d)
		term := op("-", variable(rng.Intn(d)), number(rng.Int63n(7)-3))
		for k := 1; k < degree; k++ {
			factor := op("+", variable(rng.Intn(d)), number(rng.Int63n(9)-4))
			term = op("*", term, factor)
		}
		e := op("-", op("*", number(rng.Int63n(23)-11), term), number(rng.Int63n(41)-20))
		compare(t, bounds, e, literal(t, bounds, e))
	}
}

// Telescoping (x+1)^(p+1)-x^(p+1) isolates the p-th ordinary power sum.
// This control uses no falling-factorial expansion.
func referencePower(n int64, degree int) *big.Int {
	sums := make([]big.Int, degree+1)
	for p := 0; p <= degree; p++ {
		k := big.NewInt(int64(p + 1))
		residual := new(big.Int).Exp(big.NewInt(n), k, nil)
		for j := 0; j < p; j++ {
			c := new(big.Int).Binomial(int64(p+1), int64(j))
			residual.Sub(residual, c.Mul(c, &sums[j]))
		}
		sums[p].Quo(residual, k)
	}
	return &sums[degree]
}

func TestDependentEighthPowers(t *testing.T) {
	for _, n := range []int64{0, 1, 2, 7, 13, 1_000_000_000_000_000} {
		bounds := [][]int64{{n}, {0, 1}}
		outer := raised(variable(0), 8)
		inner := raised(variable(1), 8)
		// Each outer value x occurs x times. Inner y occurs n-1-y times.
		ninth := referencePower(n, 9)
		weighted := new(big.Int).Mul(big.NewInt(n-1), referencePower(n, 8))
		weighted.Sub(weighted, ninth)
		compare(t, bounds, outer, ninth)
		compare(t, bounds, inner, weighted)
		if n <= 13 {
			compare(t, bounds, outer, literal(t, bounds, outer))
			compare(t, bounds, inner, literal(t, bounds, inner))
		}
	}
}

func TestDenseDegreeLimit(t *testing.T) {
	// Every elimination can pass its highest power to the preceding index.
	// The outer stop is small enough to truncate the last expansion.
	bounds := [][]int64{{2}, {1, 1}, {1, 1, 1}, {1, 1, 1, 1}, {1, 1, 1, 1, 1}}
	fifth := raised(op("-", variable(4), number(1_000_000)), 5)
	compare(t, bounds, fifth, literal(t, bounds, fifth))
	// A constant stop of two may discard higher falling factorials, but
	// it must still retain their source powers in the lower orders.
	mixed := [][]int64{{4}, {2, 0}, {0, 2, 1}}
	product := op("*", raised(variable(1), 5), raised(variable(2), 2))
	compare(t, mixed, product, literal(t, mixed, product))
}

func TestLargeIdentities(t *testing.T) {
	const n int64 = 1_000_000_000_000_000
	N := big.NewInt(n)
	x := variable(0)

	// A ninth-degree finite difference telescopes exactly.
	delta := op("-", raised(op("+", x, number(1)), 9), raised(x, 9))
	compare(t, [][]int64{{n}}, delta, new(big.Int).Exp(N, big.NewInt(9), nil))

	// A strictly descending chain chooses five distinct positions.
	chain := [][]int64{{n}, {0, 1}, {0, 0, 1}, {0, 0, 0, 1}, {0, 0, 0, 0, 1}}
	choose := new(big.Int).Binomial(n, 5)
	compare(t, chain, number(-17), choose.Mul(choose, big.NewInt(-17)))

	// Summing 2z+1 gives the square of 8*(x+y+1). Over an n by n
	// square the sum of (x+y+1)^2 is n^2*(7*n^2-1)/6.
	square := new(big.Int).Mul(N, N)
	expected := new(big.Int).Mul(square, big.NewInt(7))
	expected.Sub(expected, big.NewInt(1))
	expected.Mul(expected, square)
	expected.Mul(expected, big.NewInt(64))
	expected.Quo(expected, big.NewInt(6))
	odd := op("+", op("*", number(2), variable(2)), number(1))
	compare(t, [][]int64{{n}, {n, 0}, {8, 8, 8}}, odd, expected)

	// Each independent axis contributes -n^2.
	box := [][]int64{{n}, {n, 0}, {n, 0, 0}, {n, 0, 0, 0}, {n, 0, 0, 0, 0}}
	negativeOdd := func(i int) *Expr { return op("-", op("*", number(-2), variable(i)), number(1)) }
	product := negativeOdd(0)
	for i := 1; i < 5; i++ {
		product = op("*", product, negativeOdd(i))
	}
	tenth := new(big.Int).Exp(N, big.NewInt(10), nil)
	compare(t, box, product, tenth.Neg(tenth))
}

func TestZerosAndOwnership(t *testing.T) {
	bounds := [][]int64{{1}, {1, 8}, {1, 4, 8}, {0, 1, 2, 3}}
	compare(t, bounds, number(9), new(big.Int))
	compare(t, [][]int64{{0}, {5, 7}}, number(-11), new(big.Int))
	compare(t, [][]int64{{1}}, variable(0), new(big.Int))

	// A balanced 63-node constant tree shares child pointers deliberately.
	huge := number(-1_000_000)
	for k := 0; k < 5; k++ {
		huge = op("*", huge, huge)
	}
	want := new(big.Int).Exp(big.NewInt(10), big.NewInt(192), nil)
	compare(t, [][]int64{{1}}, huge, want)

	rows := [][]int64{{4}, {2, 3}}
	shared := op("+", variable(0), number(-9))
	e := op("-", op("*", shared, shared), shared)
	value := literal(t, rows, e)
	first := Solve(rows, e)
	second := Solve(rows, e)
	if first == nil || second == nil || first == second || first.Cmp(value) != 0 {
		t.Fatal("missing, inaccurate or shared result")
	}
	first.SetInt64(11)
	if second.Cmp(value) != 0 || shared.R.Value != -9 ||
		!slices.Equal(rows[0], []int64{4}) || !slices.Equal(rows[1], []int64{2, 3}) {
		t.Fatal("answer or inputs mutated")
	}
	zero := op("-", shared, shared)
	z := Solve(rows, zero)
	if z == nil || z.Sign() != 0 {
		t.Fatal("cancellation failed")
	}
	z.SetInt64(123)
	compare(t, rows, zero, new(big.Int))
}
