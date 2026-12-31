package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

func lit(v int64) *Expr                  { return &Expr{Op: "int", Value: v} }
func variable(i int) *Expr               { return &Expr{Op: "var", Index: i} }
func binary(op string, l, r *Expr) *Expr { return &Expr{Op: op, L: l, R: r} }

func raised(e *Expr, degree int) *Expr {
	result := e
	for i := 1; i < degree; i++ {
		result = binary("*", result, e)
	}
	return result
}

// This oracle evaluates a literal expression separately at every point.
func point(e *Expr, values []int64) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "var":
		return big.NewInt(values[e.Index])
	}
	l, r := point(e.L, values), point(e.R, values)
	switch e.Op {
	case "+":
		return l.Add(l, r)
	case "-":
		return l.Sub(l, r)
	case "*":
		return l.Mul(l, r)
	}
	panic("unexpected expression")
}

func literalSum(bounds [][]int64, e *Expr) *big.Int {
	values := make([]int64, len(bounds))
	sum := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(values) {
			sum.Add(sum, point(e, values))
			return
		}
		row := bounds[i]
		end := row[0]
		for j, k := range row[1:] {
			end += k * values[j]
		}
		for x := int64(0); x < end; x++ {
			values[i] = x
			visit(i + 1)
		}
	}
	visit(0)
	return sum
}

func expectSum(t *testing.T, bounds [][]int64, e *Expr, expected *big.Int) {
	t.Helper()
	got := Solve(bounds, e)
	if got == nil || got.Cmp(expected) != 0 {
		t.Fatalf("bounds %v gave %v, want %v", bounds, got, expected)
	}
}

func TestSmallNestedSums(t *testing.T) {
	rng := rand.New(rand.NewSource(616123))
	for d := 1; d <= 5; d++ {
		for trial := 0; trial < 64; trial++ {
			bounds := make([][]int64, d)
			for i := range bounds {
				row := make([]int64, i+1)
				row[0] = int64(rng.Intn(3))
				if trial%5 == 0 {
					row[0] = 2 // rectangular
				} else if i > 0 {
					row[1+rng.Intn(i)] = 1
					if i == d-1 && i >= 2 && trial%3 == 0 {
						row[1+rng.Intn(i)]++
					}
				}
				bounds[i] = row
			}
			// A product of signed linear factors, then a subtraction.
			e := lit(int64(rng.Intn(11) - 5))
			factors := 1 + rng.Intn(10-d)
			for j := 0; j < factors; j++ {
				a := variable(rng.Intn(d))
				b := lit(int64(rng.Intn(19) - 9))
				if rng.Intn(4) == 0 {
					b = variable(rng.Intn(d))
				}
				op := "+"
				if rng.Intn(2) == 0 {
					op = "-"
				}
				e = binary("*", e, binary(op, a, b))
			}
			e = binary("-", e, binary("*", lit(int64(rng.Intn(17)-8)), variable(d-1)))
			expectSum(t, bounds, e, literalSum(bounds, e))
		}
	}
}

func TestEmptyFixedAndDependent(t *testing.T) {
	for _, b := range [][][]int64{
		{{0}}, {{1}}, {{1}, {0, 8}}, {{1}, {1, 5}, {0, 8, 7}},
		{{1}, {3, 8}, {1, 5, 2}}, {{3}, {0, 1}, {1, 1, 1}},
		{{2}, {0, 8}, {1, 3, 2}}, {{3}, {1, 2}, {2, 1, 0}, {1, 1, 2, 1}},
	} {
		e := binary("-", binary("*", lit(-9), variable(len(b)-1)), lit(17))
		expectSum(t, b, e, literalSum(b, e))
	}
	for _, b := range [][][]int64{{{6}, {1, 1}}, {{7}, {2, 8}}, {{3}, {2, 0}}} {
		for _, i := range []int{0, 1} {
			e := raised(variable(i), 8)
			expectSum(t, b, e, literalSum(b, e))
		}
	}
	for n := int64(0); n <= 12; n++ {
		b := [][]int64{{n}}
		e := raised(variable(0), 9)
		expectSum(t, b, e, literalSum(b, e))
	}
	dense := [][]int64{{2}, {1, 1}, {0, 1, 1}, {1, 1, 1, 1}, {0, 1, 1, 1, 1}}
	gap := binary("-", variable(4), variable(0))
	cube := raised(binary("-", variable(2), variable(1)), 3)
	mixed := binary("*", binary("*", gap, variable(3)), cube)
	expectSum(t, dense, mixed, literalSum(dense, mixed))
	expectSum(t, dense, raised(variable(4), 5), literalSum(dense, raised(variable(4), 5)))
}

// Telescoping (x+1)^(p+1) - x^(p+1) gives consecutive ordinary
// power sums without converting to falling factorials.
func firstTenSums(n int64) [10]*big.Int {
	var sums [10]*big.Int
	for p := range sums {
		m := int64(p + 1)
		r := new(big.Int).Exp(big.NewInt(n), big.NewInt(m), nil)
		for k := 0; k < p; k++ {
			coefficient := new(big.Int).Binomial(m, int64(k))
			r.Sub(r, coefficient.Mul(coefficient, sums[k]))
		}
		sums[p] = r.Quo(r, big.NewInt(m))
	}
	return sums
}

func TestHugeIdentities(t *testing.T) {
	const n int64 = 1_000_000_000_000_000
	i, j := variable(0), variable(1)
	difference := binary("-", i, j)

	// For j < i, the sum of the positive gaps is C(n+1,3).
	expectSum(t, [][]int64{{n}, {0, 1}}, difference, new(big.Int).Binomial(n+1, 3))

	// For j <= i, switching summation order gives each j a weight n-j.
	sums := firstTenSums(n)
	eighth := raised(j, 8)
	weighted := new(big.Int).Mul(big.NewInt(n), sums[8])
	weighted.Sub(weighted, sums[9])
	expectSum(t, [][]int64{{n}, {1, 1}}, eighth, weighted)
	// The same bounds give each outer eighth power a weight i+1.
	expectSum(t, [][]int64{{n}, {1, 1}}, raised(i, 8), new(big.Int).Add(sums[8], sums[9]))

	// Swapping i and j leaves half the sum of all squared gaps.
	square := new(big.Int).Mul(big.NewInt(n), big.NewInt(n))
	variance := new(big.Int).Sub(square, big.NewInt(1))
	variance.Mul(variance, square)
	variance.Quo(variance, big.NewInt(12))
	expectSum(t, [][]int64{{n}, {n, 0}, {n, 8, 7}}, difference, variance)

	// Reflection pairs weakly decreasing tuples with complementary sums.
	weak := [][]int64{{n}, {1, 1}, {1, 0, 1}, {1, 0, 0, 1}, {1, 0, 0, 0, 1}}
	total := i
	for k := 1; k < 5; k++ {
		total = binary("+", total, variable(k))
	}
	reflected := new(big.Int).Binomial(n+4, 5)
	reflected.Mul(reflected, big.NewInt(5*(n-1)))
	reflected.Quo(reflected, big.NewInt(2))
	expectSum(t, weak, total, reflected)

	// Fix the smallest index x. The other four admit C(n-x+3,4)
	// choices. Weight the ordinary moments x^5 through x^9 by the
	// four consecutive factors and divide by 4! at the end.
	var moments [5]*big.Int
	copy(moments[:], sums[5:])
	for offset := 0; offset < 4; offset++ {
		for k := 0; k < 4-offset; k++ {
			tmp := new(big.Int).Mul(big.NewInt(n+int64(offset)), moments[k])
			moments[k] = tmp.Sub(tmp, moments[k+1])
		}
	}
	minimum := new(big.Int).Quo(moments[0], big.NewInt(24))
	expectSum(t, weak, raised(variable(4), 5), minimum)

	// The difference telescopes even when large intermediate terms cancel.
	telescoping := binary("-", raised(binary("+", i, lit(1)), 9), raised(i, 9))
	expectSum(t, [][]int64{{n}}, telescoping, new(big.Int).Exp(big.NewInt(n), big.NewInt(9), nil))

	// A balanced tree with 32 constant leaves and one negative sign.
	a, b := lit(-1000000), lit(1000000)
	for k := 0; k < 5; k++ {
		a, b = binary("*", a, b), binary("*", b, b)
	}
	rectangle := [][]int64{{n}, {n, 0}, {n, 0, 0}, {n, 0, 0, 0}, {n, 0, 0, 0, 0}}
	volume := new(big.Int).Exp(big.NewInt(n), big.NewInt(5), nil)
	coefficient := new(big.Int).Exp(big.NewInt(1000000), big.NewInt(32), nil)
	expectSum(t, rectangle, a, volume.Mul(volume, coefficient.Neg(coefficient)))
}

func TestIndependentAnswers(t *testing.T) {
	b := [][]int64{{5}, {1, 2}}
	x := variable(0)
	e := binary("*", binary("-", x, lit(2)), binary("+", x, lit(2)))
	want := literalSum(b, e)
	first := Solve(b, e)
	second := Solve(b, e)
	if first == nil || second == nil || first == second || first.Cmp(want) != 0 {
		t.Fatal("missing or shared result")
	}
	first.SetInt64(987654)
	if second.Cmp(want) != 0 || !slices.Equal(b[0], []int64{5}) || !slices.Equal(b[1], []int64{1, 2}) ||
		x.Op != "var" || x.Index != 0 || e.L.L != x || e.R.L != x {
		t.Fatal("changed inputs or aliased answer")
	}
	zero := binary("-", e, e)
	expectSum(t, b, zero, big.NewInt(0))
}
