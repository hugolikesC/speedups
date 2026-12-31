package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func asInt(v int64) *Expr  { return &Expr{Op: "int", Value: v} }
func asCol(t, f int) *Expr { return &Expr{Op: "col", Table: t, Field: f} }
func asBin(op string, left, right *Expr) *Expr {
	return &Expr{Op: op, L: left, R: right}
}

func asPower(x *Expr, n int) *Expr {
	if n == 1 {
		return x
	}
	return asBin("*", asPower(x, n/2), asPower(x, n-n/2))
}

func asMatch(x int64, op string, y int64) bool {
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
	panic("invalid edge")
}

// Interpret the original syntax directly on one physical selection.
func asEval(e *Expr, rows []Row) *big.Int {
	switch e.Op {
	case "int":
		return big.NewInt(e.Value)
	case "col":
		return big.NewInt(rows[e.Table][e.Field])
	}
	l, r := asEval(e.L, rows), asEval(e.R, rows)
	switch e.Op {
	case "+":
		return l.Add(l, r)
	case "-":
		return l.Sub(l, r)
	case "*":
		return l.Mul(l, r)
	}
	panic("invalid expression")
}

func asOracle(tables [][]Row, edges []Edge, e *Expr) *big.Int {
	chosen := make([]Row, len(tables))
	total := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(tables) {
			total.Add(total, asEval(e, chosen))
			return
		}
		for _, row := range tables[i] {
			if i > 0 {
				edge := edges[i-1]
				if !asMatch(chosen[edge.Parent][edge.Left], edge.Op, row[edge.Right]) {
					continue
				}
			}
			chosen[i] = row
			visit(i + 1)
		}
	}
	visit(0)
	return total
}

func asCheck(t *testing.T, id int, tables [][]Row, edges []Edge, e *Expr) {
	t.Helper()
	want := asOracle(tables, edges, e)
	if got := Solve(tables, edges, e); got == nil || got.Cmp(want) != 0 {
		t.Fatalf("case %d, edges %v, rows %v, got %v, want %v", id, edges, tables, got, want)
	}
}

func asTree(r *rand.Rand, n, depth int) *Expr {
	if depth == 0 || r.Intn(6) == 0 {
		if r.Intn(4) == 0 {
			return asInt(int64(r.Intn(15) - 7))
		}
		return asCol(r.Intn(n), r.Intn(4))
	}
	op := [...]string{"+", "-", "*"}[r.Intn(3)]
	return asBin(op, asTree(r, n, depth-1), asTree(r, n, depth-1))
}

func TestASRandom(t *testing.T) {
	r := rand.New(rand.NewSource(380031))
	ops := [...]string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for k := 0; k < 512; k++ {
		n := 1 + r.Intn(8)
		width := 3
		if n > 5 {
			width = 2
		}
		tables := make([][]Row, n)
		edges := make([]Edge, n-1)
		for i := range tables {
			rows := make([]Row, 1+r.Intn(width))
			for j := range rows {
				for f := range rows[j] {
					rows[j][f] = int64(r.Intn(11) - 5)
					if j > 0 && r.Intn(10) == 0 {
						rows[j][f] = int64(2*r.Intn(2)-1) * 1000000
					}
				}
			}
			if i > 0 {
				edge := Edge{Parent: r.Intn(i), Left: r.Intn(4), Op: ops[(k+i)%len(ops)], Right: r.Intn(4)}
				edges[i-1] = edge
				// Plant one matching selection on most trials. Other trials
				// leave the signs and comparisons entirely unconstrained.
				if k%4 != 0 {
					v := tables[edge.Parent][0][edge.Left]
					switch edge.Op {
					case "==", "<=", ">=":
						rows[0][edge.Right] = v
					case ">", "!=":
						rows[0][edge.Right] = v - 1
					case "<":
						rows[0][edge.Right] = v + 1
					}
				}
			}
			if len(rows) > 1 && r.Intn(4) == 0 {
				rows[len(rows)-1] = rows[0]
			}
			tables[i] = rows
		}
		for _, rows := range tables {
			r.Shuffle(len(rows), func(i, j int) { rows[i], rows[j] = rows[j], rows[i] })
		}
		if k%23 == 0 {
			tables[r.Intn(n)] = []Row{}
		}
		x, y := asCol(r.Intn(n), r.Intn(4)), asCol(r.Intn(n), r.Intn(4))
		var e *Expr
		switch k % 9 {
		case 0:
			e = asInt(-3)
		case 1:
			e = asBin("*", asPower(x, 2), y)
		case 2:
			e = asBin("*", asBin("+", x, y), asBin("-", x, y))
		case 3:
			e = asBin("-", asBin("*", x, y), asBin("*", y, x))
		case 4:
			e = asBin("*", asPower(asInt(-1000000), 5), asBin("-", x, y))
		case 5:
			e = asBin("+", asPower(x, 11), asPower(y, 8))
		default:
			e = asTree(r, n, 3)
		}
		asCheck(t, k, tables, edges, e)
	}
}

func TestASBoundaries(t *testing.T) {
	keys := [][]int64{
		{-1000000, 0, 0, 2, 5, 1000000},
		{-5, 0, 2, 2, 10},
		{-2, 1, 4}, {0, 0}, {1000000}, {-1000000}, {5, 6, 7},
	}
	records := func(values []int64) []Row {
		rows := make([]Row, len(values))
		for i, x := range values {
			rows[i] = Row{x, int64(i) - 2, x, 3 - 2*int64(i)}
		}
		return rows
	}
	a, b := asCol(0, 1), asCol(1, 3)
	e := asBin("+", asBin("*", a, b), asBin("-", asCol(0, 0), asCol(1, 2)))
	for i, left := range keys {
		for j, right := range keys {
			tables := [][]Row{records(left), records(right)}
			for _, op := range []string{"==", "!=", "<", "<=", ">", ">=", "*"} {
				edges := []Edge{{Parent: 0, Left: 0, Op: op, Right: 2}}
				asCheck(t, i*len(keys)+j, tables, edges, e)
				asCheck(t, i*len(keys)+j, tables, edges, asInt(1))
			}
		}
	}
}

func TestASSubtrees(t *testing.T) {
	tables := [][]Row{
		{{0, 3, 2, 4}, {1, 4, -2, 1}, {1, 4, -2, 1}, {2, 3, 1, -6}},
		{{0, 3, -2, 1000000}, {1, 2, 1, -5}, {2, -3, -1, -1000000}},
		{{2, -1, 8, 2}, {1, 3, 1, 5}, {0, 1, 4, -6}},
		{{0, 1, 3, 2}, {3, -2, 7, 3}, {2, 5, 1, -1}},
		{{0, 2, 3, 3}, {0, 2, 3, 3}},
	}
	edges := []Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}, {Parent: 0, Left: 0, Op: "<=", Right: 0}, {Parent: 1, Left: 1, Op: "!=", Right: 0}, {Parent: 2, Left: 0, Op: ">", Right: 0}}
	// Six independently chosen pairs of fields give 64 terms. Some
	// terms need only counts in branches used by their neighbors.
	e := asInt(1)
	for i := 0; i < 6; i++ {
		e = asBin("*", e, asBin("+", asCol(i/4, i%4), asCol(2+i/4, i%4)))
	}
	asCheck(t, 0, tables, edges, e)
	// A zero weighted subtotal must not suppress a count for the next term.
	asCheck(t, 1, [][]Row{{{1}, {2}}, {{1, -4}, {1, 4}, {2, 0}}},
		[]Edge{{Parent: 0, Left: 0, Op: "==", Right: 0}}, asBin("+", asCol(1, 1), asCol(0, 0)))

	// First, middle and last values agree. The two filters together
	// leave just the interior outlier, with two copies of one child.
	asCheck(t, 2, [][]Row{
		{{1, 0}, {2, 19}, {3, 0}, {4, 0}, {5, 0}},
		{{1}, {1}}, {{3}},
	}, []Edge{{Parent: 0, Left: 0, Op: ">", Right: 0}, {Parent: 0, Left: 0, Op: "<", Right: 0}}, asCol(0, 1))
}

func TestASWide(t *testing.T) {
	rows := [][]Row{{{-1000000}, {1000000}, {1}}}
	x := asCol(0, 0)
	asCheck(t, 0, rows, nil, asPower(x, 48))
	asCheck(t, 1, rows, nil, asBin("-", asPower(x, 47), asInt(1)))
	min := asBin("*", asInt(-32768), asPower(asInt(65536), 3))
	one := [][]Row{{{1}}}
	asCheck(t, 2, one, nil, min)
	asCheck(t, 3, one, nil, asBin("*", min, asInt(-1)))
	asCheck(t, 4, one, nil, asBin("-", min, asInt(1)))
	asCheck(t, 5, one, nil, asBin("-", asInt(0), min))
	asCheck(t, 6, rows, nil, asBin("*", asPower(asInt(-1000000), 7),
		asBin("+", asBin("*", x, asInt(-9)), asBin("-", asInt(4), x))))

	// The total fits a signed word. Removing the matching key from
	// that total gives 2^63 or -2^63-1 in the first bucket.
	parents := []Row{{0, 1}, {1}, {2}, {3}}
	children := []Row{{0, -1, 1}, {1, 65536, 16384}, {2, 65536, 16384}, {3}}
	edges := []Edge{{Parent: 0, Left: 0, Op: "!=", Right: 0}}
	e := asBin("*", asCol(0, 1), asBin("*", asPower(asCol(1, 1), 3), asCol(1, 2)))
	asCheck(t, 7, [][]Row{parents, children}, edges, e)
	children = []Row{{0, 1, 1}, {1, -65536, 16384}, {2, -65536, 16384}, {3, -1, 1}}
	asCheck(t, 8, [][]Row{parents, children}, edges, e)
}

func TestASHugeProduct(t *testing.T) {
	// The eight bindings are independent even when they share backing rows.
	rows := make([]Row, 1<<14)
	for i := range rows {
		rows[i] = Row{int64(i), 2 - 7*int64(i%2)}
	}
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	e := asCol(0, 1)
	for i := range tables {
		tables[i] = rows
		if i > 0 {
			edges[i-1] = Edge{Parent: i - 1, Left: 0, Op: "*", Right: 0}
			e = asBin("*", e, asCol(i, 1))
		}
	}
	want := new(big.Int).Lsh(big.NewInt(-7), 112)
	got := Solve(tables, edges, asInt(-7))
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("constant product got %v, want %v", got, want)
	}
	got.SetInt64(1)
	if again := Solve(tables, edges, asInt(-7)); again == nil || again.Cmp(want) != 0 || got.Int64() != 1 {
		t.Fatalf("independent results got %v and %v, want 1 and %v", got, again, want)
	}
	want.Exp(big.NewInt(-3*8192), big.NewInt(8), nil)
	got = Solve(tables, edges, e)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("weighted product got %v, want %v", got, want)
	}
	// Exactly 16384 distinct common keys exercise the final bucket.
	for _, op := range []string{"==", "<="} {
		count := int64(len(rows))
		if op == "<=" {
			count = count * (count + 1) / 2
		}
		got = Solve(tables[:2], []Edge{{Parent: 0, Left: 0, Op: op, Right: 0}}, asInt(1))
		if got == nil || got.Cmp(big.NewInt(count)) != 0 {
			t.Fatalf("maximal %s index got %v, want %d", op, got, count)
		}
	}
	for i, row := range rows {
		if row != (Row{int64(i), 2 - 7*int64(i%2)}) {
			t.Fatalf("changed row %d", i)
		}
	}
}
