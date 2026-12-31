package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func number(n int64) *Expr { return &Expr{Op: "int", Value: n} }
func index(i int) *Expr    { return &Expr{Op: "var", Index: i} }
func binary(op string, a, b *Expr) *Expr {
	return &Expr{Op: op, L: a, R: b}
}

// The oracle reads the original tree for each actual point and never
// constructs polynomials or power sums.
func literalValue(e *Expr, x []int64) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "var":
		return big.NewInt(x[e.Index])
	}
	a, b := literalValue(e.L, x), literalValue(e.R, x)
	switch e.Op {
	case "+":
		return a.Add(a, b)
	case "-":
		return a.Sub(a, b)
	default:
		return a.Mul(a, b)
	}
}

func literalSum(rows [][]int64, e *Expr) *big.Int {
	x := make([]int64, len(rows))
	total := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(x) {
			total.Add(total, literalValue(e, x))
			return
		}
		stop := rows[i][0]
		for j, a := range rows[i][1:] {
			stop += a * x[j]
		}
		for x[i] = 0; x[i] < stop; x[i]++ {
			visit(i + 1)
		}
	}
	visit(0)
	return total
}

func requireTotal(t *testing.T, bounds [][]int64, e *Expr, want *big.Int) {
	t.Helper()
	got := Solve(bounds, e)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("bounds %v got %v want %v", bounds, got, want)
	}
}

// These families bound enumeration by a few hundred points, even at d=5.
func smallRows(d, trial int, rng *rand.Rand) [][]int64 {
	rows := make([][]int64, d)
	for i := range rows {
		row := make([]int64, i+1)
		rows[i] = row
		row[0] = 2
		switch trial % 8 {
		case 0:
			row[0] = int64(1 + rng.Intn(3))
		case 1:
			if i == d/2 {
				row[0] = 0
			}
		case 2:
			if i > 0 {
				row[0], row[i] = 1, 1
			}
		case 3:
			if i > 0 {
				row[0], row[1] = int64(rng.Intn(2)), 2
			}
		case 4:
			if i == 1 {
				row[0], row[1] = 1, 1
			} else if i >= 2 {
				row[0], row[1], row[2] = int64(rng.Intn(3)), 1, 1
			}
		case 5:
			if i > 0 {
				row[i] = 1
			}
		case 6:
			if i > 0 && i == d-1 {
				row[1] = 8
			}
		case 7:
			row[0] = 1
			if i > 0 {
				row[i] = 8
			}
		}
	}
	return rows
}

func TestSmallSums(t *testing.T) {
	rng := rand.New(rand.NewSource(6119))
	for d := 1; d <= 5; d++ {
		for trial := 0; trial < 64; trial++ {
			rows := smallRows(d, trial, rng)
			degree := 1 + rng.Intn(10-d)
			// At most 9 linear factors with 5 nodes each, a leading
			// constant, 9 product nodes and a final signed constant.
			e := number(int64(1 - 2*(trial%2)))
			for j := 0; j < degree; j++ {
				a := int64(rng.Intn(9) - 4)
				b := int64(rng.Intn(15) - 7)
				factor := binary("+", binary("*", number(a), index(rng.Intn(d))), number(b))
				e = binary("*", e, factor)
			}
			e = binary("-", e, number(int64(rng.Intn(19)-9)))
			requireTotal(t, rows, e, literalSum(rows, e))
		}
	}
}

func TestPowerRows(t *testing.T) {
	// Check the undivided identity at 12 arguments for each polynomial
	// of degree at most ten, independently of integer quotient rounding.
	table := rules()
	for p, row := range table {
		expected := new(big.Int)
		for n := int64(0); n <= 11; n++ {
			b := big.NewInt(n)
			value := new(big.Int)
			for k := 1; k <= p+1; k++ {
				term := new(big.Int).Exp(b, big.NewInt(int64(k)), nil)
				value.Add(value, term.Mul(term, big.NewInt(int64(row[k]))))
			}
			scaled := new(big.Int).Mul(expected, big.NewInt(int64(row[0])))
			if value.Cmp(scaled) != 0 {
				t.Fatalf("power %d at %d got %v want %v", p, n, value, scaled)
			}
			expected.Add(expected, new(big.Int).Exp(b, big.NewInt(int64(p)), nil))
		}
	}
}

func TestDependentPowers(t *testing.T) {
	for variable := 0; variable < 2; variable++ {
		e := index(variable)
		for j := 1; j < 8; j++ {
			e = binary("*", e, index(variable))
		}
		for _, row := range [][]int64{{0, 1}, {1, 1}, {0, 8}, {1, 8}, {3, 2}} {
			bounds := [][]int64{{6}, row}
			requireTotal(t, bounds, e, literalSum(bounds, e))
		}
	}
	// The third stop uses both preceding indices. The last uses all four.
	bounds := [][]int64{{2}, {2}, {0, 1, 1}, {1, 1, 0, 1}, {2, 1, 1, 1, 1}}
	e := binary("*", binary("-", index(1), index(3)), index(4))
	requireTotal(t, bounds, e, literalSum(bounds, e))
}

func fallingEight(variable int) *Expr {
	e := index(variable)
	for i := int64(1); i <= 7; i++ {
		e = binary("*", e, binary("-", index(variable), number(i)))
	}
	return e
}

func TestLargeSums(t *testing.T) {
	const n int64 = 1_000_000_000_000_000
	choose := func(x, y int64) *big.Int { return new(big.Int).Binomial(x, y) }
	requireTotal(t, [][]int64{{n}}, index(0), choose(n, 2))

	// Weakly decreasing 5-tuples choose a multiset of five elements.
	nested := [][]int64{{n}, {1, 1}, {1, 0, 1}, {1, 0, 0, 1}, {1, 0, 0, 0, 1}}
	requireTotal(t, nested, number(1), choose(n+4, 5))

	// Each falling product equals 8! times a binomial coefficient.
	// Sum over 0 <= j <= i < n using the hockey-stick identity.
	pair := [][]int64{{n}, {1, 1}}
	requireTotal(t, pair, fallingEight(0), new(big.Int).Mul(big.NewInt(362880), choose(n+1, 10)))
	requireTotal(t, pair, fallingEight(1), new(big.Int).Mul(big.NewInt(40320), choose(n+1, 10)))

	// Sum k over k < n+i+j. Expand C(n+i+j,2) by choosing the two
	// objects from one group or from two different groups.
	b := big.NewInt(n)
	a := choose(n, 2)
	want := new(big.Int).Mul(new(big.Int).Mul(b, b), a)
	want.Mul(want, big.NewInt(3))
	want.Add(want, new(big.Int).Mul(big.NewInt(2*n), choose(n, 3)))
	want.Add(want, new(big.Int).Mul(a, a))
	requireTotal(t, [][]int64{{n}, {n, 0}, {n, 1, 1}}, index(2), want)

	// A balanced tree of 32 constant leaves over a five-dimensional box.
	var product func(int, bool) *Expr
	product = func(level int, negative bool) *Expr {
		if level == 0 {
			if negative {
				return number(-1_000_000)
			}
			return number(1_000_000)
		}
		return binary("*", product(level-1, negative), product(level-1, false))
	}
	box := [][]int64{{n}, {n, 0}, {n, 0, 0}, {n, 0, 0, 0}, {n, 0, 0, 0, 0}}
	magnitude := new(big.Int).Exp(big.NewInt(10), big.NewInt(267), nil)
	requireTotal(t, box, product(5, true), magnitude.Neg(magnitude))

	// A zero stop after propagating two consecutive singleton loops.
	requireTotal(t, [][]int64{{1}, {1, 8}, {0, 3, 4}, {n, 0, 0, 0}}, number(-99), new(big.Int))
}

func TestFreshAnswersAndCancellation(t *testing.T) {
	rows := [][]int64{{7}, {1, 1}}
	e := binary("-", binary("*", index(0), index(1)), binary("*", index(1), index(0)))
	a := Solve(rows, e)
	b := Solve(rows, e)
	if a == nil || b == nil || a.Sign() != 0 || b.Sign() != 0 || a == b {
		t.Fatal("expected independent exact zeros")
	}
	a.SetInt64(99)
	requireTotal(t, rows, e, new(big.Int))
	if b.Sign() != 0 || rows[1][1] != 1 || e.Op != "-" {
		t.Fatal("shared answer or modified input")
	}
	e = binary("-", number(-3), index(1))
	want := literalSum(rows, e)
	a, b = Solve(rows, e), Solve(rows, e)
	if a == nil || b == nil || a == b || a.Cmp(want) != 0 {
		t.Fatal("expected a fresh negative answer")
	}
	a.SetInt64(42)
	if b.Cmp(want) != 0 {
		t.Fatal("shared coefficient storage between calls")
	}
}
