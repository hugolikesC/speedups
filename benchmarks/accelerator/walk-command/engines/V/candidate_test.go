package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

func verifyBatch(t *testing.T, next []int, cost []int64, queries [][2]int64, want []int, amounts []*big.Int) {
	t.Helper()
	oldNext, oldCost, oldQueries := slices.Clone(next), slices.Clone(cost), slices.Clone(queries)
	states, totals := Solve(next, cost, queries)
	if len(states) != len(queries) || len(totals) != len(queries) {
		t.Fatalf("got %d states and %d amounts for %d requests", len(states), len(totals), len(queries))
	}
	seen := make(map[*big.Int]bool)
	for i, z := range totals {
		if z == nil || seen[z] || z.Cmp(amounts[i]) != 0 || states[i] != want[i] {
			t.Fatalf("request %d %v got (%d, %v), want independent (%d, %v)",
				i, queries[i], states[i], z, want[i], amounts[i])
		}
		seen[z] = true
		// Changing one reply must leave all later replies untouched.
		z.SetInt64(-7_654_321)
	}
	if !slices.Equal(oldNext, next) || !slices.Equal(oldCost, cost) || !slices.Equal(oldQueries, queries) {
		t.Fatal("input mutation")
	}
}

func TestWorkflowSmall(t *testing.T) {
	verifyBatch(t, []int{0}, []int64{-1}, nil, nil, nil)
	for seed := int64(0); seed < 432; seed++ {
		rng := rand.New(rand.NewSource(seed))
		n := rng.Intn(40) + 1
		next, cost := make([]int, n), make([]int64, n)
		for i := range next {
			next[i] = rng.Intn(n)
			cost[i] = int64(rng.Intn(2_000_001)) - 1_000_000
		}
		queries := make([][2]int64, 24)
		for i := range queries {
			queries[i] = [2]int64{int64(rng.Intn(n)), int64(rng.Intn(100))}
		}
		queries[0][1], queries[1][1], queries[2][1] = 0, 1, 2
		queries[23] = queries[3]
		states, totals := make([]int, len(queries)), make([]*big.Int, len(queries))
		for i, q := range queries {
			v, sum := int(q[0]), int64(0)
			for tick := int64(0); tick < q[1]; tick++ {
				sum += cost[v]
				v = next[v]
			}
			states[i], totals[i] = v, big.NewInt(sum)
		}
		verifyBatch(t, next, cost, queries, states, totals)
	}
}

func TestLongMergedWorkflow(t *testing.T) {
	// Ten thousand starts merge into one line, then a four-state cycle.
	const n, hub, cycle = 20_000, 10_000, 19_996
	next, cost := make([]int, n), make([]int64, n)
	for i := 0; i < hub; i++ {
		next[i], cost[i] = hub, int64(i-5000)
	}
	for i := hub; i < cycle; i++ {
		next[i], cost[i] = i+1, 3
	}
	for i, c := range []int64{-9, 5, 10, -2} {
		next[cycle+i], cost[cycle+i] = cycle+(i+1)%4, c
	}
	queries := make([][2]int64, n)
	states, totals := make([]int, n), make([]*big.Int, n)
	for i := range queries {
		v := i * 7919 % n
		depth := int64(max(0, cycle-v))
		if v < hub {
			depth = cycle - hub + 1
		}
		ticks := [...]int64{
			depth, depth + 1, max(depth-1, 0), 1_000_000_000_000_000,
			depth + 125, 3, 5000, 12_345,
		}[i%8]
		queries[i] = [2]int64{int64(v), ticks}
		var sum int64
		if v < hub && ticks != 0 {
			sum, v, ticks = int64(v-5000), hub, ticks-1
		}
		if v < cycle {
			steps := min(ticks, int64(cycle-v))
			sum += 3 * steps
			v += int(steps)
			ticks -= steps
		}
		// Four departures always cost four, from any position on the ring.
		sum += 4 * (ticks / 4)
		for remaining := ticks % 4; remaining > 0; remaining-- {
			sum += cost[v]
			v = next[v]
		}
		states[i], totals[i] = v, big.NewInt(sum)
	}
	verifyBatch(t, next, cost, queries, states, totals)
}

func TestSignedWorkflowExtremes(t *testing.T) {
	const horizon int64 = 1_000_000_000_000_000
	const safe int64 = (1<<63 - 1) / 1_000_000
	const m int64 = 1_000_000
	next := []int{0, 1, 3, 4, 2, 6, 7, 8, 5, 2, 6, 0, 1, 14, 13, 11, 12}
	cost := []int64{m, -m, m, m, m, -m, -m, -m, -m, -17, 19, 7, 11, m, m, -3, 23}
	queries := [][2]int64{
		{0, horizon}, {1, horizon}, {2, horizon}, {4, horizon},
		{5, horizon}, {9, horizon}, {10, horizon}, {11, horizon},
		{12, horizon}, {13, horizon - 1}, {15, horizon}, {16, horizon},
		{0, safe}, {0, safe + 1}, {1, safe}, {1, safe + 1}, {9, horizon},
	}
	ends := []int{0, 1, 3, 2, 5, 2, 5, 0, 1, 14, 0, 1, 0, 0, 1, 1, 2}
	flat := func(count, rate, fixed int64) *big.Int {
		value := new(big.Int).Mul(big.NewInt(count), big.NewInt(rate))
		return value.Add(value, big.NewInt(fixed))
	}
	totals := []*big.Int{
		flat(horizon, m, 0), flat(horizon, -m, 0), flat(horizon, m, 0), flat(horizon, m, 0),
		flat(horizon, -m, 0), flat(horizon-1, m, -17), flat(horizon-1, -m, 19),
		flat(horizon-1, m, 7), flat(horizon-1, -m, 11), flat(horizon-1, m, 0),
		flat(horizon-2, m, 4), flat(horizon-2, -m, 34),
		flat(safe, m, 0), flat(safe+1, m, 0), flat(safe, -m, 0), flat(safe+1, -m, 0),
		flat(horizon-1, m, -17),
	}
	verifyBatch(t, next, cost, queries, ends, totals)
}

func TestZeroSumCycle(t *testing.T) {
	const limit int64 = 1_000_000_000_000_000
	verifyBatch(t,
		[]int{1, 2, 0, 2}, []int64{70, -81, 11, 9},
		[][2]int64{{2, limit}, {1, limit - 1}, {0, limit - 2}, {3, limit}, {3, 0}},
		[]int{0, 1, 2, 2, 3},
		[]*big.Int{big.NewInt(11), big.NewInt(0), big.NewInt(-11), big.NewInt(9), big.NewInt(0)},
	)
}
