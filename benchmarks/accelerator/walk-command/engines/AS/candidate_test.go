package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

func asBatch(t *testing.T, next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	t.Helper()
	beforeNext, beforeCost, beforeQueries := slices.Clone(next), slices.Clone(cost), slices.Clone(queries)
	states, totals := Solve(next, cost, queries)
	if !slices.Equal(next, beforeNext) || !slices.Equal(cost, beforeCost) || !slices.Equal(queries, beforeQueries) {
		t.Fatal("input changed")
	}
	if len(states) != len(queries) || len(totals) != len(queries) {
		t.Fatal("incorrect result length")
	}
	seen := make(map[*big.Int]bool, len(totals))
	for _, v := range totals {
		if v == nil || seen[v] {
			t.Fatal("nil or shared total")
		}
		seen[v] = true
	}
	return states, totals
}

// Literal tests deliberately take every step. Their sums fit within
// 256 times the maximum magnitude of one cost.
func asLiteral(t *testing.T, next []int, cost []int64, queries [][2]int64) {
	t.Helper()
	states, totals := asBatch(t, next, cost, queries)
	for i, q := range queries {
		x := int(q[0])
		var total int64
		if q[1] > 256 {
			t.Fatal("literal test exceeds step budget")
		}
		for k := int64(0); k < q[1]; k++ {
			total += cost[x]
			x = next[x]
		}
		if states[i] != x || !totals[i].IsInt64() || totals[i].Int64() != total {
			t.Fatalf("query %v gave (%d,%v), want (%d,%d)", q, states[i], totals[i], x, total)
		}
	}
}

func TestSeededRoutes(t *testing.T) {
	r := rand.New(rand.NewSource(78123))
	for test := 0; test < 440; test++ {
		n := 1 + r.Intn(32)
		next := make([]int, n)
		cost := make([]int64, n)
		for i := 0; i < n; i++ {
			switch test % 5 {
			case 0:
				next[i] = (i + 1) % n
			case 1:
				next[i] = i / 2
			case 2:
				next[i] = r.Intn(i + 1)
			default:
				next[i] = r.Intn(n)
			}
			cost[i] = int64(r.Intn(2000001) - 1000000)
			if test%11 == 0 {
				cost[i] = 0
			}
		}
		qs := make([][2]int64, 32)
		for i := range qs {
			steps := r.Intn(257)
			if i < 8 {
				steps = i
			}
			qs[i] = [2]int64{int64(r.Intn(n)), int64(steps)}
		}
		qs[31] = qs[15]
		asLiteral(t, next, cost, qs)
	}
}

func TestShortAndEmpty(t *testing.T) {
	asLiteral(t, []int{0}, []int64{-1}, nil)
	next := []int{0, 0, 3, 2, 3, 6, 7, 5, 6, 8}
	cost := []int64{-4, 8, 9, -11, 13, 4, -8, 4, -12, 0}
	var qs [][2]int64
	for i := range next {
		for _, k := range []int64{0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 99, 256} {
			qs = append(qs, [2]int64{int64(i), k})
		}
	}
	asLiteral(t, next, cost, qs)
}

func TestSignedCarries(t *testing.T) {
	// One lap costs +/- 2^19. The first two queries subtract one
	// from 2^64 or carry across it. Other tails reverse or cancel the sign.
	const turns int64 = 1 << 45
	const horizon int64 = 1_000_000_000_000_000
	next := []int{1, 2, 0, 0, 3, 5, 7, 6, 5}
	qs := [][2]int64{
		{0, 3*turns + 1}, {0, 3*(turns-1) + 2}, {3, 4}, {4, 5}, {0, 3*turns + 1},
		{5, horizon}, {6, horizon - 1}, {8, horizon}, {5, horizon},
	}
	for _, sign := range []int64{-1, 1} {
		cost := []int64{-1, 700000, -175711, -1000000, 475712, 1000000, 900000, 800000, -19}
		for i := range cost {
			cost[i] *= sign
		}
		states, totals := asBatch(t, next, cost, qs)
		boundary := new(big.Int).Lsh(big.NewInt(1), 64)
		want := []*big.Int{
			new(big.Int).Sub(boundary, big.NewInt(1)),
			new(big.Int).Add(boundary, big.NewInt(700000-1-524288)),
			big.NewInt(-475712), new(big.Int),
			new(big.Int).Sub(boundary, big.NewInt(1)),
			new(big.Int).Mul(big.NewInt(horizon), big.NewInt(1000000)),
			new(big.Int).Mul(big.NewInt(horizon/2-1), big.NewInt(1700000)),
			new(big.Int).Mul(big.NewInt(horizon-1), big.NewInt(1000000)),
			new(big.Int).Mul(big.NewInt(horizon), big.NewInt(1000000)),
		}
		want[6].Add(want[6], big.NewInt(900000))
		want[7].Sub(want[7], big.NewInt(19))
		targets := []int{1, 2, 0, 0, 1, 5, 7, 5, 5}
		for i, w := range want {
			w.Mul(w, big.NewInt(sign))
			if states[i] != targets[i] || totals[i].Cmp(w) != 0 {
				t.Fatalf("sign %d query %v got (%d,%v), want (%d,%v)", sign, qs[i], states[i], totals[i], targets[i], w)
			}
		}
		totals[0].SetInt64(123)
		totals[5].Neg(totals[5])
		if totals[4].Cmp(want[4]) != 0 || totals[8].Cmp(want[8]) != 0 {
			t.Fatal("duplicate replies share storage")
		}
	}
}

func TestLongMergedPaths(t *testing.T) {
	// Ten thousand additional starts feed one long countdown to a self-loop.
	const n = 20000
	const split = n / 2
	next := make([]int, n)
	cost := make([]int64, n)
	queries := make([][2]int64, n)
	for i := 0; i < n; i++ {
		if i == 0 {
			cost[i] = -1000000
		} else if i < split {
			next[i] = i - 1
			cost[i] = int64(i)
		} else {
			next[i] = split - 1
			cost[i] = -int64(i)
		}
		depth := int64(min(i, split))
		steps := []int64{depth / 2, depth, depth + 1, 1_000_000_000_000_000 - int64(i)}
		queries[n-1-i] = [2]int64{int64(i), steps[i%4]}
	}
	states, totals := asBatch(t, next, cost, queries)
	for i, q := range queries {
		x, k := q[0], q[1]
		var partial int64
		if x >= split && k > 0 {
			partial = -x
			k--
			x = split - 1
		}
		take := min(x, k)
		partial += take * (2*x - take + 1) / 2
		x -= take
		want := new(big.Int).Mul(big.NewInt(k-take), big.NewInt(-1000000))
		want.Add(want, big.NewInt(partial))
		if states[i] != int(x) || totals[i].Cmp(want) != 0 {
			t.Fatalf("countdown query %v got (%d,%v), want (%d,%v)", q, states[i], totals[i], x, want)
		}
	}
}

func TestLongAlternatingCycle(t *testing.T) {
	const n = 20000
	next := make([]int, n)
	cost := make([]int64, n)
	qs := make([][2]int64, n)
	for i := 0; i < n; i++ {
		next[i] = (i + 1) % n
		cost[i] = int64(1-2*(i%2)) * 999999
		qs[i] = [2]int64{int64(i), 1_000_000_000_000_000 - int64(3*i)}
	}
	states, totals := asBatch(t, next, cost, qs)
	for i, q := range qs {
		target := int((q[0] + q[1]) % n)
		want := cost[i] * (q[1] & 1)
		if states[i] != target || !totals[i].IsInt64() || totals[i].Int64() != want {
			t.Fatalf("alternating cycle query %v", q)
		}
	}
}

func TestSparseBoundaries(t *testing.T) {
	const n = 8192
	next := make([]int, n)
	cost := make([]int64, n)
	for i := 0; i < n; i++ {
		next[i] = (i + 1) % n
		cost[i] = int64(2*i - 300)
	}
	next[35] = 19
	// Two 64-step requests exactly fit the local comparison budget.
	// One encounters a repeat and one ends on a long unique path.
	asLiteral(t, next, cost, [][2]int64{{0, 64}, {1000, 64}})
	asLiteral(t, next, cost, [][2]int64{{0, 65}, {1000, 65}})
	next[2] = 0
	asLiteral(t, next, cost, [][2]int64{{0, 4}, {0, 63}, {0, 21}})
}

func TestRotatedCycleTotals(t *testing.T) {
	// Every entry angle of a mixed-sign cycle. Walk one lap per reference
	// answer and record the requested residual position during that lap.
	next := []int{4, 6, 5, 1, 3, 0, 2}
	costs := []int64{900000, -400005, 800007, 300003, -17, -21, 700009}
	var qs [][2]int64
	for start := range next {
		for delta := 0; delta < len(next); delta++ {
			qs = append(qs, [2]int64{int64(start), 1_000_000_000_000_000 - int64(delta)})
		}
	}
	for pass := 0; pass < 2; pass++ {
		states, totals := asBatch(t, next, costs, qs)
		for i, q := range qs {
			full, partial := q[1]/7, q[1]%7
			v := int(q[0])
			var lap, tail int64
			var target int
			for step := int64(0); step < 7; step++ {
				if step == partial {
					target = v
					tail = lap
				}
				lap += costs[v]
				v = next[v]
			}
			want := new(big.Int).Mul(big.NewInt(full), big.NewInt(lap))
			want.Add(want, big.NewInt(tail))
			if states[i] != target || totals[i].Cmp(want) != 0 {
				t.Fatalf("rotated cycle query %v gave (%d,%v), want (%d,%v)", q, states[i], totals[i], target, want)
			}
		}
		for i := range costs {
			costs[i] = -costs[i]
		}
	}
}
