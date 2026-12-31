package engine

import (
	"math/big"
	"math/rand"
	"testing"
)

func anInt(v int64) *Expr {
	return &Expr{Op: "int", Value: v}
}

func anCol(t, field int) *Expr {
	return &Expr{Op: "col", Table: t, Field: field}
}

func anBinary(op string, a, b *Expr) *Expr {
	return &Expr{Op: op, L: a, R: b}
}

func anAccept(v int64, op string, w int64) bool {
	switch op {
	case "*":
		return true
	case "==":
		return v == w
	case "!=":
		return v != w
	case "<":
		return v < w
	case "<=":
		return v <= w
	case ">":
		return v > w
	case ">=":
		return v >= w
	}
	panic("bad relation")
}

func anValue(e *Expr, chosen []Row) *big.Int {
	if e.Op == "int" {
		return big.NewInt(e.Value)
	}
	if e.Op == "col" {
		return big.NewInt(chosen[e.Table][e.Field])
	}
	x := anValue(e.L, chosen)
	y := anValue(e.R, chosen)
	switch e.Op {
	case "+":
		return x.Add(x, y)
	case "-":
		return x.Sub(x, y)
	case "*":
		return x.Mul(x, y)
	}
	panic("bad expression")
}

// Literal nested loops on small inputs, with no polynomial distribution.
func anBrute(tables [][]Row, edges []Edge, e *Expr) *big.Int {
	chosen := make([]Row, len(tables))
	answer := new(big.Int)
	var visit func(int)
	visit = func(i int) {
		if i == len(tables) {
			answer.Add(answer, anValue(e, chosen))
			return
		}
		for _, r := range tables[i] {
			if i > 0 {
				edge := edges[i-1]
				if !anAccept(chosen[edge.Parent][edge.Left], edge.Op, r[edge.Right]) {
					continue
				}
			}
			chosen[i] = r
			visit(i + 1)
		}
	}
	visit(0)
	return answer
}

func anCompare(t *testing.T, tables [][]Row, edges []Edge, expr *Expr) {
	t.Helper()
	want := anBrute(tables, edges, expr)
	got := Solve(tables, edges, expr)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("got %v, want %v for rows %v and edges %v", got, want, tables, edges)
	}
}

func anRandomExpr(rng *rand.Rand, n, depth int) *Expr {
	if depth == 0 || rng.Intn(5) == 0 {
		if rng.Intn(4) == 0 {
			return anInt(int64(rng.Intn(13) - 6))
		}
		return anCol(rng.Intn(n), rng.Intn(4))
	}
	op := []string{"+", "-", "*", "*"}[rng.Intn(4)]
	a := anRandomExpr(rng, n, depth-1)
	if rng.Intn(5) == 0 {
		return anBinary(op, a, a)
	}
	return anBinary(op, a, anRandomExpr(rng, n, depth-1))
}

func TestANRandomTrees(t *testing.T) {
	rng := rand.New(rand.NewSource(2780421))
	ops := []string{"==", "!=", "<", "<=", ">", ">=", "*"}
	values := []int64{-1000000, -3, -1, 0, 0, 1, 2, 4, 1000000}
	for trial := 0; trial < 420; trial++ {
		n := 1 + rng.Intn(8)
		tables := make([][]Row, n)
		edges := make([]Edge, n-1)
		for i := range tables {
			length := 1 + rng.Intn(2)
			if n <= 4 {
				length += rng.Intn(3)
			}
			rows := make([]Row, length)
			for j := range rows {
				if j != 0 && rng.Intn(3) == 0 {
					rows[j] = rows[0]
				} else {
					for k := range rows[j] {
						rows[j][k] = values[rng.Intn(len(values))]
					}
				}
			}
			tables[i] = rows
			if i > 0 {
				parent := rng.Intn(i)
				if trial%4 == 0 {
					parent = 0
				} else if trial%4 == 1 {
					parent = i - 1
				}
				edges[i-1] = Edge{Parent: parent, Left: rng.Intn(4), Op: ops[rng.Intn(len(ops))], Right: rng.Intn(4)}
			}
		}
		if trial%13 == 0 {
			tables[rng.Intn(n)] = nil
		}
		e := anRandomExpr(rng, n, 3)
		x := anCol(rng.Intn(n), rng.Intn(4))
		switch trial % 7 {
		case 0:
			e = anBinary("*", x, x)
		case 1:
			e = anBinary("-", anBinary("+", e, x), e)
		case 2:
			e = anBinary("*", e, anBinary("-", x, anInt(3)))
		case 3:
			e = anInt(-7)
		}
		anCompare(t, tables, edges, e)
	}
}

func TestANProjectionEdges(t *testing.T) {
	a := []Row{{-4, 2, 5, 1}, {0, 4, 2, 1}, {1, -3, 1, 0}, {4, 2, 0, -1}}
	b := []Row{{1, 0, 8, -2}, {1, 0, 8, -2}, {-1, -1, 9, 3}, {3, 1, 6, 4}}
	c := []Row{{0, 1, 7, 2}, {1, 3, 1, -7}, {1, 4, 0, 3}}
	x, y, z := anCol(0, 2), anCol(1, 3), anCol(2, 1)
	e := anBinary("+", anBinary("*", x, anBinary("-", y, z)), anBinary("*", y, y))
	ops := []string{"==", "!=", "<", "<=", ">", ">=", "*"}
	for _, op := range ops {
		for _, next := range ops {
			edges := []Edge{{Parent: 0, Left: 0, Op: op, Right: 0}, {Parent: 1, Left: 1, Op: next, Right: 0}}
			anCompare(t, [][]Row{a, b, c}, edges, e)
			anCompare(t, [][]Row{b, a, c}, edges, anInt(1))
			// A fixed first key can filter the middle table before the
			// final edge is planned.
			anCompare(t, [][]Row{a[1:2], b, c}, edges, e)
		}
	}
	// The zero-weight child ends the middle term early. The next term
	// still needs the changed field on a different branch.
	zeros := []Row{{5, 1, 1, -3}, {5, 1, 1, 3}}
	p := anCol(2, 3)
	formula := anBinary("+", x, anBinary("*", y, p))
	formula = anBinary("+", formula, y)
	links := []Edge{{Parent: 0, Left: 0, Op: ">=", Right: 1}, {Parent: 0, Op: "*"}}
	anCompare(t, [][]Row{a, b, zeros}, links, formula)
}

func TestANRootMultiplicity(t *testing.T) {
	root := make([]Row, 96)
	for i := range root {
		root[i] = Row{int64(i), int64(i%3) - 1, int64(3 * i), -int64(i)}
	}
	child := []Row{{0, 7, 8, 4}, {2, 3, 1, 9}, {0, 7, 8, 4}}
	edges := []Edge{{Parent: 0, Left: 1, Op: "<=", Right: 0}}
	e := anBinary("+", anCol(0, 1), anCol(1, 2))
	anCompare(t, [][]Row{root, child}, edges, e)
	x := anCol(0, 1)
	anCompare(t, [][]Row{root}, nil, anBinary("+", anBinary("*", x, x), anInt(2)))
	// A second observed root field precludes coalescing by the join key.
	anCompare(t, [][]Row{root, child}, edges, anBinary("-", e, anCol(0, 3)))
}

func TestANBigIntermediates(t *testing.T) {
	rows := []Row{{32768, 1, 2, 3}, {-32768, 2, -2, 5}}
	x := anCol(0, 0)
	square := anBinary("*", x, x)
	fourth := anBinary("*", square, square)
	low := anBinary("*", fourth, anInt(-8))
	// Each low is exactly the smallest signed 64-bit integer.
	anCompare(t, [][]Row{rows[:1]}, nil, low)
	anCompare(t, [][]Row{rows}, nil, low)
	anCompare(t, [][]Row{rows}, nil, anBinary("*", low, anInt(-1)))
	anCompare(t, [][]Row{rows}, nil, anBinary("-", low, anInt(1)))
	anCompare(t, [][]Row{rows}, nil, anBinary("-", anInt(0), low))

	// The three buckets sum to zero. Excluding the first bucket requires
	// subtracting the most negative int64 from zero, yielding positive 2^63.
	child := []Row{{0, 32768, -8}, {1, 32768, 4}, {2, 32768, 4}}
	base := anCol(1, 1)
	pair := anBinary("*", base, base)
	weighted := anBinary("*", anBinary("*", pair, pair), anCol(1, 2))
	for _, op := range []string{"!=", "<", ">="} {
		anCompare(t, [][]Row{{{0}, {3}}, child}, []Edge{{Op: op}}, weighted)
	}

	// Build the largest coefficient tree with 48 leaves, balanced to keep
	// depth small. Also exercise the largest legal exponent in the last field.
	for _, leaf := range []*Expr{anInt(-1000000), anCol(0, 3)} {
		factors := make([]*Expr, 48)
		for i := range factors {
			factors[i] = leaf
		}
		for len(factors) > 1 {
			next := make([]*Expr, 0, (len(factors)+1)/2)
			for i := 0; i < len(factors); i += 2 {
				part := factors[i]
				if i+1 < len(factors) {
					part = anBinary("*", part, factors[i+1])
				}
				next = append(next, part)
			}
			factors = next
		}
		anCompare(t, [][]Row{{{0, 0, 0, -1000000}}}, nil, factors[0])
	}

	// The odd power vanishes in one key bucket and survives in another.
	probes := []Row{{0, -1}, {0, 0}, {0, 1}, {0, 3}, {0, 4}}
	large := []Row{{0, 0, 0, 1000000}, {0, 0, 0, -1000000}, {3, 0, 0, -1000000}}
	fifth := anCol(1, 3)
	for i := 1; i < 5; i++ {
		fifth = anBinary("*", fifth, anCol(1, 3))
	}
	for _, op := range []string{"!=", "<", "<=", ">", ">=", "=="} {
		e := anBinary("+", fifth, anCol(0, 1))
		anCompare(t, [][]Row{probes, large}, []Edge{{Parent: 0, Left: 1, Op: op, Right: 0}}, e)
	}
}

func TestANExpansionLimit(t *testing.T) {
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	e := anCol(0, 2)
	for i := range tables {
		tables[i] = []Row{{1, -2, 5, 3}, {2, 4, 6, -1}}
		if i > 0 {
			edges[i-1] = Edge{Parent: 0, Left: 0, Op: "<=", Right: 0}
		}
		if i >= 1 && i <= 6 {
			e = anBinary("*", e, anBinary("+", anCol(i, 1), anCol(i, 3)))
		}
	}
	anCompare(t, tables, edges, e)
}

func TestANHugeProduct(t *testing.T) {
	// Only 16384 input rows are stored. Each of the eight independent
	// choices contributes a factor of 2^14 to the number of selections.
	rows := make([]Row, 16384)
	tables := make([][]Row, 8)
	edges := make([]Edge, 7)
	for i := range tables {
		tables[i] = rows
		if i > 0 {
			edges[i-1] = Edge{Parent: i - 1, Op: "*"}
		}
	}
	want := new(big.Int).Lsh(big.NewInt(-7), 112)
	got := Solve(tables, edges, anInt(-7))
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("huge independent product got %v, want %v", got, want)
	}
	got.SetInt64(0)
	again := Solve(tables, edges, anInt(-7))
	if again == nil || again.Cmp(want) != 0 {
		t.Fatal("returned result was shared between calls")
	}

	// Two dense equality classes have 256 choices per table apiece.
	for i := 0; i < 512; i++ {
		if i%2 == 0 {
			rows[i] = Row{0, -3, 0, 0}
		} else {
			rows[i] = Row{1, 2, 0, 0}
		}
	}
	for i := range tables {
		tables[i] = rows[:512]
		if i > 0 {
			edges[i-1] = Edge{Parent: 0, Op: "=="}
		}
	}
	e := anBinary("*", anCol(0, 1), anCol(7, 1))
	want = new(big.Int).Lsh(big.NewInt(9+4), 64)
	got = Solve(tables, edges, e)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("dense equality got %v, want %v", got, want)
	}
}
