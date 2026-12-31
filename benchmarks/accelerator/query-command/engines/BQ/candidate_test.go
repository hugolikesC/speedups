package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func bqInt(x int64) *Expr               { return &Expr{Op: "int", Value: x} }
func bqCol(i, j int) *Expr              { return &Expr{Op: "col", Table: i, Field: j} }
func bqBin(op string, l, r *Expr) *Expr { return &Expr{Op: op, L: l, R: r} }

func bqPower(x *Expr, count int) *Expr {
	if count == 1 {
		return x
	}
	return bqBin("*", bqPower(x, count/2), bqPower(x, count-count/2))
}

func bqTestMatch(e Edge, parent, child Row) bool {
	a, b := parent[e.Left], child[e.Right]
	switch e.Op {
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
	panic("invalid test filter")
}

func bqTestValue(e *Expr, rows []Row) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "col":
		return big.NewInt(rows[e.Table][e.Field])
	}
	l, r := bqTestValue(e.L, rows), bqTestValue(e.R, rows)
	switch e.Op {
	case "+":
		return l.Add(l, r)
	case "-":
		return l.Sub(l, r)
	case "*":
		return l.Mul(l, r)
	}
	panic("invalid test expression")
}

// Enumerate physical rows only in the small tests.
func bqOracle(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	tuple := make([]Row, len(tables))
	result := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(tables) {
			result.Add(result, bqTestValue(expr, tuple))
			return
		}
		for _, row := range tables[i] {
			if i > 0 {
				e := edges[i-1]
				if !bqTestMatch(e, tuple[e.Parent], row) {
					continue
				}
			}
			tuple[i] = row
			visit(i + 1)
		}
	}
	visit(0)
	return result
}

func bqCheck(t *testing.T, tables [][]Row, edges []Edge, expr *Expr) {
	t.Helper()
	expected := bqOracle(tables, edges, expr)
	got, ok := Try(tables, edges, expr)
	if ok != expected.IsInt64() || (ok && got != expected.Int64()) || (!ok && got != 0) {
		t.Fatalf("got (%d, %t), want %s with tables %v and edges %v", got, ok, expected.String(), tables, edges)
	}
}

func bqTinyFormula(r *rand.Rand, n, depth int) *Expr {
	if depth == 0 || r.Intn(4) == 0 {
		if r.Intn(4) == 0 {
			return bqInt(int64(r.Intn(7) - 3))
		}
		return bqCol(r.Intn(n), r.Intn(4))
	}
	op := []string{"+", "-", "*"}[r.Intn(3)]
	return bqBin(op, bqTinyFormula(r, n, depth-1), bqTinyFormula(r, n, depth-1))
}

func TestBQSmallTrees(t *testing.T) {
	r := rand.New(rand.NewSource(157631))
	ops := []string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for trial := 0; trial < 448; trial++ {
		n := 1 + r.Intn(5)
		tables := make([][]Row, n)
		edges := make([]Edge, n-1)
		for i := range tables {
			rows := make([]Row, 1+r.Intn(3))
			for j := range rows {
				for k := range rows[j] {
					rows[j][k] = int64(r.Intn(7) - 3)
				}
			}
			if trial%3 == 0 && len(rows) > 1 {
				rows[len(rows)-1] = rows[0]
			}
			tables[i] = rows
			if i > 0 {
				p := r.Intn(i)
				if trial%5 == 0 {
					p = 0
				} else if trial%5 == 1 {
					p = i - 1
				}
				edges[i-1] = Edge{Parent: p, Left: r.Intn(4), Op: ops[(trial+i)%len(ops)], Right: r.Intn(4)}
			}
		}
		if trial%17 == 0 {
			tables[r.Intn(n)] = nil
		}
		x, y, z := bqCol(0, 3), bqCol(n-1, 0), bqCol(r.Intn(n), r.Intn(4))
		var expr *Expr
		switch trial % 8 {
		case 0:
			expr = bqInt(1)
		case 1:
			expr = bqBin("*", bqBin("+", x, y), bqBin("-", z, x))
		case 2:
			expr = bqBin("-", bqBin("*", x, y), bqBin("*", y, x))
		case 3:
			expr = bqBin("+", bqPower(y, 3), bqBin("*", bqInt(-3), x))
		default:
			expr = bqTinyFormula(r, n, 3)
		}
		bqCheck(t, tables, edges, expr)
	}
}

func TestBQOrderedAndDuplicateKeys(t *testing.T) {
	tables := [][]Row{
		{{1, 0, 0, -8}, {-3, 0, 0, -2}, {1, 0, 0, 0}, {-2, 0, 0, 0}, {3, 0, 0, 2}, {1, 0, 0, 9}},
		{{-3, 4}, {-2, 1}, {0, -4}, {0, -4}, {1, 3}, {2, 2}, {5, -2}, {7, 6}},
	}
	difference := bqBin("-", bqCol(0, 0), bqCol(1, 1))
	// Preserve the ordering but widen the gaps to force sparse lookups.
	for _, factor := range []int64{1, 100003} {
		parent := append([]Row(nil), tables[0]...)
		child := append([]Row(nil), tables[1]...)
		for i := range parent {
			parent[i][3] *= factor
		}
		for i := range child {
			child[i][0] *= factor
		}
		for _, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
			edges := []Edge{{Parent: 0, Left: 3, Op: op, Right: 0}}
			data := [][]Row{parent, child}
			bqCheck(t, data, edges, bqInt(1))
			bqCheck(t, data, edges, bqPower(difference, 2))
			bqCheck(t, data, edges, bqBin("*", bqCol(1, 0), bqCol(1, 1)))
			bqCheck(t, [][]Row{parent[2:4], child}, edges, difference)
		}
		for i, row := range tables[0] {
			row[3] *= factor
			if parent[i] != row {
				t.Fatal("parent row changed")
			}
		}
		for i, row := range tables[1] {
			row[0] *= factor
			if child[i] != row {
				t.Fatal("child row changed")
			}
		}
	}
	// Separate siblings can each match, yet share no admissible parent.
	empty := [][]Row{{{0, 0}, {1, 1}}, {{0}}, {{1}}}
	bqCheck(t, empty, []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}, {Parent: 0, Left: 1, Op: "==", Right: 0}}, bqInt(88))
	bqCheck(t, empty, []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}, {Parent: 0, Left: 1, Op: "==", Right: 0}}, bqPower(bqInt(1000000), 4))
}

func TestBQSharedMoments(t *testing.T) {
	tables := make([][]Row, 7)
	edges := make([]Edge, 6)
	for i := range tables {
		tables[i] = []Row{{-1, 2, -2, 3}, {1, 1, 3, -2}}
		if i > 0 {
			edges[i-1] = Edge{Parent: (i - 1) / 2, Left: 0, Op: "<=", Right: 0}
		}
	}
	// Six choices distribute into 64 distinct products.
	expr := bqBin("+", bqCol(1, 1), bqCol(1, 2))
	for i := 2; i <= 6; i++ {
		expr = bqBin("*", expr, bqBin("+", bqCol(i, 1), bqCol(i, 2)))
	}
	bqCheck(t, tables, edges, expr)
	edges[1].Op = "*"
	edges[4].Op = "!="
	bqCheck(t, tables, edges, expr)
	bqCheck(t, [][]Row{{{-1}}}, nil, bqPower(bqCol(0, 0), 48))
	bqCheck(t, [][]Row{{{1000000, 0}}}, nil, bqBin("*", bqPower(bqCol(0, 0), 47), bqCol(0, 1)))
}

func TestBQHugeFanout(t *testing.T) {
	// Every physical row matches every other row. The count is known
	// from the table widths, so no Cartesian oracle is used here.
	for _, width := range []int{128, 256} {
		tables := make([][]Row, 8)
		edges := make([]Edge, 7)
		for i := range tables {
			tables[i] = make([]Row, width)
			if i > 0 {
				edges[i-1] = Edge{Parent: (i - 1) / 2, Left: 0, Op: "==", Right: 3}
			}
		}
		count := new(big.Int).Exp(big.NewInt(int64(width)), big.NewInt(8), nil)
		for _, factor := range []int64{1, -128, 128, 0} {
			want := new(big.Int).Mul(count, big.NewInt(factor))
			got, ok := Try(tables, edges, bqInt(factor))
			if ok != want.IsInt64() || (ok && got != want.Int64()) || (!ok && got != 0) {
				t.Fatalf("width %d factor %d got (%d, %t) want %s", width, factor, got, ok, want.String())
			}
		}
	}
}

func TestBQSignedLimits(t *testing.T) {
	minimum := bqBin("*", bqPower(bqInt(32768), 4), bqInt(-8))
	one := [][]Row{{{0}}}
	bqCheck(t, one, nil, minimum)
	bqCheck(t, one, nil, bqBin("-", bqInt(0), minimum))
	bqCheck(t, one, nil, bqBin("*", minimum, bqInt(-1)))
	bqCheck(t, one, nil, bqBin("-", minimum, minimum))
	bqCheck(t, one, nil, bqBin("+", minimum, bqInt(-1)))
	huge := bqPower(bqInt(1000000), 4)
	bqCheck(t, one, nil, bqBin("*", huge, bqInt(0)))
	bqCheck(t, one, nil, bqBin("-", huge, huge))

	// The combined child sum exceeds int64, but the two distinct
	// complements fit and cancel after applying parent signs.
	tables := [][]Row{{{0, 1}, {1, -1}}, {{0, 32768, 6}, {1, 32768, 6}}}
	cost := bqBin("*", bqPower(bqCol(1, 1), 4), bqCol(1, 2))
	bqCheck(t, tables, []Edge{{Parent: 0, Left: 0, Op: "!=", Right: 0}}, bqBin("*", bqCol(0, 1), cost))
	bqCheck(t, tables, []Edge{{Parent: 0, Left: 0, Op: ">=", Right: 0}}, cost)
	bqCheck(t, [][]Row{{{0}}, {{0, 32768, 6}, {0, 32768, 6}}}, []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}}, cost)
}

func TestBQArithmetic(t *testing.T) {
	numbers := []int64{-1 << 63, -1<<63 + 1, -1 << 32, -1 << 31, -3, -1, 0, 1, 3, 1<<31 - 1, 1 << 32, 1<<63 - 1}
	for _, x := range numbers {
		for _, y := range numbers {
			a, b := big.NewInt(x), big.NewInt(y)
			expected := []*big.Int{new(big.Int).Add(a, b), new(big.Int).Sub(a, b), new(big.Int).Mul(a, b)}
			for i, fn := range []func(int64, int64) (int64, bool){bqAdd, bqSub, bqMul} {
				got, ok := fn(x, y)
				if ok != expected[i].IsInt64() || (ok && got != expected[i].Int64()) {
					t.Fatalf("operation %d operands %d %d got (%d, %t) want %s", i, x, y, got, ok, expected[i].String())
				}
			}
		}
	}
}
