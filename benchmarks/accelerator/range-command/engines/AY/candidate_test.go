package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func ayLiteral(v int64) *Expr              { return &Expr{Op: "int", Value: v} }
func ayVariable(i int) *Expr               { return &Expr{Op: "var", Index: i} }
func ayBinary(op string, l, r *Expr) *Expr { return &Expr{Op: op, L: l, R: r} }

// Balanced products keep the depth small and deliberately share subtrees.
func ayPower(e *Expr, n int) *Expr {
	if n == 0 {
		return ayLiteral(1)
	}
	if n == 1 {
		return e
	}
	left := ayPower(e, n/2)
	if n%2 == 0 {
		return ayBinary("*", left, left)
	}
	return ayBinary("*", left, ayPower(e, n-n/2))
}

func ayEvalPoint(e *Expr, x *[5]int64) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "var":
		return big.NewInt(x[e.Index])
	}
	l, r := ayEvalPoint(e.L, x), ayEvalPoint(e.R, x)
	switch e.Op {
	case "+":
		return l.Add(l, r)
	case "-":
		return l.Sub(l, r)
	default:
		return l.Mul(l, r)
	}
}

// The literal oracle is used only for small cases. The explicit cap
// keeps all stop computations below 128 + 4*8*128.
func ayEnumerate(bounds [][]int64, e *Expr) *big.Int {
	var x [5]int64
	result := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(bounds) {
			result.Add(result, ayEvalPoint(e, &x))
			return
		}
		row := bounds[i]
		stop := row[0]
		if stop > 128 {
			panic("large offset in literal check")
		}
		for j, c := range row[1:] {
			stop += c * x[j]
		}
		if stop > 128 {
			panic("large stop in literal check")
		}
		for v := int64(0); v < stop; v++ {
			x[i] = v
			visit(i + 1)
		}
	}
	visit(0)
	return result
}

func ayVerify(t *testing.T, bounds [][]int64, e *Expr, want *big.Int) {
	t.Helper()
	got := Solve(bounds, e)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("bounds %v, got %v, want %v", bounds, got, want)
	}
}

func aySampleTree(r *rand.Rand, d, depth, degree int) *Expr {
	if depth == 0 || r.Intn(5) == 0 {
		if degree > 0 && r.Intn(3) != 0 {
			return ayVariable(r.Intn(d))
		}
		return ayLiteral(int64(r.Intn(2000001) - 1000000))
	}
	op := [...]string{"+", "-", "*"}[r.Intn(3)]
	left, right := degree, degree
	if op == "*" {
		left = r.Intn(degree + 1)
		right = degree - left
	}
	return ayBinary(op, aySampleTree(r, d, depth-1, left), aySampleTree(r, d, depth-1, right))
}

func TestLiteral(t *testing.T) {
	r := rand.New(rand.NewSource(681))
	for d := 1; d <= 5; d++ {
		for trial := 0; trial < 64; trial++ {
			rows := make([][]int64, d)
			for i := 0; i < d; i++ {
				row := make([]int64, i+1)
				rows[i] = row
				row[0] = int64(1 + r.Intn(2))
				if i == 0 {
					continue
				}
				switch trial % 5 {
				case 1:
					row[0] = int64(r.Intn(3))
					row[i] = 1
				case 2:
					row[0] = int64(r.Intn(2))
					for j := 1; j <= i; j++ {
						row[j] = int64(r.Intn(2))
					}
				case 3:
					row[0] = 1
					for j := 1; j <= i; j++ {
						row[j] = 1
					}
				case 4:
					if i == d-1 {
						row[0] = 0
						for j := 1; j <= i; j++ {
							row[j] = int64(r.Intn(9))
						}
					}
				}
			}
			e := aySampleTree(r, d, 5, 10-d)
			ayVerify(t, rows, e, ayEnumerate(rows, e))
		}
	}
}

func TestPowersAndEdges(t *testing.T) {
	x, y := ayVariable(0), ayVariable(1)
	for n := int64(0); n <= 12; n++ {
		for p := 0; p <= 9; p++ {
			rows := [][]int64{{n}}
			e := ayPower(x, p)
			ayVerify(t, rows, e, ayEnumerate(rows, e))
		}
		rows := [][]int64{{n}, {0, 1}}
		for _, e := range []*Expr{ayPower(x, 8), ayPower(y, 8), ayLiteral(0), ayBinary("-", x, y)} {
			ayVerify(t, rows, e, ayEnumerate(rows, e))
		}
	}

	// A full degree-five expansion exercises shifts across machine words.
	base := ayLiteral(-2)
	for i := 0; i < 5; i++ {
		base = ayBinary("+", base, ayVariable(i))
	}
	rows := [][]int64{{2}, {0, 2}, {1, 1, 1}, {1, 2, 0, 1}, {0, 2, 1, 0, 1}}
	e := ayPower(base, 5)
	ayVerify(t, rows, e, ayEnumerate(rows, e))
	ayVerify(t, rows, ayBinary("-", base, base), new(big.Int))
	ayVerify(t, [][]int64{{1}, {0, 8}}, ayLiteral(5), new(big.Int))
	ayVerify(t, [][]int64{{4}, {2, 1}, {0, 0, 0}}, ayLiteral(-3), new(big.Int))
}

func TestHugeTotals(t *testing.T) {
	const n int64 = 1_000_000_000_000_000
	N := big.NewInt(n)
	x, y := ayVariable(0), ayVariable(1)

	// Successive differences telescope, including the first term.
	delta := ayBinary("-", ayPower(ayBinary("+", x, ayLiteral(1)), 9), ayPower(x, 9))
	ayVerify(t, [][]int64{{n}}, delta, new(big.Int).Exp(N, big.NewInt(9), nil))

	// The inner loop supplies x choices. Together with the eight
	// remaining factors the cost is 9! times binomial(x,9).
	falling := ayBinary("-", x, ayLiteral(1))
	for i := int64(2); i <= 8; i++ {
		falling = ayBinary("*", falling, ayBinary("-", x, ayLiteral(i)))
	}
	want := new(big.Int).Binomial(n, 10)
	want.Mul(want, big.NewInt(362880))
	ayVerify(t, [][]int64{{n}, {0, 1}}, falling, want)

	// Every strictly decreasing chain corresponds to a five-element subset.
	chain := [][]int64{{n}, {0, 1}, {0, 0, 1}, {0, 0, 0, 1}, {0, 0, 0, 0, 1}}
	want.Binomial(n, 5)
	want.Mul(want, big.NewInt(-11))
	ayVerify(t, chain, ayLiteral(-11), want)

	// Choosing five distinct predecessors of the smallest chain member
	// gives ten ordered positions with the lower five freely permuted.
	last := ayVariable(4)
	lowerFive := last
	for i := int64(1); i <= 4; i++ {
		lowerFive = ayBinary("*", lowerFive, ayBinary("-", last, ayLiteral(i)))
	}
	want.Binomial(n, 10)
	want.Mul(want, big.NewInt(120))
	ayVerify(t, chain, lowerFive, want)

	// The sum of the inner indices at i is i*(2*i+1).
	want.Mul(N, big.NewInt(n-1))
	want.Mul(want, big.NewInt(4*n+1))
	want.Quo(want, big.NewInt(6))
	ayVerify(t, [][]int64{{n}, {1, 2}}, y, want)

	// On the square each earlier index has mean (n-1)/2.
	want.Mul(N, N)
	want.Mul(want, big.NewInt(13*n+1))
	want.Quo(want, big.NewInt(2))
	ayVerify(t, [][]int64{{n}, {n, 0}, {7, 8, 5}}, ayLiteral(1), want)

	// All 63 expression nodes are needed for this constant product.
	rectangle := [][]int64{{n}, {n, 0}, {n, 0, 0}, {n, 0, 0, 0}, {n, 0, 0, 0, 0}}
	huge := ayPower(ayLiteral(-1000000), 32)
	want.Exp(N, big.NewInt(5), nil)
	want.Mul(want, new(big.Int).Exp(big.NewInt(10), big.NewInt(192), nil))
	ayVerify(t, rectangle, huge, want)
}

func TestIndependentResults(t *testing.T) {
	rows := [][]int64{{4}, {1, 2}}
	v := ayBinary("-", ayVariable(1), ayLiteral(7))
	e := ayBinary("*", v, v)
	want := ayEnumerate(rows, e)
	first := Solve(rows, e)
	second := Solve(rows, e)
	first.SetInt64(-1)
	if first == second || second.Cmp(want) != 0 {
		t.Fatal("results share storage or an input changed")
	}
	ayVerify(t, rows, e, want)
}
