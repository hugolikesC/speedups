package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func number(n int64) *Expr               { return &Expr{Op: "int", Value: n} }
func variable(i int) *Expr               { return &Expr{Op: "var", Index: i} }
func binary(op string, a, b *Expr) *Expr { return &Expr{Op: op, L: a, R: b} }

func repeatFactor(e *Expr, n int) *Expr {
	if n == 0 {
		return number(1)
	}
	result := e
	for i := 1; i < n; i++ {
		result = binary("*", result, e)
	}
	return result
}

func falling(index, n int) *Expr {
	x := variable(index)
	product := x
	for j := 1; j < n; j++ {
		product = binary("*", product, binary("-", x, number(int64(j))))
	}
	return product
}

// Read the expression afresh at one concrete position.
func point(e *Expr, x []int64) *big.Int {
	switch e.Op {
	case "var":
		return big.NewInt(x[e.Index])
	case "int":
		return big.NewInt(e.Value)
	}
	a, b := point(e.L, x), point(e.R, x)
	switch e.Op {
	case "+":
		return a.Add(a, b)
	case "-":
		return a.Sub(a, b)
	case "*":
		return a.Mul(a, b)
	}
	panic("unknown operator")
}

// Used only on small problems with small stops.
func literal(bounds [][]int64, e *Expr) *big.Int {
	x := make([]int64, len(bounds))
	total := new(big.Int)
	var walk func(int)
	walk = func(i int) {
		if i == len(bounds) {
			total.Add(total, point(e, x))
			return
		}
		end := bounds[i][0]
		for j, c := range bounds[i][1:] {
			end += c * x[j]
		}
		for x[i] = 0; x[i] < end; x[i]++ {
			walk(i + 1)
		}
	}
	walk(0)
	return total
}

func compare(t *testing.T, bounds [][]int64, e *Expr, want *big.Int) {
	t.Helper()
	got := Solve(bounds, e)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("bounds %v got %v want %v", bounds, got, want)
	}
}

func randomExpr(r *rand.Rand, d, budget, depth int) *Expr {
	if depth == 0 || r.Intn(6) == 0 {
		if budget > 0 && r.Intn(3) != 0 {
			return variable(r.Intn(d))
		}
		return number(int64(r.Intn(13) - 6))
	}
	left, right := budget, budget
	op := []string{"+", "-", "*"}[r.Intn(3)]
	if op == "*" {
		left = r.Intn(budget + 1)
		right = budget - left
	}
	return binary(op, randomExpr(r, d, left, depth-1), randomExpr(r, d, right, depth-1))
}

func TestSmallProblems(t *testing.T) {
	r := rand.New(rand.NewSource(633))
	for trial := 0; trial < 330; trial++ {
		d := 1 + trial%5
		bounds := make([][]int64, d)
		for i := range bounds {
			row := make([]int64, i+1)
			row[0] = 1 + int64(r.Intn(3))
			switch (trial / 5) % 6 {
			case 0:
				// Independent rectangular bounds.
			case 1:
				if i > 0 {
					row[0], row[i] = 1, 1
				}
			case 2:
				if i > 0 {
					row[0], row[1] = int64(r.Intn(2)), int64(1+r.Intn(2))
				}
			case 3:
				row[0] = int64(1 + r.Intn(2))
				if i == d-1 {
					for j := 1; j <= i; j++ {
						row[j] = int64(1 + r.Intn(8))
					}
				}
			case 4:
				row[0] = int64(r.Intn(2))
				if i > 0 {
					row[i] = 1
				}
			case 5:
				if i > 0 {
					row[0], row[i] = int64(r.Intn(2)), 1
					if i > 1 {
						row[i-1] = 1
					}
				}
			}
			bounds[i] = row
		}
		e := randomExpr(r, d, 10-d, 4)
		compare(t, bounds, e, literal(bounds, e))
	}
}

func TestAllPowers(t *testing.T) {
	for degree := 0; degree <= 9; degree++ {
		e := repeatFactor(variable(0), degree)
		for n := int64(0); n <= 13; n++ {
			bounds := [][]int64{{n}}
			compare(t, bounds, e, literal(bounds, e))
		}
	}
	for _, e := range []*Expr{
		repeatFactor(variable(0), 8),
		repeatFactor(variable(1), 8),
		repeatFactor(binary("-", variable(0), variable(1)), 8),
	} {
		for _, bounds := range [][][]int64{{{7}, {0, 2}}, {{4}, {1, 8}}, {{1}, {1, 8}}} {
			compare(t, bounds, e, literal(bounds, e))
		}
	}
}

func TestDenseExpansion(t *testing.T) {
	// Expanding this fifth power reaches every monomial of degree at
	// most five on five variables. The literal ranges are still tiny.
	base := number(-1000000)
	for i := 0; i < 5; i++ {
		base = binary("+", base, variable(i))
	}
	e := repeatFactor(base, 5)
	bounds := [][]int64{{2}, {1, 1}, {1, 1, 1}, {1, 1, 1, 1}, {1, 1, 1, 1, 1}}
	compare(t, bounds, e, literal(bounds, e))
}

func TestScaledIdentities(t *testing.T) {
	// Each stored polynomial has degree at most p+1. Comparing at p+2
	// distinct stops checks its full identity, including the chosen scale.
	for degree := 0; degree <= 9; degree++ {
		var w powers
		scale := big.NewInt(powerSums(degree, &w))
		for p := 0; p <= degree; p++ {
			want := new(big.Int)
			for n := 0; n <= p+1; n++ {
				stop := big.NewInt(int64(n))
				got := new(big.Int)
				for j := p; j >= 0; j-- {
					got.Add(got, big.NewInt(w[p][j])).Mul(got, stop)
				}
				if got.Cmp(want) != 0 {
					t.Fatalf("degree %d power %d stop %d got %v want %v", degree, p, n, got, want)
				}
				term := new(big.Int).Exp(stop, big.NewInt(int64(p)), nil)
				want.Add(want, term.Mul(term, scale))
			}
		}
	}
}

func TestHugeIdentities(t *testing.T) {
	const n int64 = 1_000_000_000_000_000
	// Weakly decreasing lists of five entries are multisets of size five.
	weak := [][]int64{{n}, {1, 1}, {1, 0, 1}, {1, 0, 0, 1}, {1, 0, 0, 0, 1}}
	ways := new(big.Int).Binomial(n+4, 5)
	compare(t, weak, number(-7), ways.Mul(ways, big.NewInt(-7)))

	// (x+1) times the eighth falling factorial of x gives 9!*C(x+1,9).
	outer := new(big.Int).Binomial(n+1, 10)
	compare(t, [][]int64{{n}, {1, 1}}, falling(0, 8), outer.Mul(outer, big.NewInt(362880)))

	// Choosing eight entries below y and then y<x picks ten entries in all.
	inner := new(big.Int).Binomial(n, 10)
	compare(t, [][]int64{{n}, {0, 1}}, falling(1, 8), inner.Mul(inner, big.NewInt(40320)))

	// Five independent sums of the first n nonnegative integers.
	box := [][]int64{{n}, {n, 0}, {n, 0, 0}, {n, 0, 0, 0}, {n, 0, 0, 0, 0}}
	term := variable(0)
	for j := 1; j < 5; j++ {
		term = binary("*", term, variable(j))
	}
	term = binary("-", term, number(1000000))
	total := new(big.Int).Exp(new(big.Int).Binomial(n, 2), big.NewInt(5), nil)
	volume := new(big.Int).Exp(big.NewInt(n), big.NewInt(5), nil)
	total.Sub(total, volume.Mul(volume, big.NewInt(1000000)))
	compare(t, box, term, total)

	// For fixed x, m=n+8x. The sum of m+8y over y<m is 5m^2-4m.
	xsum := new(big.Int).Binomial(n, 2)
	squares := new(big.Int).Binomial(n, 3)
	squares.Lsh(squares, 1).Add(squares, xsum)
	mSum := new(big.Int).Mul(big.NewInt(n), big.NewInt(n))
	mSum.Add(mSum, new(big.Int).Lsh(xsum, 3))
	mSquared := new(big.Int).Exp(big.NewInt(n), big.NewInt(3), nil)
	mSquared.Add(mSquared, new(big.Int).Mul(big.NewInt(16*n), xsum))
	mSquared.Add(mSquared, new(big.Int).Lsh(squares, 6))
	want := new(big.Int).Mul(mSquared, big.NewInt(5))
	want.Sub(want, new(big.Int).Lsh(mSum, 2))
	compare(t, [][]int64{{n}, {n, 8}, {n, 8, 8}}, number(1), want)
}

func TestSingletonsCancellationAndOwnership(t *testing.T) {
	const n int64 = 1_000_000_000_000_000
	wide := repeatFactor(number(-1000000), 15)
	initial := new(big.Int).Exp(big.NewInt(-1000000), big.NewInt(15), nil)
	compare(t, [][]int64{{1}}, wide, initial)
	compare(t, [][]int64{{1}, {0, 8}, {n, 8, 8}}, wide, new(big.Int))
	compare(t, [][]int64{{n}, {1, 0}, {0, 0, 8}}, wide, new(big.Int))
	compare(t, [][]int64{{n}}, binary("-", wide, wide), new(big.Int))

	bounds := [][]int64{{1}, {1, 8}, {n, 7, 8}}
	e := binary("+", variable(0), variable(2))
	expected := new(big.Int).Binomial(n, 2)
	first := Solve(bounds, e)
	second := Solve(bounds, e)
	if first == nil || second == nil || first == second || first.Cmp(expected) != 0 {
		t.Fatal("expected independent exact results")
	}
	first.SetInt64(7)
	if second.Cmp(expected) != 0 || bounds[2][2] != 8 || e.R.Index != 2 {
		t.Fatal("mutated input or aliased output")
	}
}
