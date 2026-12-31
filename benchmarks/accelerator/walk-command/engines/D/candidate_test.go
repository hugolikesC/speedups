package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

func checkedSolve(t *testing.T, next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	t.Helper()
	beforeNext, beforeCost, beforeJobs := slices.Clone(next), slices.Clone(cost), slices.Clone(queries)
	end, sums := Solve(next, cost, queries)
	if !slices.Equal(next, beforeNext) || !slices.Equal(cost, beforeCost) || !slices.Equal(queries, beforeJobs) {
		t.Fatal("modified an input slice")
	}
	if len(end) != len(queries) || len(sums) != len(queries) {
		t.Fatal("wrong result lengths")
	}
	seen := make(map[*big.Int]bool, len(queries))
	for i, sum := range sums {
		if sum == nil || seen[sum] {
			t.Fatalf("missing or aliased sum for query %d", i)
		}
		seen[sum] = true
	}
	return end, sums
}

func TestLiteralBatches(t *testing.T) {
	checkedSolve(t, []int{0}, []int64{3}, nil)
	for seed := int64(0); seed < 512; seed++ {
		rng := rand.New(rand.NewSource(seed))
		n := 1 + rng.Intn(37)
		next := make([]int, n)
		cost := make([]int64, n)
		for i := range next {
			next[i] = rng.Intn(n)
			cost[i] = int64(rng.Intn(2_000_001)) - 1_000_000
		}
		queries := make([][2]int64, 36)
		for i := range queries {
			queries[i] = [2]int64{int64(rng.Intn(n)), int64(rng.Intn(121))}
		}
		queries[0][1], queries[1][1], queries[2][1] = 0, 1, 2
		queries[35] = queries[3]
		end, sums := checkedSolve(t, next, cost, queries)
		for i, q := range queries {
			v, sum := int(q[0]), int64(0)
			for j := int64(0); j < q[1]; j++ {
				sum += cost[v]
				v = next[v]
			}
			if end[i] != v || sums[i].Cmp(big.NewInt(sum)) != 0 {
				t.Fatalf("seed %d query %d %v got (%d,%v), want (%d,%d)", seed, i, q, end[i], sums[i], v, sum)
			}
		}
	}
}

func TestSignedRings(t *testing.T) {
	const m int64 = 1_000_000
	const horizon int64 = 1_000_000_000_000_000
	// Alternating signs test cancellation and sign changes in partial laps.
	// Two uniform rings reach exactly 10^21 and -10^21.
	cost := []int64{
		m, m, m, -m, -m, -m,
		-m, 1, m, m, -1, -m,
		m, -m, 0, -m, m, m, m, -m, -m,
	}
	next := make([]int, len(cost))
	var queries [][2]int64
	for x := range next {
		next[x] = 3*(x/3) + (x+1)%3
		for _, ticks := range []int64{3, 4, 5, 6, horizon - 2, horizon - 1, horizon} {
			queries = append(queries, [2]int64{int64(x), ticks})
		}
	}
	end, sums := checkedSolve(t, next, cost, queries)
	for i, q := range queries {
		x := int(q[0])
		lap := cost[x] + cost[next[x]] + cost[next[next[x]]]
		want := new(big.Int).Mul(big.NewInt(lap), big.NewInt(q[1]/3))
		for j := int64(0); j < q[1]%3; j++ {
			want.Add(want, big.NewInt(cost[x]))
			x = next[x]
		}
		if end[i] != x || sums[i].Cmp(want) != 0 {
			t.Fatalf("ring query %v got (%d,%v), want (%d,%v)", q, end[i], sums[i], x, want)
		}
	}
	if sums[6].IsInt64() || sums[6].Sign() != 1 || sums[27].IsInt64() || sums[27].Sign() != -1 {
		t.Fatal("signed wide cases did not exceed both int64 limits")
	}
}

func TestCarryBorrowAndDuplicates(t *testing.T) {
	const m int64 = 1_000_000
	const turns int64 = 18_446_744_073_709 // floor(2^64 / m)
	next := []int{1, 1, 3, 3, 5, 5, 7, 7}
	cost := []int64{-m, m, m, -m, m, m, -m, -m}
	var queries [][2]int64
	for x := range next {
		for k := turns - 1; k <= turns+2; k++ {
			queries = append(queries, [2]int64{int64(x), k + 1})
		}
	}
	queries = append(queries, queries[3], [2]int64{0, 0}, [2]int64{0, 0})
	end, sums := checkedSolve(t, next, cost, queries)
	for i, q := range queries {
		x := int(q[0])
		want := new(big.Int)
		if q[1] > 0 {
			want.Mul(big.NewInt(q[1]-1), big.NewInt(cost[next[x]]))
			want.Add(want, big.NewInt(cost[x]))
			x = next[x]
		}
		if end[i] != x || sums[i].Cmp(want) != 0 {
			t.Fatalf("word boundary query %v got (%d,%v), want (%d,%v)", q, end[i], sums[i], x, want)
		}
	}
	copyOfSum := new(big.Int).Set(sums[3])
	sums[3].SetInt64(99)
	sums[len(sums)-1].SetInt64(7)
	if sums[len(sums)-3].Cmp(copyOfSum) != 0 || sums[len(sums)-2].Sign() != 0 {
		t.Fatal("changing one result altered another")
	}
	_, fresh := checkedSolve(t, next, cost, queries)
	if fresh[3].Cmp(copyOfSum) != 0 || sums[3].Int64() != 99 {
		t.Fatal("results were reused between calls")
	}
}

func TestMergingPaths(t *testing.T) {
	const n = 20_000
	const trunk = n / 2
	const horizon int64 = 1_000_000_000_000_000
	next, cost := make([]int, n), make([]int64, n)
	cost[0] = -1_000_000
	for v := 1; v < trunk; v++ {
		next[v], cost[v] = v-1, int64(2*v-1)
	}
	// Ten thousand distinct starts enter the same descending path.
	for v := trunk; v < n; v++ {
		next[v], cost[v] = trunk-1, -int64(v+3)
	}
	queries := make([][2]int64, n)
	for i := range queries {
		x := int64(n - 1 - i)
		depth := min(x, int64(trunk))
		durations := [...]int64{depth / 2, depth, depth + 1, horizon - int64(i), 123, max(0, depth-1)}
		queries[i] = [2]int64{x, durations[i%len(durations)]}
	}
	end, sums := checkedSolve(t, next, cost, queries)
	for i, q := range queries {
		x, remaining := q[0], q[1]
		var entry int64
		if x >= trunk && remaining > 0 {
			entry = -(x + 3)
			x, remaining = trunk-1, remaining-1
		}
		// Odd departure costs telescope to a difference of squares.
		target := max(0, x-remaining)
		wait := max(0, remaining-x)
		want := new(big.Int).Mul(big.NewInt(wait), big.NewInt(-1_000_000))
		want.Add(want, big.NewInt(entry+x*x-target*target))
		if end[i] != int(target) || sums[i].Cmp(want) != 0 {
			t.Fatalf("merged query %v got (%d,%v), want (%d,%v)", q, end[i], sums[i], target, want)
		}
	}
}

func TestDistinctEntryPhases(t *testing.T) {
	// Both paths take three steps to reach a two-state cycle costing one
	// per pair. They arrive at opposite phases with totals -55 and 94.
	next := []int{1, 0, 0, 2, 1, 4, 3, 5}
	cost := []int64{1_000_000, -999_999, 11, -70, 13, 90, 4, -9}
	const horizon int64 = 1_000_000_000_000_000
	const pairs = (horizon - 3) / 2
	queries := [][2]int64{
		{6, horizon}, {7, horizon}, {6, horizon - 1}, {7, horizon - 1},
		{6, 3}, {7, 3}, {6, 4}, {7, 4}, {6, horizon},
	}
	want := [][2]int64{
		{1, pairs - 55 + 1_000_000}, {0, pairs + 94 - 999_999},
		{0, pairs - 55}, {1, pairs + 94},
		{0, -55}, {1, 94}, {1, 999_945}, {0, -999_905},
		{1, pairs - 55 + 1_000_000},
	}
	end, sums := checkedSolve(t, next, cost, queries)
	for i, answer := range want {
		if end[i] != int(answer[0]) || sums[i].Cmp(big.NewInt(answer[1])) != 0 {
			t.Fatalf("phase query %v got (%d,%v), want %v", queries[i], end[i], sums[i], answer)
		}
	}
}
