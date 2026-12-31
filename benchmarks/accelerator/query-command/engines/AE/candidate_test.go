package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func testLiteral(x int64) *Expr              { return &Expr{Op: "int", Value: x} }
func testColumn(t, f int) *Expr              { return &Expr{Op: "col", Table: t, Field: f} }
func testBinary(op string, l, r *Expr) *Expr { return &Expr{Op: op, L: l, R: r} }

func testProduct(xs []*Expr) *Expr {
	if len(xs) == 1 {
		return xs[0]
	}
	m := len(xs) / 2
	return testBinary("*", testProduct(xs[:m]), testProduct(xs[m:]))
}

func testPower(x *Expr, n int) *Expr {
	xs := make([]*Expr, n)
	for i := range xs {
		xs[i] = x
	}
	return testProduct(xs)
}

func literalValue(e *Expr, chosen []Row) *big.Int {
	switch e.Op {
	case "col":
		return big.NewInt(chosen[e.Table][e.Field])
	case "int":
		return big.NewInt(e.Value)
	}
	a, b := literalValue(e.L, chosen), literalValue(e.R, chosen)
	switch e.Op {
	case "+":
		return a.Add(a, b)
	case "-":
		return a.Sub(a, b)
	case "*":
		return a.Mul(a, b)
	}
	panic("bad arithmetic")
}

func literalMatch(x int64, op string, y int64) bool {
	switch op {
	case "*":
		return true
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
	}
	panic("bad comparison")
}

func literalSum(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	limit := 1
	for _, rows := range tables {
		limit *= len(rows)
		if limit > 4096 {
			panic("oracle size limit")
		}
	}
	result := new(big.Int)
	chosen := make([]Row, len(tables))
	var visit func(int)
	visit = func(i int) {
		if i == len(tables) {
			result.Add(result, literalValue(expr, chosen))
			return
		}
		for _, r := range tables[i] {
			if i > 0 {
				e := edges[i-1]
				if !literalMatch(chosen[e.Parent][e.Left], e.Op, r[e.Right]) {
					continue
				}
			}
			chosen[i] = r
			visit(i + 1)
		}
	}
	visit(0)
	return result
}

func checkExact(t *testing.T, id int, tables [][]Row, edges []Edge, expr *Expr) {
	t.Helper()
	expected := literalSum(tables, edges, expr)
	got := Solve(tables, edges, expr)
	if got == nil || got.Cmp(expected) != 0 {
		t.Fatalf("case %d got %v, expected %v", id, got, expected)
	}
}

func signedRow(r *rand.Rand) (v Row) {
	for j := range v {
		v[j] = int64(r.Intn(9) - 4)
	}
	return v
}

func testFormula(r *rand.Rand, n, leaves int) *Expr {
	if leaves == 1 {
		if r.Intn(5) == 0 {
			return testLiteral(int64(r.Intn(11) - 5))
		}
		return testColumn(r.Intn(n), r.Intn(4))
	}
	split := 1 + r.Intn(leaves-1)
	ops := [...]string{"+", "-", "*", "*"}
	return testBinary(ops[r.Intn(len(ops))], testFormula(r, n, split), testFormula(r, n, leaves-split))
}

func TestSmallSignedTrees(t *testing.T) {
	r := rand.New(rand.NewSource(4219))
	ops := [...]string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for trial := 0; trial < 512; trial++ {
		n := 1 + r.Intn(8)
		tables := make([][]Row, n)
		edges := make([]Edge, n-1)
		productSize := 1
		for i := range tables {
			first := signedRow(r)
			if i > 0 {
				e := Edge{Parent: r.Intn(i), Left: r.Intn(4), Op: ops[(trial+i)%len(ops)], Right: r.Intn(4)}
				edges[i-1] = e
				// Keep at least one witness on most trials.
				if trial%3 != 0 && e.Op != "*" {
					x := tables[e.Parent][0][e.Left]
					switch e.Op {
					case "<", "!=":
						x++
					case ">":
						x--
					}
					first[e.Right] = x
				}
			}
			count := 1 + r.Intn(3)
			if productSize*count > 1024 {
				count = 1
			}
			productSize *= count
			tables[i] = make([]Row, count)
			tables[i][0] = first
			for j := 1; j < count; j++ {
				if r.Intn(3) == 0 {
					tables[i][j] = first
				} else {
					tables[i][j] = signedRow(r)
				}
			}
		}
		for _, rows := range tables {
			r.Shuffle(len(rows), func(i, j int) { rows[i], rows[j] = rows[j], rows[i] })
		}
		if trial%19 == 0 {
			tables[r.Intn(n)] = nil
		}
		// Nine leaves give at most 27 distributed terms, so even the
		// doubled cancellation expression remains within the input bound.
		expr := testFormula(r, n, 1+r.Intn(9))
		switch trial % 11 {
		case 0:
			expr = testPower(testColumn(n-1, 2), 3)
		case 1:
			expr = testBinary("-", expr, expr)
		case 2:
			expr = testLiteral(-7)
		case 3:
			x := testColumn(0, 1)
			expr = testBinary("*", x, testBinary("-", x, testColumn(n-1, 2)))
		}
		checkExact(t, trial, tables, edges, expr)
	}
}

func TestStrictTiesAndWideBuckets(t *testing.T) {
	parent := []Row{{2, 0, 1, 0}, {-1, 0, 2, 0}, {-1, 0, -7, 0}, {-1000000, 0, 3, 0}, {1000000, 0, 1, 0}}
	child := []Row{{0, -1, 0, 1000000}, {0, -1, 0, 1000000}, {0, 2, 0, -1000000},
		{0, 0, 0, -1000000}, {0, 1000000, 0, 3}, {0, -1000000, 0, -3}}
	ops := [...]string{"==", "!=", "<", "<=", ">", ">=", "*"}
	x := testPower(testColumn(1, 3), 5)
	y := testBinary("*", x, testColumn(0, 2))
	expr := testBinary("+", y, testColumn(0, 0))
	for i, op := range ops {
		checkExact(t, i, [][]Row{parent, child}, []Edge{{Parent: 0, Left: 0, Op: op, Right: 1}}, expr)
		checkExact(t, i, [][]Row{child, parent}, []Edge{{Parent: 0, Left: 1, Op: op, Right: 0}}, testColumn(1, 2))
		for j, second := range ops {
			edges := []Edge{{Parent: 0, Left: 0, Op: op, Right: 1}, {Parent: 1, Left: 1, Op: second, Right: 0}}
			formula := testBinary("-", expr, testBinary("*", x, testColumn(2, 2)))
			checkExact(t, 10*i+j, [][]Row{parent, child, parent}, edges, formula)
		}
	}
}

func TestIndependentBranches(t *testing.T) {
	tables := make([][]Row, 8)
	for i := range tables {
		tables[i] = []Row{{0, 2, -1, 5}, {1, int64(i) - 4, 3, -5}}
	}
	edges := []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}, {Parent: 1, Left: 2, Op: "<", Right: 1}, {Parent: 1, Left: 1, Op: "*", Right: 1},
		{Parent: 3, Left: 0, Op: ">=", Right: 0}, {Parent: 3, Left: 1, Op: "!=", Right: 2}, {Parent: 5, Left: 0, Op: "==", Right: 0}, {Parent: 2, Left: 1, Op: "*", Right: 0}}
	// Six binomials give exactly 64 terms, including repeated row factors.
	factors := make([]*Expr, 6)
	for i := range factors {
		factors[i] = testBinary("+", testColumn(i, 1), testColumn(i+1, 2))
	}
	checkExact(t, 1, tables, edges, testProduct(factors))
	checkExact(t, 2, tables, edges, testBinary("-", testColumn(0, 0), testColumn(1, 0)))
	checkExact(t, 3, tables, edges, testBinary("+", testColumn(3, 3), testColumn(5, 1)))
	// The omitted last table still multiplies every occurrence.
	tables[7] = append(tables[7], tables[7][0])
	checkExact(t, 4, tables, edges, testLiteral(13))
}

func TestSignedLimits(t *testing.T) {
	// (-512)^7 is exactly the most negative signed 64-bit integer.
	lo := testPower(testLiteral(-512), 7)
	hi := testBinary("*", lo, testLiteral(-1))
	values := []*Expr{testLiteral(0), testLiteral(1), testLiteral(-1), lo, hi,
		testBinary("-", hi, testLiteral(1)), testBinary("-", lo, testLiteral(1))}
	tables := [][]Row{{{3, -2, 1, 4}}}
	for i, a := range values {
		for j, b := range values {
			for _, op := range []string{"+", "-", "*"} {
				checkExact(t, 10*i+j, tables, nil, testBinary(op, a, b))
			}
		}
	}
}

func TestIndependentCancellationAndInputOwnership(t *testing.T) {
	// The weighted child sum vanishes at both parent keys. Its plain
	// count still contributes to the second term. A disconnected branch
	// supplies a multiplier under its own equality filter.
	tables := [][]Row{
		{{0, 7, 2, 1}, {1, -3, 3, 2}, {0, 5, 4, 6}},
		{{0, 4, 9, 0}, {0, -4, 1, 2}, {1, 0, -4, 1}},
		{{4, 1, 2, 3}, {6, 1, 1, 1}},
		{{4, 3, 1, 0}, {4, 3, 1, 0}, {7, 1, 0, 0}},
	}
	edges := []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}, {Parent: 1, Left: 1, Op: "*", Right: 1}, {Parent: 2, Left: 0, Op: "==", Right: 0}}
	weighted := testBinary("*", testColumn(0, 1), testColumn(1, 1))
	counted := testBinary("*", testColumn(0, 2), testColumn(3, 1))
	expr := testBinary("+", weighted, counted)
	saved := make([][]Row, len(tables))
	for i, rows := range tables {
		saved[i] = append([]Row(nil), rows...)
	}
	oldEdges := append([]Edge(nil), edges...)
	oldRoot := *expr
	checkExact(t, 1, tables, edges, expr)
	got := Solve(tables, edges, expr)
	// (2*2 + 3 + 4*2) * (3+3) = 90.
	if got == nil || got.Cmp(big.NewInt(90)) != 0 {
		t.Fatalf("incorrect count after cancellation %v", got)
	}
	for i, rows := range saved {
		for j, row := range rows {
			if tables[i][j] != row {
				t.Fatal("modified table")
			}
		}
	}
	for i, e := range oldEdges {
		if edges[i] != e {
			t.Fatal("modified edge")
		}
	}
	if *expr != oldRoot {
		t.Fatal("modified expression")
	}
	// Eliminate all matches on the disconnected branch.
	tables[3] = tables[3][2:]
	checkExact(t, 2, tables, edges, expr)
}

func TestHugeProduct(t *testing.T) {
	// All 512^8 row choices survive. No Cartesian enumeration in this test.
	rows := make([]Row, 512)
	for i := range rows {
		rows[i] = Row{0, -1000000, 1000000, 2}
	}
	tables := make([][]Row, 8)
	for i := range tables {
		tables[i] = rows
	}
	independent := make([]Edge, 7)
	for i := range independent {
		independent[i] = Edge{Parent: i, Op: "*"}
	}
	connected := []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}, {Parent: 1, Left: 1, Op: "<", Right: 0}, {Parent: 1, Left: 2, Op: ">=", Right: 2}, {Parent: 0, Left: 3, Op: "!=", Right: 0},
		{Parent: 4, Left: 0, Op: "<=", Right: 0}, {Parent: 2, Left: 2, Op: ">", Right: 1}, {Parent: 5, Left: 3, Op: "==", Right: 3}}
	count := new(big.Int).Lsh(big.NewInt(1), 72)
	high := new(big.Int).Exp(big.NewInt(1000000), big.NewInt(48), nil)
	expected := new(big.Int).Mul(count, high)
	for _, edges := range [][]Edge{independent, connected} {
		v := Solve(tables, edges, testLiteral(1))
		if v == nil || v.Cmp(count) != 0 {
			t.Fatalf("incorrect multiplicity %v", v)
		}
		v.SetInt64(0)
		w := Solve(tables, edges, testPower(testColumn(7, 1), 48))
		if w == nil || w.Cmp(expected) != 0 {
			t.Fatalf("incorrect 48th power %v", w)
		}
		if v.Sign() != 0 {
			t.Fatal("returned values alias")
		}
	}
}
