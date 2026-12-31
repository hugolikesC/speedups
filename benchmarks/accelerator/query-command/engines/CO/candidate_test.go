package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func coLitTest(v int64) *Expr                  { return &Expr{Op: "int", Value: v} }
func coColTest(i, f int) *Expr                 { return &Expr{Op: "col", Table: i, Field: f} }
func coBinaryTest(op string, a, b *Expr) *Expr { return &Expr{Op: op, L: a, R: b} }

func coAcceptTest(a int64, op string, b int64) bool {
	switch op {
	case "==":
		return a == b
	case "!=":
		return a != b
	case "<":
		return a < b
	case "<=":
		return a <= b
	case ">":
		return a > b
	case ">=":
		return a >= b
	case "*":
		return true
	}
	panic("invalid test operator")
}

func coValueTest(e *Expr, chosen []Row) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "col":
		return big.NewInt(chosen[e.Table][e.Field])
	}
	a, b := coValueTest(e.L, chosen), coValueTest(e.R, chosen)
	switch e.Op {
	case "+":
		return a.Add(a, b)
	case "-":
		return a.Sub(a, b)
	case "*":
		return a.Mul(a, b)
	}
	panic("invalid test expression")
}

// Enumerate physical rows and evaluate the original tree only at a full match.
func coBruteTest(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	total := new(big.Int)
	chosen := make([]Row, len(tables))
	var walk func(int)
	walk = func(i int) {
		if i == len(tables) {
			total.Add(total, coValueTest(expr, chosen))
			return
		}
		for _, r := range tables[i] {
			if i > 0 {
				edge := edges[i-1]
				if !coAcceptTest(chosen[edge.Parent][edge.Left], edge.Op, r[edge.Right]) {
					continue
				}
			}
			chosen[i] = r
			walk(i + 1)
		}
	}
	walk(0)
	return total
}

func coCheckTest(t *testing.T, tables [][]Row, edges []Edge, e *Expr) {
	t.Helper()
	want := coBruteTest(tables, edges, e)
	got, ok := Try(tables, edges, e)
	if !ok || want.Cmp(big.NewInt(got)) != 0 {
		t.Fatalf("got (%d, %v), expected %s for tables %v and edges %v", got, ok, want, tables, edges)
	}
}

func coFormulaTest(r *rand.Rand, n, depth int) *Expr {
	if depth == 0 || r.Intn(6) == 0 {
		if r.Intn(3) == 0 {
			return coLitTest(int64(r.Intn(7) - 3))
		}
		return coColTest(r.Intn(n), r.Intn(4))
	}
	op := []string{"+", "-", "*"}[r.Intn(3)]
	return coBinaryTest(op, coFormulaTest(r, n, depth-1), coFormulaTest(r, n, depth-1))
}

func TestCORandom(t *testing.T) {
	r := rand.New(rand.NewSource(93251))
	ops := []string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for trial := 0; trial < 420; trial++ {
		n := 1 + r.Intn(6)
		tables := make([][]Row, n)
		edges := make([]Edge, n-1)
		for i := range tables {
			tables[i] = make([]Row, 1+r.Intn(3))
			for k := range tables[i] {
				for f := range tables[i][k] {
					tables[i][k][f] = int64(r.Intn(5) - 2)
				}
				if k > 0 && r.Intn(4) == 0 {
					tables[i][k] = tables[i][k-1]
				}
			}
			if i > 0 {
				edges[i-1] = Edge{Parent: r.Intn(i), Left: r.Intn(4), Op: ops[(trial+i)%len(ops)], Right: r.Intn(4)}
			}
		}
		if trial%23 == 0 {
			tables[r.Intn(n)] = nil
		}
		expr := coFormulaTest(r, n, 3)
		if trial%5 == 0 {
			owner := r.Intn(n)
			square := coBinaryTest("*", coColTest(owner, 0), coColTest(owner, 0))
			expr = coBinaryTest("-", expr, square)
		}
		coCheckTest(t, tables, edges, expr)
	}
}

func TestCOOverlappingBranches(t *testing.T) {
	tables := [][]Row{
		{{-2, 4}, {0, -1}, {1, 3}, {1, 3}, {2, -7}},
		{{-2, -2}, {0, 1}, {1, 2}, {1, -3}, {3, -1}},
		{{2, -1}, {2, -1}, {1, 2}, {-1, 4}},
		{{-2, 2}, {1, 3}, {1, -3}, {2, 5}},
		{{5}, {6}},
	}
	edges := []Edge{
		{Parent: 0, Op: "<="},
		{Parent: 0, Op: ">="},
		{Parent: 1, Left: 1, Op: "=="},
		{Parent: 3, Op: "*"},
	}
	a := coBinaryTest("*", coColTest(0, 1), coColTest(1, 1))
	b := coBinaryTest("-", coColTest(2, 1), coColTest(3, 1))
	expr := coBinaryTest("+", coBinaryTest("*", a, b), coColTest(0, 0))
	for _, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
		edges[0].Op = op
		coCheckTest(t, tables, edges, expr)
		coCheckTest(t, tables, edges, coLitTest(-1))
	}
	// Six pairs yield the full 64 terms, with repeated fields.
	full := coLitTest(1)
	for j := 0; j < 6; j++ {
		pair := coBinaryTest("+", coColTest(j%4, 1), coColTest((j+1)%4, 0))
		full = coBinaryTest("*", full, pair)
	}
	coCheckTest(t, tables, edges, full)
}

func coFourthTest(table, field int) *Expr {
	square := func() *Expr { return coBinaryTest("*", coColTest(table, field), coColTest(table, field)) }
	return coBinaryTest("*", square(), square())
}

func TestCOEliminatedRows(t *testing.T) {
	tables := [][]Row{
		{{0}, {1}, {2}},
		{{0, 2}, {1, 1000000}, {2, -3}, {4, 1000000}},
		{{0}, {2}, {2}},
	}
	edges := []Edge{{Parent: 0, Op: "=="}, {Parent: 0, Op: "=="}}
	coCheckTest(t, tables, edges, coFourthTest(1, 1))
	tables[2] = []Row{{3}}
	coCheckTest(t, tables, edges, coFourthTest(1, 1))
	tables[2] = nil
	coCheckTest(t, tables, edges, coLitTest(1))

	large := [][]Row{{{1000000}}}
	coCheckTest(t, large, nil, coBinaryTest("-", coFourthTest(0, 0), coFourthTest(0, 0)))
	if v, ok := Try(large, nil, coFourthTest(0, 0)); ok || v != 0 {
		t.Fatal("accepted overflowing fourth power")
	}
}

func TestCOComplement(t *testing.T) {
	// Each group holds 2^62. Their total overflows but each exclusion fits.
	rows := [][]Row{{{1, 1}, {2, -1}}, {{1, 65536, 32768}, {2, 65536, 32768}}}
	edge := []Edge{{Parent: 0, Op: "!="}}
	x := coBinaryTest("*", coColTest(1, 1), coColTest(1, 2))
	y := coBinaryTest("*", coColTest(1, 1), coColTest(1, 2))
	coCheckTest(t, rows, edge, coBinaryTest("*", coColTest(0, 1), coBinaryTest("*", x, y)))
	// Total fits but subtracting the first negative group does not.
	if coExcept([]int64{0, -1 << 62, 1 << 62, 1 << 62}) {
		t.Fatal("accepted overflowing exclusion")
	}
}

func TestCOAnalyticProduct(t *testing.T) {
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	for i := range tables {
		tables[i] = make([]Row, 256)
		for j := range tables[i] {
			tables[i][j] = Row{-1, 3}
		}
		if i > 0 {
			edges[i-1] = Edge{Parent: 0, Left: 1, Op: "==", Right: 1}
		}
	}
	// There are 128 * 256^7 matches. A negative root contributes MinInt64.
	tables[0] = tables[0][:128]
	for _, expr := range []*Expr{coColTest(0, 0), coLitTest(-1)} {
		if got, ok := Try(tables, edges, expr); !ok || got != -1<<63 {
			t.Fatalf("signed minimum gave (%d, %v)", got, ok)
		}
	}
	for _, expr := range []*Expr{coLitTest(1), coBinaryTest("-", coLitTest(0), coColTest(0, 0))} {
		if v, ok := Try(tables, edges, expr); ok || v != 0 {
			t.Fatal("accepted positive 2^63")
		}
	}
	tables[0] = tables[0][:256]
	if v, ok := Try(tables, edges, coLitTest(1)); ok || v != 0 {
		t.Fatal("accepted positive 2^64")
	}
}

func TestCOCheckedOperations(t *testing.T) {
	values := []int64{-1 << 63, -1<<63 + 1, -1 << 32, -3037000500, -1, 0, 1, 2, 1 << 31, 3037000499, 3037000500, 1<<63 - 1}
	for _, a := range values {
		for _, b := range values {
			x, y := big.NewInt(a), big.NewInt(b)
			expected := []*big.Int{new(big.Int).Add(x, y), new(big.Int).Sub(x, y), new(big.Int).Mul(x, y)}
			for i, fn := range []func(int64, int64) (int64, bool){coAdd, coSub, coMul} {
				got, ok := fn(a, b)
				if ok != expected[i].IsInt64() || (ok && got != expected[i].Int64()) {
					t.Fatalf("operation %d on %d and %d gave (%d, %v), expected %s", i, a, b, got, ok, expected[i])
				}
			}
		}
	}
}
