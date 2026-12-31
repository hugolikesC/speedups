package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func number(v int64) *Expr               { return &Expr{Op: "int", Value: v} }
func variable(i int) *Expr               { return &Expr{Op: "var", Index: i} }
func binary(op string, l, r *Expr) *Expr { return &Expr{Op: op, L: l, R: r} }

func evalPoint(e *Expr, x *[5]int64) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "var":
		return big.NewInt(x[e.Index])
	}
	a, b := evalPoint(e.L, x), evalPoint(e.R, x)
	switch e.Op {
	case "+":
		return a.Add(a, b)
	case "-":
		return a.Sub(a, b)
	case "*":
		return a.Mul(a, b)
	}
	panic("unknown expression")
}

// Only tiny shapes enter this evaluator. The stop check also bounds all
// earlier indices by 63, so even four products with coefficient 8 fit easily.
func enumerateTiny(bounds [][]int64, e *Expr) *big.Int {
	sum := new(big.Int)
	var x [5]int64
	var visit func(int)
	visit = func(i int) {
		if i == len(bounds) {
			sum.Add(sum, evalPoint(e, &x))
			return
		}
		row := bounds[i]
		stop := row[0]
		for j, c := range row[1:] {
			stop += c * x[j]
		}
		if stop > 64 {
			panic("oversized literal check")
		}
		for x[i] = 0; x[i] < stop; x[i]++ {
			visit(i + 1)
		}
	}
	visit(0)
	return sum
}

func checkTiny(t *testing.T, bounds [][]int64, e *Expr) {
	t.Helper()
	want := enumerateTiny(bounds, e)
	got := Solve(bounds, e)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("bounds %v got %v want %v", bounds, got, want)
	}
}

func makeTree(r *rand.Rand, d, degree, depth int) *Expr {
	if depth == 0 || r.Intn(6) == 0 {
		if degree > 0 && r.Intn(4) != 0 {
			return variable(r.Intn(d))
		}
		return number([...]int64{-1000000, -11, -1, 0, 2, 9, 1000000}[r.Intn(7)])
	}
	op := [...]string{"+", "-", "*", "*"}[r.Intn(4)]
	left, right := degree, degree
	if op == "*" {
		left = r.Intn(degree + 1)
		right -= left
	}
	return binary(op, makeTree(r, d, left, depth-1), makeTree(r, d, right, depth-1))
}

func tinyShape(r *rand.Rand, d, trial int) [][]int64 {
	bounds := make([][]int64, d)
	for i := 0; i < d; i++ {
		row := make([]int64, i+1)
		bounds[i] = row
		row[0] = int64(1 + r.Intn(2))
		if i == 0 {
			row[0] = int64(2 + r.Intn(3))
		}
		switch trial % 8 {
		case 0:
			if i == (trial/8)%d {
				row[0] = 0
			}
		case 1:
			row[0] = int64(1 + r.Intn(3))
		case 2:
			if i > 0 {
				row[0], row[i] = 1, 1
			}
		case 3:
			if i > 0 {
				row[0] = int64(r.Intn(2))
				row[1+r.Intn(i)] = 1
			}
		case 4:
			if i == d-1 {
				for j := 1; j <= i; j++ {
					row[j] = int64(r.Intn(9))
				}
			}
		case 5:
			if i > 0 {
				row[1] = 1
			}
		case 6:
			if i == 0 {
				row[0] = 1
			} else {
				row[1] = 8
				if i > 1 {
					row[0], row[i] = 1, 1
				}
			}
		case 7:
			if i > 0 {
				row[0], row[i] = 0, 1
			}
		}
	}
	return bounds
}

func TestGeneratedSums(t *testing.T) {
	r := rand.New(rand.NewSource(813740))
	for d := 1; d <= 5; d++ {
		for trial := 0; trial < 64; trial++ {
			b := tinyShape(r, d, trial)
			checkTiny(t, b, makeTree(r, d, 10-d, 4))
		}
	}
}

func TestEveryPower(t *testing.T) {
	for p := 0; p <= 9; p++ {
		x, y := number(1), number(1)
		for j := 0; j < p; j++ {
			x = binary("*", x, variable(0))
			y = binary("*", y, variable(1))
		}
		for n := int64(0); n <= 13; n++ {
			checkTiny(t, [][]int64{{n}}, x)
		}
		if p <= 8 {
			checkTiny(t, [][]int64{{5}, {1, 8}}, x)
			checkTiny(t, [][]int64{{5}, {1, 8}}, y)
			checkTiny(t, [][]int64{{5}, {0, 7}}, binary("-", x, y))
		}
	}
	a := binary("*", binary("-", variable(0), variable(1)), binary("+", variable(1), number(1)))
	checkTiny(t, [][]int64{{4}, {1, 3}, {0, 2, 1}}, binary("-", a, a))
}

// Check the coefficient of each t^k in F(t+1)-F(t) by binomial expansion.
// The unscaled sums here have magnitude at most 10 * 60 * 252.
func TestRuleDifferences(t *testing.T) {
	for p, row := range powerRules() {
		for k := 0; k < 10; k++ {
			var got, want int64
			for j := k + 1; j <= 10; j++ {
				got += row[j] * new(big.Int).Binomial(int64(j), int64(k)).Int64()
			}
			if k == p {
				want = row[0]
			}
			if got != want {
				t.Fatalf("power %d coefficient %d got %d want %d", p, k, got, want)
			}
		}
	}
}

func falling(i, p int) *Expr {
	e := variable(i)
	for k := 1; k < p; k++ {
		e = binary("*", e, binary("-", variable(i), number(int64(k))))
	}
	return e
}

func constantProduct(depth int) *Expr {
	if depth == 0 {
		return number(1000000)
	}
	return binary("*", constantProduct(depth-1), constantProduct(depth-1))
}

func checkLarge(t *testing.T, b [][]int64, e *Expr, want *big.Int) {
	t.Helper()
	a, other := Solve(b, e), Solve(b, e)
	if a == nil || other == nil || a == other || a.Cmp(want) != 0 || other.Cmp(want) != 0 {
		t.Fatalf("bounds %v got %v and %v want independent %v", b, a, other, want)
	}
	a.Add(a, big.NewInt(1))
	if other.Cmp(want) != 0 {
		t.Fatal("answer mutated another reply")
	}
}

func TestLargeSums(t *testing.T) {
	const n int64 = 1_000_000_000_000_000

	// Falling factorials telescope by the binomial summation identity.
	one := new(big.Int).Binomial(n, 10)
	checkLarge(t, [][]int64{{n}}, falling(0, 9), one.Mul(one, big.NewInt(362880)))
	two := new(big.Int).Binomial(n+1, 10)
	checkLarge(t, [][]int64{{n}, {1, 1}}, falling(1, 8), two.Mul(two, big.NewInt(40320)))
	chain := [][]int64{{n}, {1, 1}, {1, 0, 1}, {1, 0, 0, 1}, {1, 0, 0, 0, 1}}
	five := new(big.Int).Binomial(n+4, 10)
	checkLarge(t, chain, falling(4, 5), five.Mul(five, big.NewInt(120)))

	// Summing (x-y)(n+7x+8y) on a square cancels the symmetric part.
	square := new(big.Int).Mul(big.NewInt(n), big.NewInt(n))
	diff := new(big.Int).Sub(big.NewInt(1), square)
	diff.Mul(diff, square).Quo(diff, big.NewInt(12))
	checkLarge(t, [][]int64{{n}, {n, 0}, {n, 7, 8}}, binary("-", variable(0), variable(1)), diff)

	// Group the sixteen prefixes by the number of ones among four indices.
	dense := [][]int64{{2}, {2, 0}, {2, 0, 0}, {2, 0, 0, 0}, {n, 8, 8, 8, 8}}
	sum := new(big.Int)
	for k := int64(0); k <= 4; k++ {
		ways := new(big.Int).Binomial(4, k)
		sum.Add(sum, ways.Mul(ways, new(big.Int).Binomial(n+8*k, 6)))
	}
	checkLarge(t, dense, falling(4, 5), sum.Mul(sum, big.NewInt(120)))

	rectangle := [][]int64{{n}, {n, 0}, {n, 0, 0}, {n, 0, 0, 0}, {n, 0, 0, 0, 0}}
	volume := new(big.Int).Exp(big.NewInt(n), big.NewInt(5), nil)
	constant := new(big.Int).Exp(big.NewInt(1000000), big.NewInt(32), nil)
	checkLarge(t, rectangle, constantProduct(5), volume.Mul(volume, constant))
	checkLarge(t, [][]int64{{1}, {n, 8}, {0, 8, 0}}, number(-17), new(big.Int))
}
