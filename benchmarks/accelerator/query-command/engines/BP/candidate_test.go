package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func queryLiteral(v int64) *Expr              { return &Expr{Op: "int", Value: v} }
func queryColumn(table, field int) *Expr      { return &Expr{Op: "col", Table: table, Field: field} }
func queryBinary(op string, a, b *Expr) *Expr { return &Expr{Op: op, L: a, R: b} }

func queryPower(base *Expr, count int) *Expr {
	if count == 1 {
		return base
	}
	return queryBinary("*", queryPower(base, count/2), queryPower(base, count-count/2))
}

func allowedPair(x int64, op string, y int64) bool {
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
	panic("unexpected relation")
}

func literalEvaluation(e *Expr, rows []Row) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "col":
		return big.NewInt(rows[e.Table][e.Field])
	}
	a, b := literalEvaluation(e.L, rows), literalEvaluation(e.R, rows)
	switch e.Op {
	case "+":
		return a.Add(a, b)
	case "-":
		return a.Sub(a, b)
	case "*":
		return a.Mul(a, b)
	}
	panic("unexpected expression")
}

func enumerateQuery(tables [][]Row, edges []Edge, e *Expr) *big.Int {
	answer := new(big.Int)
	chosen := make([]Row, len(tables))
	var visit func(int)
	visit = func(i int) {
		if i == len(tables) {
			answer.Add(answer, literalEvaluation(e, chosen))
			return
		}
		for _, row := range tables[i] {
			if i != 0 {
				edge := edges[i-1]
				if !allowedPair(chosen[edge.Parent][edge.Left], edge.Op, row[edge.Right]) {
					continue
				}
			}
			chosen[i] = row
			visit(i + 1)
		}
	}
	visit(0)
	return answer
}

func requireQuery(t *testing.T, tables [][]Row, edges []Edge, e *Expr) {
	t.Helper()
	expected := enumerateQuery(tables, edges, e)
	got, ok := Try(tables, edges, e)
	if !expected.IsInt64() || !ok || got != expected.Int64() {
		t.Fatalf("got (%d, %t), need %s on %v with %v", got, ok, expected, tables, edges)
	}
}

func refuseWideQuery(t *testing.T, tables [][]Row, edges []Edge, e *Expr) {
	t.Helper()
	expected := enumerateQuery(tables, edges, e)
	if expected.IsInt64() {
		t.Fatalf("bad overflow fixture %s", expected)
	}
	if got, ok := Try(tables, edges, e); ok || got != 0 {
		t.Fatalf("wide answer %s returned (%d, %t)", expected, got, ok)
	}
}

func makeQueryTree(random *rand.Rand, n, depth int) *Expr {
	if depth == 0 || random.Intn(5) == 0 {
		if random.Intn(4) == 0 {
			return queryLiteral(int64(random.Intn(7) - 3))
		}
		return queryColumn(random.Intn(n), random.Intn(4))
	}
	op := [3]string{"+", "-", "*"}[random.Intn(3)]
	return queryBinary(op, makeQueryTree(random, n, depth-1), makeQueryTree(random, n, depth-1))
}

func TestCheckedRandomQueries(t *testing.T) {
	random := rand.New(rand.NewSource(381177))
	ops := []string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for trial := 0; trial < 420; trial++ {
		n := 1 + random.Intn(6)
		tables := make([][]Row, n)
		edges := make([]Edge, n-1)
		for i := range tables {
			count := 1 + random.Intn(3)
			rows := make([]Row, count)
			for j := range rows {
				for k := range rows[j] {
					rows[j][k] = int64(random.Intn(7) - 3)
				}
				if j > 0 && random.Intn(4) == 0 {
					rows[j] = rows[0]
				}
			}
			tables[i] = rows
			if i > 0 {
				edges[i-1] = Edge{Parent: random.Intn(i), Left: random.Intn(4),
					Op: ops[(trial+i)%len(ops)], Right: random.Intn(4)}
			}
		}
		if trial%23 == 0 {
			tables[random.Intn(n)] = nil
		}
		e := makeQueryTree(random, n, 3)
		x, y := queryColumn(n-1, 0), queryColumn(0, 2)
		switch trial % 6 {
		case 0:
			e = queryBinary("+", e, queryBinary("*", x, x))
		case 1:
			e = queryBinary("-", queryBinary("*", x, y), queryBinary("*", y, x))
		case 2:
			e = queryBinary("*", e, queryBinary("-", x, y))
		case 3:
			e = queryLiteral(-2)
		}
		requireQuery(t, tables, edges, e)
	}
}

func TestCheckedComparisonBoundaries(t *testing.T) {
	a := []Row{{-3, 4, 7}, {0, -3, 1}, {0, -3, 1}, {2, 1, -2}, {7, -1, 3}}
	b := []Row{{1, -3, 9}, {-5, 0, 3}, {2, 0, -2}, {2, 0, -2}, {4, 2, 1}, {-7, 6, 1}}
	for _, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
		for _, pair := range [][][]Row{{a, b}, {b, a}} {
			x, y, z := queryColumn(0, 1), queryColumn(1, 2), queryColumn(1, 0)
			edges := []Edge{{Parent: 0, Left: 0, Op: op, Right: 1}}
			requireQuery(t, pair, edges, queryLiteral(1))
			requireQuery(t, pair, edges, queryBinary("*", queryBinary("-", x, y), queryBinary("+", x, z)))
		}
	}
	// The original slices can alias. Neither filtering pass can reorder them.
	copyA := append([]Row(nil), a...)
	tables := [][]Row{a, a, b, a}
	edges := []Edge{{Parent: 0, Left: 1, Op: "<=", Right: 2}, {Parent: 0, Left: 0, Op: "==", Right: 1}, {Parent: 2, Left: 2, Op: "!=", Right: 0}}
	e := queryBinary("-", queryColumn(2, 0), queryBinary("*", queryColumn(1, 2), queryColumn(3, 1)))
	requireQuery(t, tables, edges, e)
	for i, r := range copyA {
		if r != a[i] {
			t.Fatal("input row mutated")
		}
	}
}

func TestCheckedProjectionLimits(t *testing.T) {
	// Six independent binary choices give all 64 distinct monomials.
	e := queryLiteral(1)
	for j := 0; j < 6; j++ {
		e = queryBinary("*", e, queryBinary("+", queryLiteral(1), queryColumn(j/3, j%3)))
	}
	rows := []Row{{1, 2, 3, -2}, {2, 3, 1, 1}, {1, 1, 1, 1}, {-1, 2, 0, 3}}
	requireQuery(t, [][]Row{rows, rows}, []Edge{{Parent: 0, Left: 3, Op: ">=", Right: 3}}, e)
	requireQuery(t, [][]Row{{{-1}, {0}, {1}}}, nil, queryPower(queryColumn(0, 0), 48))
	// A sibling removes a key that would otherwise make a fourth power overflow.
	huge := []Row{{0, 1000000}, {1, 2}}
	both := queryBinary("+", queryPower(queryColumn(0, 1), 4), queryPower(queryColumn(1, 1), 4))
	requireQuery(t, [][]Row{huge, huge, {{1}}}, []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}, {Parent: 0, Left: 0, Op: "==", Right: 0}}, both)
}

func TestCheckedArithmetic(t *testing.T) {
	const low int64 = -1 << 63
	const high int64 = 1<<63 - 1
	values := []int64{low, low + 1, -1 << 40, -1 << 31, -3, -1, 0, 1, 2, 1 << 31, 1 << 40, high - 1, high}
	for _, a := range values {
		for _, b := range values {
			x, y := big.NewInt(a), big.NewInt(b)
			verify := func(name string, expected *big.Int, got int64, ok bool) {
				t.Helper()
				if ok != expected.IsInt64() || (ok && got != expected.Int64()) {
					t.Fatalf("%d %s %d returned (%d, %t), exact %s", a, name, b, got, ok, expected)
				}
			}
			got, ok := addOK(a, b)
			verify("+", new(big.Int).Add(x, y), got, ok)
			got, ok = subOK(a, b)
			verify("-", new(big.Int).Sub(x, y), got, ok)
			got, ok = mulOK(a, b)
			verify("*", new(big.Int).Mul(x, y), got, ok)
		}
	}
}

func TestCheckedSignedExtremes(t *testing.T) {
	one := [][]Row{{{1000000, 0, -1}}}
	minimum := queryBinary("*", queryLiteral(-32768), queryPower(queryLiteral(65536), 3))
	maximum := queryBinary("-", queryLiteral(-1), minimum)
	requireQuery(t, one, nil, minimum)
	requireQuery(t, one, nil, maximum)
	requireQuery(t, one, nil, queryBinary("+", minimum, maximum))
	requireQuery(t, one, nil, queryBinary("*", minimum, queryColumn(0, 1)))
	refuseWideQuery(t, one, nil, queryBinary("*", minimum, queryLiteral(-1)))
	refuseWideQuery(t, one, nil, queryBinary("-", queryLiteral(0), minimum))
	refuseWideQuery(t, one, nil, queryBinary("-", minimum, queryLiteral(1)))
	refuseWideQuery(t, one, nil, queryBinary("+", maximum, queryLiteral(1)))
	wide := queryPower(queryColumn(0, 0), 4)
	refuseWideQuery(t, one, nil, wide)
	requireQuery(t, one, nil, queryBinary("*", wide, queryColumn(0, 1)))
	requireQuery(t, one, nil, queryBinary("-", wide, queryPower(queryColumn(0, 0), 4)))
	requireQuery(t, [][]Row{{{1}}, {{2}}}, []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}}, queryPower(queryLiteral(1000000), 4))
	// The first two terms total 2^63. The last one removes 2^62.
	half := queryBinary("*", queryPower(queryLiteral(32768), 2), queryPower(queryLiteral(65536), 2))
	pair := queryBinary("+", queryColumn(0, 0), queryColumn(0, 1))
	signed := queryBinary("*", half, queryBinary("-", pair, queryColumn(0, 2)))
	requireQuery(t, [][]Row{{{1, 1, 1}}}, nil, signed)
}

func TestCheckedComplementsAndPrefixes(t *testing.T) {
	// Each child contributes +/- 2^62. A total may be too wide even
	// though both requested complements and the final answer fit.
	large := queryBinary("*", queryPower(queryColumn(1, 1), 2), queryPower(queryColumn(1, 2), 2))
	e := queryBinary("*", queryColumn(0, 1), queryBinary("*", large, queryColumn(1, 3)))
	a := []Row{{0, 1}, {1, -1}}
	b := []Row{{0, 32768, 65536, 1}, {1, 32768, 65536, 1}}
	requireQuery(t, [][]Row{a, b}, []Edge{{Parent: 0, Left: 0, Op: "!=", Right: 0}}, e)
	// Here the total fits but removing the negative group overflows.
	a = []Row{{0, 1}, {1, 0}, {2, 0}}
	b = []Row{{0, 32768, 65536, -1}, {1, 32768, 65536, 1}, {2, 32768, 65536, 1}}
	refuseWideQuery(t, [][]Row{a, b}, []Edge{{Parent: 0, Left: 0, Op: "!=", Right: 0}}, e)
	// Only the first parent accepts both keys, so a cumulative slot overflows.
	refuseWideQuery(t, [][]Row{{{0, 1}, {2, 0}}, b[1:]}, []Edge{{Parent: 0, Left: 0, Op: "<=", Right: 0}}, e)
}

func TestCheckedLargeProducts(t *testing.T) {
	// Eight tables of 128 physical rows produce 2^56 independent tuples.
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	for i := range tables {
		tables[i] = make([]Row, 128)
		for j := 64; j < 128; j++ {
			tables[i][j][0] = 1
		}
		if i > 0 {
			edges[i-1] = Edge{Parent: i - 1, Left: 0, Op: "*", Right: 0}
		}
	}
	if got, ok := Try(tables, edges, queryLiteral(1)); !ok || got != 1<<56 {
		t.Fatalf("independent multiplicity (%d, %t)", got, ok)
	}
	if got, ok := Try(tables, edges, queryLiteral(-128)); !ok || got != -1<<63 {
		t.Fatalf("minimum signed product (%d, %t)", got, ok)
	}
	if got, ok := Try(tables, edges, queryLiteral(128)); ok || got != 0 {
		t.Fatalf("positive overflow (%d, %t)", got, ok)
	}
	for i := range edges {
		edges[i].Op = "=="
	}
	// Each key admits 64^8 selections, with two possible keys.
	if got, ok := Try(tables, edges, queryLiteral(1)); !ok || got != 1<<49 {
		t.Fatalf("equality multiplicity (%d, %t)", got, ok)
	}
}
