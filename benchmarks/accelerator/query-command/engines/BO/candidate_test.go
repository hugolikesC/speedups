package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func boTestInt(x int64) *Expr              { return &Expr{Op: "int", Value: x} }
func boTestCol(i, f int) *Expr             { return &Expr{Op: "col", Table: i, Field: f} }
func boTestOp(op string, a, b *Expr) *Expr { return &Expr{Op: op, L: a, R: b} }

func boTestMatch(a int64, op string, b int64) bool {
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
	panic("unexpected comparison")
}

func boTestEval(e *Expr, rows []Row) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "col":
		return big.NewInt(rows[e.Table][e.Field])
	}
	a, b := boTestEval(e.L, rows), boTestEval(e.R, rows)
	switch e.Op {
	case "+":
		return a.Add(a, b)
	case "-":
		return a.Sub(a, b)
	case "*":
		return a.Mul(a, b)
	}
	panic("unexpected arithmetic")
}

// Deliberately enumerate only small inputs. Evaluate the original tree on
// each physical selection, without sharing any plan or arithmetic helpers.
func boTestBrute(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	total := new(big.Int)
	combinations := 1
	for _, table := range tables {
		if len(table) == 0 {
			return total
		}
		if combinations > 4096/len(table) {
			panic("oracle limit")
		}
		combinations *= len(table)
	}
	rows := make([]Row, len(tables))
	var walk func(int)
	walk = func(i int) {
		if i == len(tables) {
			total.Add(total, boTestEval(expr, rows))
			return
		}
		for _, row := range tables[i] {
			if i > 0 {
				e := edges[i-1]
				if !boTestMatch(rows[e.Parent][e.Left], e.Op, row[e.Right]) {
					continue
				}
			}
			rows[i] = row
			walk(i + 1)
		}
	}
	walk(0)
	return total
}

func boTestCompare(t *testing.T, tables [][]Row, edges []Edge, e *Expr) {
	t.Helper()
	want := boTestBrute(tables, edges, e)
	got, ok := Try(tables, edges, e)
	if ok != want.IsInt64() || ok && got != want.Int64() || !ok && got != 0 {
		t.Fatalf("Try returned (%d, %v), exact answer %v, tables %v, edges %v", got, ok, want, tables, edges)
	}
}

func boTestRandomExpr(r *rand.Rand, d, depth int) *Expr {
	if depth == 0 || r.Intn(4) == 0 {
		if r.Intn(4) == 0 {
			return boTestInt(int64(r.Intn(9) - 4))
		}
		return boTestCol(r.Intn(d), r.Intn(4))
	}
	op := []string{"+", "-", "*"}[r.Intn(3)]
	return boTestOp(op, boTestRandomExpr(r, d, depth-1), boTestRandomExpr(r, d, depth-1))
}

func TestBOOracle(t *testing.T) {
	r := rand.New(rand.NewSource(137281))
	ops := []string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for trial := 0; trial < 504; trial++ {
		d := 1 + trial%8
		tables := make([][]Row, d)
		edges := make([]Edge, d-1)
		for i := 0; i < d; i++ {
			n := 1 + r.Intn(2)
			if d <= 5 {
				n = 1 + r.Intn(3)
			}
			rows := make([]Row, n)
			for j := range rows {
				for k := range rows[j] {
					rows[j][k] = int64(r.Intn(7) - 3)
				}
			}
			if i > 0 {
				e := Edge{Parent: r.Intn(i), Left: r.Intn(4), Right: r.Intn(4), Op: ops[(trial/8+i)%len(ops)]}
				edges[i-1] = e
				if trial%3 != 0 && e.Op != "*" {
					v := tables[e.Parent][0][e.Left]
					switch e.Op {
					case "<", "!=":
						v++
					case ">":
						v--
					}
					rows[0][e.Right] = v
				}
			}
			if n > 1 && r.Intn(3) == 0 {
				rows[n-1] = rows[0]
			}
			tables[i] = rows
		}
		if trial%31 == 0 {
			tables[r.Intn(d)] = nil
		}
		x, y, z := boTestCol(0, r.Intn(4)), boTestCol(d-1, r.Intn(4)), boTestCol(r.Intn(d), r.Intn(4))
		expr := boTestRandomExpr(r, d, 3)
		switch trial % 9 {
		case 0:
			expr = boTestInt(-5)
		case 1:
			expr = boTestOp("*", boTestOp("-", x, y), boTestOp("+", x, z))
		case 2:
			expr = boTestOp("+", boTestOp("-", boTestOp("*", x, y), boTestOp("*", y, x)), z)
		case 3:
			expr = boTestOp("-", boTestOp("*", y, y), boTestOp("*", x, boTestOp("+", y, z)))
		case 4:
			expr = boTestInt(-2)
			for i := 0; i < d; i++ {
				expr = boTestOp("*", expr, boTestCol(i, r.Intn(4)))
			}
		}
		boTestCompare(t, tables, edges, expr)
	}
}

func TestBORoutesAndDuplicates(t *testing.T) {
	left, right := make([]Row, 40), make([]Row, 24)
	keys := []int64{-1000000, -1, 0, 2, 1000000}
	for j := range left {
		left[j] = Row{keys[j%5], int64(j%3) - 1, int64(j), 0}
	}
	for j := range right {
		right[j] = Row{int64(j), keys[j%4], int64(j%3) - 1, 9}
	}
	copyLeft, copyRight := append([]Row(nil), left...), append([]Row(nil), right...)
	rows := [][]Row{left, right, {{-1, 2}, {0, -3}, {1, 1}}}
	x, y, z := boTestCol(0, 1), boTestCol(1, 2), boTestCol(2, 1)
	expr := boTestOp("+", boTestOp("*", boTestOp("+", x, y), boTestOp("-", z, boTestInt(4))), boTestOp("*", x, x))
	for _, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
		edges := []Edge{{Parent: 0, Left: 0, Op: op, Right: 1}, {Parent: 1, Left: 2, Op: "!=", Right: 0}}
		original := [2]Edge{edges[0], edges[1]}
		boTestCompare(t, rows, edges, expr)
		boTestCompare(t, rows, edges, boTestInt(1))
		boTestCompare(t, rows, edges, boTestCol(0, 2))
		if edges[0] != original[0] || edges[1] != original[1] {
			t.Fatal("changed an edge")
		}
	}
	for i := range left {
		if left[i] != copyLeft[i] {
			t.Fatal("changed a left row")
		}
	}
	for i := range right {
		if right[i] != copyRight[i] {
			t.Fatal("changed a right row")
		}
	}
}

func TestBOOrderedPartitions(t *testing.T) {
	rows := func(keys ...int64) []Row {
		out := make([]Row, len(keys))
		for i, k := range keys {
			out[i] = Row{k, int64(i) - 4}
		}
		return out
	}
	small := rows(-1000000, -8, -8, -7, -6, 1, 10, 1000000)
	large := rows(-9, -9, -8, -5, 2, 2, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 16, 20)
	// Reverse the edge sizes. Include empty intervals, exact ties and parents
	// that disappear after the child has already been partitioned.
	for _, pair := range [][][]Row{{small, large}, {large, small}} {
		tables := [][]Row{rows(-8, 10), pair[0], pair[1]}
		expr := boTestOp("*", boTestCol(1, 1), boTestCol(2, 1))
		for _, op := range []string{"<", "<=", ">", ">="} {
			edges := []Edge{{Parent: 0, Left: 0, Op: "*", Right: 0}, {Parent: 1, Left: 0, Op: op, Right: 0}}
			boTestCompare(t, tables, edges, expr)
			boTestCompare(t, tables, edges, boTestInt(1))
			edges[0].Op = "=="
			boTestCompare(t, tables, edges, expr)
			boTestCompare(t, tables, edges, boTestInt(1))
		}
	}
}

func TestBOAnalyticProduct(t *testing.T) {
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	for i := range tables {
		tables[i] = make([]Row, 128)
		for j := range tables[i] {
			tables[i][j] = Row{1, 3, int64(j), -2}
		}
		if i > 0 {
			edges[i-1] = Edge{Parent: i - 1, Left: 0, Op: "==", Right: 0}
		}
	}
	check := func(e *Expr, answer int64, fits bool) {
		t.Helper()
		got, ok := Try(tables, edges, e)
		if got != answer || ok != fits {
			t.Fatalf("got (%d, %v), want (%d, %v)", got, ok, answer, fits)
		}
	}
	// All keys match. The eight factors of 128 give 2^56 tuples.
	check(boTestInt(1), 1<<56, true)
	check(boTestInt(-128), -1<<63, true)
	check(boTestInt(128), 0, false)
	product := boTestOp("*", boTestCol(0, 1), boTestCol(7, 3))
	check(boTestOp("+", product, boTestCol(5, 1)), -3<<56, true)

	// Doubling each length raises the count to 2^64. Equality of the
	// first and last key still gives a provable zero for their difference.
	for i := range tables {
		tables[i] = append(tables[i], tables[i]...)
	}
	check(boTestInt(1), 0, false)
	check(boTestOp("-", boTestCol(0, 0), boTestCol(7, 0)), 0, true)
	for i := range edges {
		edges[i].Op = "*"
	}
	check(boTestInt(1), 0, false)
	check(boTestOp("-", boTestCol(0, 1), boTestCol(0, 1)), 0, true)
}

func TestBOCheckedArithmetic(t *testing.T) {
	const low int64 = -1 << 63
	const high int64 = 1<<63 - 1
	bounds := []int64{low, low + 1, -1 << 62, -3037000500, -1<<31 - 1, -1 << 31,
		-2, -1, 0, 1, 2, 1<<31 - 1, 1 << 31, 3037000499, 3037000500, 1 << 62, high - 1, high}
	for _, a := range bounds {
		for _, b := range bounds {
			x, y := big.NewInt(a), big.NewInt(b)
			check := func(op string, got int64, ok bool, want *big.Int) {
				t.Helper()
				if ok != want.IsInt64() || ok && got != want.Int64() || !ok && got != 0 {
					t.Fatalf("%d %s %d gave (%d, %v), exact result %v", a, op, b, got, ok, want)
				}
			}
			v, ok := boAdd(a, b)
			check("+", v, ok, new(big.Int).Add(x, y))
			v, ok = boSub(a, b)
			check("-", v, ok, new(big.Int).Sub(x, y))
			v, ok = boMul(a, b)
			check("*", v, ok, new(big.Int).Mul(x, y))
		}
	}
	if boSweep([]int64{low, high, 1, 0}, "!=") ||
		boSweep([]int64{high, 1, 0}, ">") ||
		boSweep([]int64{-1, low, 0}, "<=") {
		t.Fatal("missed overflow in a complement, prefix or suffix")
	}
}

func TestBOOverflowInQueries(t *testing.T) {
	one := [][]Row{{{0}}}
	minimum := boTestInt(-8)
	scale := boTestInt(1)
	for i := 0; i < 4; i++ {
		minimum = boTestOp("*", minimum, boTestInt(32768))
		scale = boTestOp("*", scale, boTestInt(32768))
	}
	tooLarge := boTestOp("*", minimum, boTestInt(-1))
	for _, expr := range []*Expr{
		minimum, tooLarge, boTestOp("-", minimum, minimum),
		boTestOp("-", boTestInt(0), minimum), boTestOp("*", minimum, boTestInt(0)),
		boTestOp("*", tooLarge, boTestInt(0)), boTestOp("*", boTestInt(0), tooLarge),
	} {
		boTestCompare(t, one, nil, expr)
	}
	// The first two contributions alone would overflow. Their signed
	// combination with the third fits, with each term scaled by 2^60.
	part := func(f int) *Expr { return boTestOp("*", scale, boTestCol(0, f)) }
	boTestCompare(t, [][]Row{{{6, 6, 5}}}, nil, boTestOp("-", boTestOp("+", part(0), part(1)), part(2)))

	x := boTestCol(1, 1)
	square := boTestOp("*", x, x)
	power := boTestOp("*", square, square)
	weighted := boTestOp("*", power, boTestCol(1, 2))
	tables := [][]Row{{{0, 1}, {1, -1}}, {{0, 32768, 4}, {1, 32768, 4}}}
	boTestCompare(t, tables, []Edge{{Parent: 0, Left: 0, Op: ">=", Right: 0}}, weighted)
	boTestCompare(t, tables, []Edge{{Parent: 0, Left: 0, Op: "<=", Right: 0}}, weighted)
	// Each parent receives the opposite key. Their combined child total
	// need never be represented even though it would exceed int64.
	boTestCompare(t, tables, []Edge{{Parent: 0, Left: 0, Op: "!=", Right: 0}}, boTestOp("*", weighted, boTestCol(0, 1)))
	complement := [][]Row{{{0}, {5}}, {{0, 32768, -8}, {1, 32768, 4}, {2, 32768, 4}}}
	boTestCompare(t, complement, []Edge{{Parent: 0, Left: 0, Op: "!=", Right: 0}}, weighted)
	zero := [][]Row{{{1}}, {{1, 1000000, 0}, {2, 1000000, 4}}}
	boTestCompare(t, zero, []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}}, weighted)
	boTestCompare(t, zero, []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}}, power)
	noMatch := [][]Row{{{0}, {1}}, {{0}}, {{1}}}
	boTestCompare(t, noMatch, []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}, {Parent: 0, Left: 0, Op: "==", Right: 0}}, tooLarge)
}

func TestBOExpressionLimits(t *testing.T) {
	var tables [][]Row
	var edges []Edge
	var terms *Expr
	for i := 0; i < 6; i++ {
		tables = append(tables, []Row{{0, 1, -1}, {1, 2, 1}})
		pair := boTestOp("+", boTestCol(i, 1), boTestCol(i, 2))
		if i == 0 {
			terms = pair
		} else {
			edges = append(edges, Edge{Parent: (i - 1) / 2, Left: 0, Op: "<=", Right: 0})
			terms = boTestOp("*", terms, pair)
		}
	}
	boTestCompare(t, tables, edges, terms) // All 64 distinct monomials.

	leaves := make([]*Expr, 48)
	for i := range leaves {
		leaves[i] = boTestCol(0, 3)
	}
	for len(leaves) > 1 {
		var next []*Expr
		for i := 0; i < len(leaves); i += 2 {
			e := leaves[i]
			if i+1 < len(leaves) {
				e = boTestOp("*", e, leaves[i+1])
			}
			next = append(next, e)
		}
		leaves = next
	}
	boTestCompare(t, [][]Row{{{0, 0, 0, -1}, {}, {0, 0, 0, 1}}}, nil, leaves[0])
}
