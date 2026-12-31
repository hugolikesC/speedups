package engine

import (
	"math/big"
	"testing"
)

func num(v int64) *Expr                  { return &Expr{Op: "int", Value: v} }
func variable(i int) *Expr               { return &Expr{Op: "var", Index: i} }
func opExpr(op string, a, b *Expr) *Expr { return &Expr{Op: op, L: a, R: b} }
func power(base *Expr, k int) *Expr {
	p := num(1)
	for i := 0; i < k; i++ {
		p = opExpr("*", p, base)
	}
	return p
}

// Evaluate the supplied tree literally at each tuple. Only small cases
// reach this routine, with every stop at most 28.
func atPoint(e *Expr, x []int64) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "var":
		return big.NewInt(x[e.Index])
	}
	a, b := atPoint(e.L, x), atPoint(e.R, x)
	switch e.Op {
	case "+":
		return a.Add(a, b)
	case "-":
		return a.Sub(a, b)
	default:
		return a.Mul(a, b)
	}
}

func literal(bounds [][]int64, expr *Expr) *big.Int {
	x := make([]int64, len(bounds))
	total := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(bounds) {
			total.Add(total, atPoint(expr, x))
			return
		}
		stop := bounds[i][0]
		for j, c := range bounds[i][1:] {
			stop += c * x[j]
		}
		for x[i] = 0; x[i] < stop; x[i]++ {
			visit(i + 1)
		}
	}
	visit(0)
	return total
}

func smallRows(d, form int) [][]int64 {
	rows := make([][]int64, d)
	for i := range rows {
		row := make([]int64, i+1)
		row[0] = 2
		switch form {
		case 0:
			row[0] = int64(2 + i%2)
		case 1:
			if i == 0 {
				row[0] = 0
			}
		case 2:
			if i == d-1 {
				row[0] = 0
			}
		case 3:
			if i == 0 {
				row[0] = 4
			} else {
				row[0], row[i] = 1, 1
			}
		case 4:
			if i == 0 {
				row[0] = 3
			} else {
				row[0], row[1] = 0, 1
				if i > 1 {
					row[2] = 2
				}
			}
		case 5:
			if i == d-1 {
				row[0] = 1
				for j := 1; j <= i; j++ {
					row[j] = int64(9 - j)
				}
			}
		case 6:
			if i == 0 {
				row[0] = int64(d + 2)
			} else {
				row[0], row[i] = 0, 1
			}
		case 7:
			if i == 1 {
				row[0], row[1] = 0, 1
			}
			if i > 1 {
				row[0], row[2] = 1, 7
			}
		}
		rows[i] = row
	}
	if d == 1 {
		rows[0][0] = int64(form)
	}
	return rows
}

func verify(t *testing.T, rows [][]int64, expr *Expr, expected *big.Int) {
	t.Helper()
	got := Solve(rows, expr)
	if got == nil || got.Cmp(expected) != 0 {
		t.Fatalf("bounds %v, top %s, got %v, want %v", rows, expr.Op, got, expected)
	}
}

func TestSmallTotals(t *testing.T) {
	checked := 0
	for d := 1; d <= 5; d++ {
		x, y, z := variable(0), variable(d-1), variable(d/2)
		shift := opExpr("-", y, num(2))
		mixed := opExpr("+", opExpr("+", x, y), num(3))
		expressions := []*Expr{
			num(-1000000), y, opExpr("-", num(4), y),
			opExpr("*", opExpr("-", x, y), opExpr("-", num(7), z)),
			opExpr("-", mixed, mixed),
			opExpr("+", opExpr("*", shift, z), opExpr("-", x, num(-3))),
			power(shift, 10-d), power(mixed, 10-d),
		}
		for form := 0; form < 8; form++ {
			rows := smallRows(d, form)
			for _, expr := range expressions {
				verify(t, rows, expr, literal(rows, expr))
				checked++
			}
		}
	}
	if checked != 320 {
		t.Fatal(checked)
	}
}

func TestDependentExtremes(t *testing.T) {
	two := [][]int64{{6}, {3, 4}}
	for _, i := range []int{0, 1} {
		expr := power(variable(i), 8)
		verify(t, two, expr, literal(two, expr))
	}
	// A deep chain of strict bounds still has positive inner indices.
	descending := [][]int64{{8}, {0, 1}, {0, 0, 1}, {0, 0, 0, 1}, {0, 0, 0, 0, 1}}
	expr := opExpr("+", variable(4), num(1))
	verify(t, descending, expr, literal(descending, expr))
	// An inner range can have width zero or one. Its index is always
	// zero when present, but the multiplicity must survive elimination.
	one := [][]int64{{2}, {0, 1}, {1, 3, 8}}
	verify(t, one, num(1), big.NewInt(4))
	verify(t, one, variable(1), new(big.Int))

	// Dense signed powers make many distinct products land on the same key.
	dense := [][]int64{{3}, {1, 2}, {0, 1, 1}, {0, 1, 1, 1}}
	diff := opExpr("-", opExpr("+", variable(0), variable(1)), opExpr("+", variable(2), variable(3)))
	sixth := power(diff, 6)
	verify(t, dense, sixth, literal(dense, sixth))
}

func TestPowerSumDifferences(t *testing.T) {
	// Ten consecutive differences determine each polynomial of degree at
	// most nine. Verify the zero origin and every difference independently.
	for k := 0; k <= 9; k++ {
		expr := power(variable(0), k)
		previous := Solve([][]int64{{0}}, expr)
		if previous.Sign() != 0 {
			t.Fatal("nonzero empty sum")
		}
		for x := int64(0); x < 10; x++ {
			next := Solve([][]int64{{x + 1}}, expr)
			got := new(big.Int).Sub(next, previous)
			want := atPoint(expr, []int64{x})
			if got.Cmp(want) != 0 {
				t.Fatalf("power %d at %d, got %v, want %v", k, x, got, want)
			}
			previous = next
		}
	}
}

// Telescope (x+1)^(p+1) - x^(p+1), isolating the largest moment each time.
func moment(n int64, exponent int) *big.Int {
	sums := make([]*big.Int, exponent+1)
	powerN := big.NewInt(1)
	for k := 0; k <= exponent; k++ {
		powerN.Mul(powerN, big.NewInt(n))
		v := new(big.Int).Set(powerN)
		for j := 0; j < k; j++ {
			choose := new(big.Int).Binomial(int64(k+1), int64(j))
			v.Sub(v, choose.Mul(choose, sums[j]))
		}
		sums[k] = v.Quo(v, big.NewInt(int64(k+1)))
	}
	return sums[exponent]
}

// Evaluate a polynomial given its forward differences at zero.
func newton(diffs []*big.Int, n int64) *big.Int {
	result := new(big.Int)
	for i, value := range diffs {
		term := new(big.Int).Binomial(n, int64(i))
		result.Add(result, term.Mul(term, value))
	}
	return result
}

// With every multiplier eight, the next offset after choosing x is b+8x.
// Each summation increases degree by one. Only the first d+1 small widths
// are needed to recover the new count polynomial by finite differences.
func denseCount(n int64, d int) *big.Int {
	diffs := []*big.Int{big.NewInt(1)}
	for level := 1; level <= d; level++ {
		values := make([]*big.Int, level+1)
		for i := range values {
			values[i] = new(big.Int)
			for x := 0; x < i; x++ {
				values[i].Add(values[i], newton(diffs, int64(i+8*x)))
			}
		}
		for order := 1; order <= level; order++ {
			for i := level; i >= order; i-- {
				values[i].Sub(values[i], values[i-1])
			}
		}
		diffs = values
	}
	return newton(diffs, n)
}

func TestHugeTotals(t *testing.T) {
	const n int64 = 1000000000000000
	ninth := moment(n, 9)
	verify(t, [][]int64{{n}}, power(variable(0), 9), ninth)
	triangle := [][]int64{{n}, {0, 1}}
	verify(t, triangle, power(variable(0), 8), ninth)
	other := new(big.Int).Mul(moment(n, 8), big.NewInt(n-1))
	other.Sub(other, ninth)
	verify(t, triangle, power(variable(1), 8), other)

	descending := [][]int64{{n}, {0, 1}, {0, 0, 1}, {0, 0, 0, 1}, {0, 0, 0, 0, 1}}
	subsets := new(big.Int).Binomial(n, 5)
	verify(t, descending, num(-3), subsets.Mul(subsets, big.NewInt(-3)))

	dense := [][]int64{{n}, {n, 8}, {n, 8, 8}, {n, 8, 8, 8}, {n, 8, 8, 8, 8}}
	verify(t, dense, num(1), denseCount(n, 5))

	box := [][]int64{{n}, {n, 0}, {n, 0, 0}, {n, 0, 0, 0}, {n, 0, 0, 0, 0}}
	expected := big.NewInt(1)
	for i := 0; i < 5; i++ {
		expected.Mul(expected, big.NewInt(n))
	}
	for i := 0; i < 21; i++ {
		expected.Mul(expected, big.NewInt(-1000000))
	}
	verify(t, box, power(num(-1000000), 21), expected)
}

func TestFreshInteger(t *testing.T) {
	rows := [][]int64{{5}, {1, 2}}
	shared := opExpr("-", variable(1), num(3))
	expr := opExpr("*", shared, shared)
	want := literal(rows, expr)
	first := Solve(rows, expr)
	if first.Cmp(want) != 0 {
		t.Fatal(first, want)
	}
	first.SetInt64(-1)
	second := Solve(rows, expr)
	if first == second || second.Cmp(want) != 0 || first.Int64() != -1 {
		t.Fatal("result aliases another call")
	}
	if rows[1][1] != 2 || shared.R.Value != 3 || expr.L != shared || expr.R != shared {
		t.Fatal("input changed")
	}
}
