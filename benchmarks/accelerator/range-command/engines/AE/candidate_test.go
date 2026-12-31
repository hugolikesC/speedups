package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

func number(v int64) *Expr { return &Expr{Op: "int", Value: v} }
func variable(i int) *Expr { return &Expr{Op: "var", Index: i} }
func binary(op string, left, right *Expr) *Expr {
	return &Expr{Op: op, L: left, R: right}
}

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

// Only called on tiny bounds. Use exact arithmetic for the expression
// even on these small boxes, since its constants may multiply together.
func literalTotal(bounds [][]int64, expr *Expr) *big.Int {
	x := make([]int64, len(bounds))
	total := new(big.Int)
	var walk func(int)
	walk = func(i int) {
		if i == len(x) {
			total.Add(total, literalValue(expr, x))
			return
		}
		stop := bounds[i][0]
		for j, weight := range bounds[i][1:] {
			stop += weight * x[j]
		}
		for x[i] = 0; x[i] < stop; x[i]++ {
			walk(i + 1)
		}
	}
	walk(0)
	return total
}

func compareTotal(t *testing.T, bounds [][]int64, expr *Expr, want *big.Int) {
	t.Helper()
	old := make([][]int64, len(bounds))
	for i, row := range bounds {
		old[i] = slices.Clone(row)
	}
	got := Solve(bounds, expr)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("bounds %v got %v, want %v", old, got, want)
	}
	for i := range old {
		if !slices.Equal(bounds[i], old[i]) {
			t.Fatalf("input row %d changed", i)
		}
	}
}

func TestTinyBoxes(t *testing.T) {
	rng := rand.New(rand.NewSource(38167))
	for d := 1; d <= 5; d++ {
		for trial := 0; trial < 64; trial++ {
			bounds := make([][]int64, d)
			for i := range bounds {
				row := make([]int64, i+1)
				bounds[i] = row
				if i == 0 {
					row[0] = int64(rng.Intn(5))
					if trial%4 >= 2 {
						row[0] = 2
					}
					continue
				}
				switch trial % 4 {
				case 0:
					row[0] = int64(1 + rng.Intn(3))
				case 1:
					row[0] = int64(rng.Intn(2))
					row[1+rng.Intn(i)] = 1
				case 2:
					row[0], row[1] = 1, 1
					if i > 1 {
						row[2] = 1
					}
				case 3:
					row[0] = 2
					if i == d-1 {
						row[0], row[1] = 0, 8
						if i > 1 {
							row[i] = 3
						}
					}
				}
			}
			expr := number(int64(rng.Intn(17) - 8))
			degree := rng.Intn(11 - d)
			for j := 0; j < degree; j++ {
				linear := binary("+", variable(rng.Intn(d)), number(int64(rng.Intn(7)-3)))
				expr = binary("-", binary("*", expr, linear), number(int64(rng.Intn(17)-8)))
			}
			compareTotal(t, bounds, expr, literalTotal(bounds, expr))
		}
	}
}

// Independent power sums by telescoping (x+1)^(p+1) - x^(p+1).
func momentsAt(n int64) [10]*big.Int {
	var result [10]*big.Int
	for p := int64(0); p < 10; p++ {
		v := new(big.Int).Exp(big.NewInt(n), big.NewInt(p+1), nil)
		for j := int64(0); j < p; j++ {
			scale := new(big.Int).Binomial(p+1, j)
			v.Sub(v, scale.Mul(scale, result[j]))
		}
		result[p] = v.Quo(v, big.NewInt(p+1))
	}
	return result
}

func monomial(index, degree int) *Expr {
	expr := variable(index)
	for i := 1; i < degree; i++ {
		expr = binary("*", expr, variable(index))
	}
	return expr
}

func TestPowerTableDifferences(t *testing.T) {
	// Each row vanishes at zero. Its first difference has degree at
	// most k, so agreement at k+1 distinct points proves that row.
	table := powers()
	for k, row := range table {
		for j := k + 1; j < len(row); j++ {
			if row[j] != 0 {
				t.Fatalf("excess degree in row %d", k)
			}
		}
		previous := int64(0)
		for x := int64(0); x <= int64(k); x++ {
			// Here b <= 10, so 10 terms bounded by 2520*10^10 fit.
			atNext := int64(0)
			for j := k; j >= 0; j-- {
				atNext = (atNext + int64(row[j])) * (x + 1)
			}
			want := denominator
			for j := 0; j < k; j++ {
				want *= x
			}
			if atNext-previous != want {
				t.Fatalf("power row %d has wrong increment at %d", k, x)
			}
			previous = atNext
		}
	}
}

func TestPowerMoments(t *testing.T) {
	for _, n := range []int64{0, 1, 2, 11, 999_999_999_991, 1_000_000_000_000_000} {
		sums := momentsAt(n)
		for p := 1; p <= 9; p++ {
			compareTotal(t, [][]int64{{n}}, monomial(0, p), sums[p])
		}
		// With j <= i, each inner summand j^8 occurs n-j times.
		triangle := new(big.Int).Mul(big.NewInt(n), sums[8])
		triangle.Sub(triangle, sums[9])
		compareTotal(t, [][]int64{{n}, {1, 1}}, monomial(1, 8), triangle)
		// With the eighth power on the outer index, each term occurs
		// 8*i+n times. The dependent stop can exceed the input offset.
		weighted := new(big.Int).Mul(big.NewInt(8), sums[9])
		weighted.Add(weighted, new(big.Int).Mul(big.NewInt(n), sums[8]))
		compareTotal(t, [][]int64{{n}, {n, 8}}, monomial(0, 8), weighted)
		rectangle := new(big.Int).Mul(big.NewInt(n), sums[8])
		compareTotal(t, [][]int64{{n}, {n, 0}}, monomial(1, 8), rectangle)
	}
}

func TestHugeSimplex(t *testing.T) {
	const n int64 = 1_000_000_000_000_000
	bounds := [][]int64{{n}, {0, 1}, {0, 0, 1}, {0, 0, 0, 1}, {0, 0, 0, 0, 1}}
	// The falling factorial at the innermost index marks five ordered
	// distinct smaller numbers. Choose ten indices, then order the first five.
	falling := variable(4)
	for i := int64(1); i < 5; i++ {
		falling = binary("*", falling, binary("-", variable(4), number(i)))
	}
	want := new(big.Int).Binomial(n, 10)
	want.Mul(want, big.NewInt(-120))
	compareTotal(t, bounds, binary("-", number(0), falling), want)
}

func TestHugeMixedBounds(t *testing.T) {
	const n int64 = 1_000_000_000_000_000
	bounds := [][]int64{{n}, {n, 0}, {n, 0, 0}, {n, 0, 0, 0}, {n, 8, 7, 6, 5}}
	// The average final stop over the outer box is n + 26*(n-1)/2.
	want := new(big.Int).Exp(big.NewInt(n), big.NewInt(4), nil)
	want.Mul(want, big.NewInt(n+13*(n-1)))
	want.Mul(want, big.NewInt(-5))
	compareTotal(t, bounds, number(-5), want)
	compareTotal(t, [][]int64{{1}, {0, 8}, {n, 7, 6}}, number(12), new(big.Int))
	compareTotal(t, [][]int64{{1}, {1, 8}, {n, 7, 6}}, variable(1), new(big.Int))
	one := [][]int64{{1}, {1, 8}, {n, 7, 6}}
	compareTotal(t, one, binary("-", variable(2), number(7)),
		new(big.Int).Sub(momentsAt(n)[1], big.NewInt(7*n)))
}

func TestRepeatedOperandsAndOwnership(t *testing.T) {
	// This shared input expands to 63 nodes and a 193-digit coefficient.
	leaf := number(1_000_000)
	expr := leaf
	for i := 0; i < 5; i++ {
		expr = binary("*", expr, expr)
	}
	bounds := [][]int64{{1_000_000_000_000_000}}
	want := new(big.Int).Exp(big.NewInt(10), big.NewInt(207), nil)
	compareTotal(t, bounds, expr, want)
	a, b := Solve(bounds, expr), Solve(bounds, expr)
	a.SetInt64(1)
	if b.Cmp(want) != 0 || leaf.Value != 1_000_000 {
		t.Fatal("a result shared storage or a leaf was modified")
	}
	v := variable(0)
	compareTotal(t, bounds, binary("-", v, v), new(big.Int))
}
