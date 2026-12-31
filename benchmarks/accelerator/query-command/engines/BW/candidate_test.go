package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func bwInt(n int64) *Expr                  { return &Expr{Op: "int", Value: n} }
func bwCol(i, k int) *Expr                 { return &Expr{Op: "col", Table: i, Field: k} }
func bwBinary(op string, a, b *Expr) *Expr { return &Expr{Op: op, L: a, R: b} }

func bwPower(a *Expr, n int) *Expr {
	out := a
	for i := 1; i < n; i++ {
		out = bwBinary("*", out, a)
	}
	return out
}

func bwMatches(x int64, op string, y int64) bool {
	switch op {
	case "*":
		return true
	case "==":
		return x == y
	case "!=":
		return x != y
	case ">":
		return x > y
	case ">=":
		return x >= y
	case "<":
		return x < y
	case "<=":
		return x <= y
	}
	panic("unexpected test comparison")
}

func bwValue(e *Expr, selected []Row) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "col":
		return big.NewInt(selected[e.Table][e.Field])
	}
	a, b := bwValue(e.L, selected), bwValue(e.R, selected)
	switch e.Op {
	case "+":
		return a.Add(a, b)
	case "-":
		return a.Sub(a, b)
	case "*":
		return a.Mul(a, b)
	}
	panic("unexpected test expression")
}

func bwOracle(tables [][]Row, edges []Edge, expr *Expr) *big.Int {
	selected := make([]Row, len(tables))
	total := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(tables) {
			total.Add(total, bwValue(expr, selected))
			return
		}
		for _, row := range tables[i] {
			if i != 0 {
				e := edges[i-1]
				if !bwMatches(selected[e.Parent][e.Left], e.Op, row[e.Right]) {
					continue
				}
			}
			selected[i] = row
			visit(i + 1)
		}
	}
	visit(0)
	return total
}

func bwCompare(t *testing.T, tables [][]Row, edges []Edge, expr *Expr) {
	t.Helper()
	want := bwOracle(tables, edges, expr)
	got, ok := Try(tables, edges, expr)
	if !ok || !want.IsInt64() || got != want.Int64() {
		t.Fatalf("Try returned (%d,%v), want %s for rows %v edges %v", got, ok, want, tables, edges)
	}
}

func bwOverflow(t *testing.T, tables [][]Row, edges []Edge, expr *Expr) {
	t.Helper()
	want := bwOracle(tables, edges, expr)
	if want.IsInt64() {
		t.Fatalf("expected an unrepresentable control, got %s", want)
	}
	if got, ok := Try(tables, edges, expr); ok || got != 0 {
		t.Fatalf("failed to decline %s, got (%d,%v)", want, got, ok)
	}
}

func bwRandom(r *rand.Rand, count, height int) *Expr {
	if height == 0 || r.Intn(4) == 0 {
		if r.Intn(4) == 0 {
			return bwInt(int64(r.Intn(9) - 4))
		}
		return bwCol(r.Intn(count), r.Intn(4))
	}
	ops := [...]string{"+", "-", "*", "*"}
	left := bwRandom(r, count, height-1)
	right := bwRandom(r, count, height-1)
	if r.Intn(5) == 0 {
		right = left
	}
	return bwBinary(ops[r.Intn(len(ops))], left, right)
}

func TestBWRand(t *testing.T) {
	r := rand.New(rand.NewSource(283801))
	ops := [...]string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for trial := 0; trial < 420; trial++ {
		n := 1 + r.Intn(7)
		tables := make([][]Row, n)
		edges := make([]Edge, n-1)
		for i := range tables {
			size := 1 + r.Intn(3)
			if trial%29 == 0 && i == n/2 {
				size = 0
			}
			rows := make([]Row, size)
			for j := range rows {
				for k := range rows[j] {
					rows[j][k] = int64(r.Intn(7) - 3)
				}
				if j != 0 && r.Intn(3) == 0 {
					rows[j] = rows[j-1]
				}
			}
			tables[i] = rows
			if i > 0 {
				edges[i-1] = Edge{Parent: r.Intn(i), Left: r.Intn(4), Op: ops[r.Intn(len(ops))], Right: r.Intn(4)}
			}
		}
		bwCompare(t, tables, edges, bwRandom(r, n, 3))
	}
}

func TestBWBothIndexDirections(t *testing.T) {
	a := []Row{{1, 3, -2, 0}, {-2, 4, 1, 2}, {1, 3, -2, 0}, {0, -2, 3, 1}}
	b := []Row{{-2, -3, 0, 2}, {2, 1, 1, 0}, {-2, 0, 2, -4}, {0, -1, 2, 0}, {1, 2, -2, 3}, {2, 1, 1, 0}}
	// Six distinct binomials give 64 monomials and repeated local powers.
	full := bwInt(1)
	for i := 0; i < 6; i++ {
		full = bwBinary("*", full, bwBinary("+", bwCol(i/3, 1+i%3), bwInt(2)))
	}
	x, y := bwCol(0, 1), bwCol(1, 2)
	square := bwPower(bwBinary("-", x, y), 2)
	for _, tables := range [][][]Row{{a, b}, {b, a}, {a, a}, {b[:1], a}, {a, b[:1]}} {
		for _, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
			edges := []Edge{{Parent: 0, Left: 0, Op: op, Right: 0}}
			for _, expr := range []*Expr{bwInt(-2), x, y, bwBinary("*", x, y), square, full} {
				bwCompare(t, tables, edges, expr)
			}
		}
	}
	// A disconnected component and two nonconsecutive sibling subtrees.
	tables := [][]Row{a, b, a, b[:2], a[:2], b[:2]}
	edges := []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}, {Parent: 0, Left: 0, Op: "*", Right: 0}, {Parent: 1, Left: 2, Op: "<=", Right: 1}, {Parent: 0, Left: 1, Op: ">", Right: 0}, {Parent: 2, Left: 3, Op: "!=", Right: 1}}
	mixed := bwBinary("+", bwBinary("*", square, bwCol(4, 0)), bwBinary("-", bwCol(5, 3), bwCol(3, 2)))
	bwCompare(t, tables, edges, mixed)
}

func TestBWLimits(t *testing.T) {
	const low int64 = -1 << 63
	const high int64 = 1<<63 - 1
	points := []int64{low, low + 1, -1 << 32, -1 << 31, -1000000, -3, -1, 0, 1, 3, 1000000, 1<<31 - 1, 1 << 32, high - 1, high}
	for _, x := range points {
		for _, y := range points {
			a, b := big.NewInt(x), big.NewInt(y)
			assert := func(op string, want *big.Int, got int64, ok bool) {
				if ok != want.IsInt64() || (ok && got != want.Int64()) || (!ok && got != 0) {
					t.Fatalf("%d %s %d produced (%d,%v), want %s", x, op, y, got, ok, want)
				}
			}
			v, ok := add64(x, y)
			assert("+", new(big.Int).Add(a, b), v, ok)
			v, ok = sub64(x, y)
			assert("-", new(big.Int).Sub(a, b), v, ok)
			v, ok = mul64(x, y)
			assert("*", new(big.Int).Mul(a, b), v, ok)
		}
	}
	one := [][]Row{{{0, -8, 1000000, 0}}}
	minimum := bwPower(bwCol(0, 1), 21)
	bwCompare(t, one, nil, minimum)
	bwOverflow(t, one, nil, bwBinary("-", bwInt(0), minimum))
	bwOverflow(t, one, nil, bwBinary("*", minimum, bwInt(-1)))
	bwOverflow(t, [][]Row{{{0, 8, 0, 0}}}, nil, minimum)
	large := bwPower(bwCol(0, 2), 12)
	bwCompare(t, one, nil, bwBinary("*", large, bwCol(0, 3)))
	bwCompare(t, one, nil, bwBinary("-", large, bwPower(bwCol(0, 2), 12)))
	bwCompare(t, [][]Row{one[0], nil}, []Edge{{Parent: 0, Left: 0, Op: "*", Right: 0}}, large)
	// The two repeated keys agree on every admitted selection.
	diff := bwBinary("-", bwPower(bwCol(0, 2), 8), bwPower(bwCol(1, 3), 8))
	bwCompare(t, [][]Row{one[0], {{0, 1, 1, 1000000}}}, []Edge{{Parent: 0, Left: 2, Op: "==", Right: 3}}, diff)
}

func TestBWAggregationOverflow(t *testing.T) {
	// Each positive child contributes 2^62. Excluding the contribution
	// of -1 at key zero overflows even though the grand total itself fits.
	value := bwBinary("*", bwPower(bwCol(1, 1), 5), bwCol(1, 2))
	parents := []Row{{0}, {0}, {0}}
	children := []Row{{0, 1, -1, 0}, {1, 4096, 4, 0}, {2, 4096, 4, 0}}
	bwOverflow(t, [][]Row{parents, children}, []Edge{{Parent: 0, Left: 0, Op: "!=", Right: 0}}, value)
	children = []Row{{-1, 4096, 4, 0}, {0, 4096, 4, 0}, {1, 1, -1, 0}}
	bwOverflow(t, [][]Row{parents, children}, []Edge{{Parent: 0, Left: 0, Op: ">=", Right: 0}}, value)
	children = []Row{{0, 4096, 4, 0}, {0, 4096, 4, 0}, {1, 1, -1, 0}}
	bwOverflow(t, [][]Row{parents, children}, []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}}, value)
}

func TestBWComplementWithoutGrandTotal(t *testing.T) {
	// Both child contributions fit separately, but their total would be 2^63.
	children := []Row{{0, 4096, 4}, {1, 4096, 4}, {0, 0, 4}}
	parents := []Row{{0, 1}, {1, -1}}
	edges := []Edge{{Parent: 0, Left: 0, Op: "!=", Right: 0}}
	value := bwBinary("*", bwPower(bwCol(1, 1), 5), bwCol(1, 2))
	score := bwBinary("*", bwCol(0, 1), value)
	bwCompare(t, [][]Row{parents[:1], children}, edges, score)
	bwCompare(t, [][]Row{parents, children[:2]}, edges, score)
	bwCompare(t, [][]Row{parents, children}, edges, score)
}

func TestBWPolynomialLimits(t *testing.T) {
	// The first two monomials total 2^63 before the third subtracts 2^62.
	tables := [][]Row{{{4096, 4096, -4096, 4}}}
	piece := func(field int) *Expr {
		return bwBinary("*", bwPower(bwCol(0, field), 5), bwCol(0, 3))
	}
	first := bwBinary("+", piece(0), piece(1))
	bwCompare(t, tables, nil, bwBinary("+", first, piece(2)))
	bwOverflow(t, tables, nil, first)
	bwOverflow(t, tables, nil, bwPower(bwInt(1000000), 4))

	// All 48 leaves contribute to the exponent of the last field.
	power := bwPower(bwCol(0, 3), 6)
	for i := 0; i < 3; i++ {
		power = bwBinary("*", power, power)
	}
	bwCompare(t, [][]Row{{{0, 0, 0, -1}, {0, 0, 0, 2}}}, nil, power)
}

func TestBWHugeProducts(t *testing.T) {
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	for i := range tables {
		rows := make([]Row, 128)
		for j := range rows {
			rows[j] = Row{int64(j & 1), -2, 3, 0}
		}
		tables[i] = rows
		if i > 0 {
			edges[i-1] = Edge{Parent: (i - 1) / 2, Op: "*"}
		}
	}
	// 128^8 is 2^56. The negative endpoint is representable.
	if got, ok := Try(tables, edges, bwInt(-128)); !ok || got != -1<<63 {
		t.Fatalf("wrong signed endpoint (%d,%v)", got, ok)
	}
	if got, ok := Try(tables, edges, bwInt(128)); ok || got != 0 {
		t.Fatalf("positive 2^63 must decline, got (%d,%v)", got, ok)
	}
	for i := range edges {
		edges[i].Op = "=="
	}
	// Exactly half of every child table is admissible per parent.
	if got, ok := Try(tables, edges, bwInt(1)); !ok || got != 1<<49 {
		t.Fatalf("wrong high fanout count (%d,%v)", got, ok)
	}
}
