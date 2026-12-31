package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func crLiteral(x int64) *Expr              { return &Expr{Op: "int", Value: x} }
func crColumn(i, j int) *Expr              { return &Expr{Op: "col", Table: i, Field: j} }
func crBinary(op string, a, b *Expr) *Expr { return &Expr{Op: op, L: a, R: b} }

// The oracle works on physical rows and evaluates the input tree directly.
func crAccept(x int64, op string, y int64) bool {
	switch op {
	case "==":
		return x == y
	case "!=":
		return x != y
	case "<":
		return x < y
	case "<=":
		return x <= y
	case ">":
		return x > y
	case ">=":
		return x >= y
	case "*":
		return true
	}
	panic("unknown comparison")
}

func crEval(e *Expr, tuple []Row) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "col":
		return big.NewInt(tuple[e.Table][e.Field])
	}
	a, b := crEval(e.L, tuple), crEval(e.R, tuple)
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

func crBrute(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	tuple := make([]Row, len(tables))
	answer := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(tables) {
			answer.Add(answer, crEval(expr, tuple))
			return
		}
		for _, row := range tables[i] {
			if i > 0 {
				e := edges[i-1]
				if !crAccept(tuple[e.Parent][e.Left], e.Op, row[e.Right]) {
					continue
				}
			}
			tuple[i] = row
			visit(i + 1)
		}
	}
	visit(0)
	return answer
}

func crCompare(t *testing.T, id int, tables [][]Row, edges []Edge, expr *Expr) {
	t.Helper()
	want := crBrute(tables, edges, expr)
	got, ok := Try(tables, edges, expr)
	if want.IsInt64() {
		if !ok || got != want.Int64() {
			t.Fatalf("case %d got (%d,%t), want (%s,true) on %v and %v", id, got, ok, want, tables, edges)
		}
	} else if ok || got != 0 {
		t.Fatalf("case %d got (%d,%t), expected decline for %s", id, got, ok, want)
	}
}

func crRandomExpr(r *rand.Rand, n, depth int) *Expr {
	if depth == 0 || r.Intn(5) == 0 {
		if r.Intn(4) == 0 {
			return crLiteral(int64(r.Intn(7) - 3))
		}
		return crColumn(r.Intn(n), r.Intn(4))
	}
	op := []string{"+", "-", "*"}[r.Intn(3)]
	return crBinary(op, crRandomExpr(r, n, depth-1), crRandomExpr(r, n, depth-1))
}

func TestCRSmallTrees(t *testing.T) {
	r := rand.New(rand.NewSource(38751))
	ops := []string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for trial := 0; trial < 560; trial++ {
		n := 1 + r.Intn(8)
		tables := make([][]Row, n)
		edges := make([]Edge, n-1)
		for i := range tables {
			rows := make([]Row, 1+r.Intn(3))
			for j := range rows {
				for f := range rows[j] {
					rows[j][f] = int64(r.Intn(7) - 3)
				}
			}
			if len(rows) > 1 && (trial+i)%3 == 0 {
				rows[1] = rows[0]
			}
			tables[i] = rows
			if i != 0 {
				p := r.Intn(i)
				switch trial % 4 {
				case 0:
					p = 0
				case 1:
					p = i - 1
				}
				edges[i-1] = Edge{Parent: p, Left: r.Intn(4), Op: ops[(trial+i)%7], Right: r.Intn(4)}
			}
		}
		if trial%23 == 0 {
			tables[r.Intn(n)] = nil
		}
		expr := crRandomExpr(r, n, 3)
		switch trial % 5 {
		case 0:
			expr = crLiteral(-2)
		case 1:
			expr = crBinary("*", expr, crBinary("*", crColumn(n-1, 0), crColumn(n-1, 0)))
		case 2:
			a := crBinary("*", crColumn(0, 2), crColumn(n-1, 1))
			b := crBinary("*", crColumn(n-1, 1), crColumn(0, 2))
			expr = crBinary("+", crBinary("-", a, b), expr)
		}
		crCompare(t, trial, tables, edges, expr)
	}
}

func TestCRThresholdsAndDuplicates(t *testing.T) {
	tables := [][]Row{
		{{1, 2}, {-2, 3}, {0, -4}, {1, 2}},
		{{3, 0, 1}, {-1, 0, 2}, {4, 0, -3}, {2, 0, 0}, {3, 0, 1}, {-2, 0, -2}},
	}
	expr := crBinary("*", crBinary("-", crColumn(0, 1), crColumn(1, 0)),
		crBinary("+", crColumn(1, 0), crColumn(1, 2)))
	for i, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
		edges := []Edge{{Parent: 0, Left: 0, Op: op, Right: 2}}
		crCompare(t, i, tables, edges, expr)
		crCompare(t, i, tables, edges, crLiteral(1))
		crCompare(t, i, [][]Row{tables[0][:1], tables[1]}, edges, expr)
	}
}

func TestCRLargeFanout(t *testing.T) {
	// All eight tables contribute multiplicity even though the formula
	// reads only two of them. Seven independent choices follow each root.
	for _, n := range []int{128, 256} {
		tables := make([][]Row, 8)
		edges := make([]Edge, 7)
		for i := range tables {
			tables[i] = make([]Row, n)
			for j := range tables[i] {
				tables[i][j] = Row{9, -2, 1}
			}
			if i != 0 {
				op := "=="
				if i%2 == 0 {
					op = "*"
				}
				edges[i-1] = Edge{Parent: 0, Op: op}
			}
		}
		expr := crBinary("-", crColumn(1, 1), crColumn(6, 2))
		got, ok := Try(tables, edges, expr)
		if n == 128 {
			if !ok || got != -3*(int64(1)<<56) {
				t.Fatalf("wrong sum for 2^56 matches, got (%d,%t)", got, ok)
			}
		} else if ok || got != 0 {
			t.Fatalf("expected decline for -3 times 2^64, got (%d,%t)", got, ok)
		}
		cancel := crBinary("-", crColumn(1, 0), crColumn(0, 0))
		if got, ok = Try(tables, edges, cancel); !ok || got != 0 {
			t.Fatalf("equal join columns did not cancel, got (%d,%t)", got, ok)
		}
	}
}

func crMinimum() *Expr {
	e := crLiteral(-32768)
	for i := 0; i < 3; i++ {
		e = crBinary("*", e, crLiteral(65536))
	}
	return e
}

func TestCRSignedEndpoints(t *testing.T) {
	one := [][]Row{{{1}}}
	maximum := crBinary("-", crLiteral(-1), crMinimum())
	for i, e := range []*Expr{
		crMinimum(),
		maximum,
		crBinary("-", crMinimum(), crMinimum()),
		crBinary("-", crLiteral(0), crMinimum()),
		crBinary("*", crMinimum(), crLiteral(-1)),
		crBinary("*", crLiteral(-1), crMinimum()),
		crBinary("*", crMinimum(), crLiteral(0)),
		crBinary("-", crMinimum(), crLiteral(1)),
		crBinary("+", maximum, crLiteral(1)),
	} {
		crCompare(t, i, one, nil, e)
	}
	crCompare(t, 10, [][]Row{{{-1}}}, nil, crBinary("*", crMinimum(), crColumn(0, 0)))
}

func TestCRPrefixesAndComplements(t *testing.T) {
	// Individual weights fit in int64. A prefix or complement can exceed it.
	x := func() *Expr { return crColumn(1, 1) }
	e := crBinary("*", crBinary("*", x(), x()), crBinary("*", x(), crColumn(1, 2)))
	rows := []Row{{1, 1000000, -8}, {2, 1000000, 8}, {3, 1000000, 8}}
	crCompare(t, 1, [][]Row{{{1}, {3}}, rows}, []Edge{{Op: "!="}}, e)
	crCompare(t, 2, [][]Row{{{2}, {3}}, rows[1:]}, []Edge{{Op: ">="}}, e)
	crCompare(t, 3, [][]Row{{{2}, {3}}, rows[1:]}, []Edge{{Op: "<="}}, e)
	crCompare(t, 4, [][]Row{{{3}}, rows[1:]}, []Edge{{Op: "!="}}, e)
	crCompare(t, 5, [][]Row{{{2}}, rows[1:]}, []Edge{{Op: ">="}}, e)

	// Total and excluded bucket can both be the signed minimum.
	power := crColumn(1, 1)
	for j := 1; j < 21; j++ {
		power = crBinary("*", power, crColumn(1, 1))
	}
	crCompare(t, 6, [][]Row{{{1}, {2}}, {{1, -8}, {2, 0}}}, []Edge{{Op: "!="}}, power)
	// An out-of-range power on an unmatchable row is irrelevant.
	crCompare(t, 7, [][]Row{{{2}}, {{1, 1000000}, {2, -1}}}, []Edge{{Op: "=="}}, power)
}

func TestCRExpressionLimits(t *testing.T) {
	// All 48 leaves refer to one equality class. A balanced tree keeps
	// the expression within the depth limit while using exactly 95 nodes.
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	for i := range tables {
		tables[i] = []Row{{0, 0, 0, -2}}
		if i > 0 {
			edges[i-1] = Edge{Parent: i - 1, Left: 3, Op: "==", Right: 3}
		}
	}
	var product func(int, int) *Expr
	product = func(start, n int) *Expr {
		if n == 1 {
			return crColumn(start%8, 3)
		}
		return crBinary("*", product(start, n/2), product(start+n/2, n-n/2))
	}
	crCompare(t, 1, tables, edges, product(0, 48))

	// Six independent differences expand to exactly 64 distinct products.
	var e *Expr
	for i := 0; i < 6; i++ {
		tables[i] = []Row{{1, -1}, {2, 1}}
		diff := crBinary("-", crColumn(i, 0), crColumn(i, 1))
		if i == 0 {
			e = diff
		} else {
			edges[i-1] = Edge{Parent: i - 1, Op: "*"}
			e = crBinary("*", e, diff)
		}
	}
	crCompare(t, 2, tables[:6], edges[:5], e)
}

func TestCRCheckedOperations(t *testing.T) {
	values := []int64{
		-1 << 63, -1<<63 + 1, -1 << 62, -1 << 32, -1<<31 - 1, -1 << 31, -2, -1, 0,
		1, 2, 1<<31 - 1, 1 << 31, 1 << 32, 1 << 62, 1<<63 - 2, 1<<63 - 1,
	}
	for _, x := range values {
		for _, y := range values {
			for _, op := range []string{"+", "-", "*"} {
				var got int64
				var ok bool
				want, b := big.NewInt(x), big.NewInt(y)
				switch op {
				case "+":
					got, ok = checkedAdd(x, y)
					want.Add(want, b)
				case "-":
					got, ok = checkedSub(x, y)
					want.Sub(want, b)
				case "*":
					got, ok = checkedMul(x, y)
					want.Mul(want, b)
				}
				if ok != want.IsInt64() || (ok && got != want.Int64()) || (!ok && got != 0) {
					t.Fatalf("%d %s %d gave (%d,%t), exact value %s", x, op, y, got, ok, want)
				}
			}
		}
	}
}
