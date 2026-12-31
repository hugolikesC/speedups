package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

// Only tiny horizons reach this independent departure-by-departure oracle.
func literal(next []int, cost []int64, q [2]int64) (int, int64) {
	if q[1] > 512 {
		panic("literal oracle horizon too large")
	}
	x := int(q[0])
	var sum int64
	for i := int64(0); i < q[1]; i++ {
		sum += cost[x]
		x = next[x]
	}
	return x, sum
}

func checkSmall(t *testing.T, next []int, cost []int64, queries [][2]int64) {
	t.Helper()
	originalNext := slices.Clone(next)
	originalCost := slices.Clone(cost)
	originalQueries := slices.Clone(queries)
	states, sums := Solve(next, cost, queries)
	if len(states) != len(queries) || len(sums) != len(queries) {
		t.Fatal("wrong answer count")
	}
	if !slices.Equal(next, originalNext) || !slices.Equal(cost, originalCost) || !slices.Equal(queries, originalQueries) {
		t.Fatal("changed input")
	}
	owners := make(map[*big.Int]bool, len(queries))
	for i, q := range queries {
		v, total := literal(next, cost, q)
		if sums[i] == nil || owners[sums[i]] {
			t.Fatalf("query %d has missing or shared storage", i)
		}
		owners[sums[i]] = true
		if states[i] != v || !sums[i].IsInt64() || sums[i].Int64() != total {
			t.Fatalf("query %d %v got (%d,%v) want (%d,%d)", i, q, states[i], sums[i], v, total)
		}
	}
}

func TestSeededWorkflows(t *testing.T) {
	for seed := int64(1); seed <= 512; seed++ {
		r := rand.New(rand.NewSource(seed))
		n := 1 + r.Intn(80)
		next := make([]int, n)
		cost := make([]int64, n)
		for i := range next {
			next[i] = r.Intn(n)
			cost[i] = int64(r.Intn(2_000_001) - 1_000_000)
		}
		queries := make([][2]int64, 24)
		for i := range queries {
			queries[i] = [2]int64{int64(r.Intn(n)), int64(r.Intn(120))}
		}
		for i, steps := range []int64{0, 1, 2, 15, 16, 17} {
			queries[i][1] = steps
		}
		queries[23] = queries[12]
		checkSmall(t, next, cost, queries)
	}
}

func TestMergingBranches(t *testing.T) {
	// Long branches merge at different depths before entering a 3-cycle.
	const n = 600
	next := make([]int, n)
	cost := make([]int64, n)
	next[0], next[1], next[2] = 1, 2, 0
	for i := 3; i < n; i++ {
		switch {
		case i < 42:
			next[i] = i - 1
		case i < 114:
			next[i] = 3 + (i-42)/2
		default:
			next[i] = 42 + (i-114)/7
		}
	}
	var queries [][2]int64
	for i := n - 1; i >= 0; i-- {
		cost[i] = int64(73*i - 14_000)
		queries = append(queries, [2]int64{int64(i), 17}, [2]int64{int64(i), int64(21 + i%70)})
	}
	checkSmall(t, next, cost, queries)
}

func TestShortPathCollisions(t *testing.T) {
	next := make([]int, 769)
	cost := make([]int64, len(next))
	for i := range next {
		next[i] = i
		cost[i] = int64(i) - 250
	}
	// Every state on this path shares the same short-walk mask bit.
	for i := 0; i < 12; i++ {
		next[64*i] = 64 * (i + 1)
	}
	next[768] = 64 * 8
	var queries [][2]int64
	for i := 0; i <= 12; i++ {
		for ticks := int64(0); ticks <= 20; ticks++ {
			queries = append(queries, [2]int64{int64(i * 64), ticks})
		}
	}
	checkSmall(t, next, cost, queries)
	checkSmall(t, []int{0}, []int64{-17}, nil)
	checkSmall(t, []int{0}, []int64{-17}, [][2]int64{{0, 0}, {0, 1}, {0, 8}, {0, 511}})
}

func TestSparseBoundaries(t *testing.T) {
	const n = 65536
	next := make([]int, n)
	cost := make([]int64, n)
	for i := 0; i < 256; i++ {
		next[64*i] = 64 * (i + 1)
		cost[64*i] = int64(i) * -117
	}
	next[64*256] = 64 * 100
	checkSmall(t, next, cost, [][2]int64{{0, 256}})
	checkSmall(t, next, cost, [][2]int64{{0, 127}, {0, 128}, {0, 129}, {0, 300}})
	next[64*75] = 64 * 23
	checkSmall(t, next, cost, [][2]int64{{0, 256}})
}

func TestLargeCostBoundary(t *testing.T) {
	const h int64 = 1_000_000_000_000_000
	for _, unit := range []int64{-9224, -9223, -9001, -9000, 9000, 9001, 9223, 9224} {
		states, sums := Solve([]int{0}, []int64{unit}, [][2]int64{{0, h}})
		want := new(big.Int).Mul(big.NewInt(h), big.NewInt(unit))
		if states[0] != 0 || sums[0] == nil || sums[0].Cmp(want) != 0 {
			t.Fatalf("self-loop cost %d got %v want %v", unit, sums[0], want)
		}
	}
}

func TestDeepChain(t *testing.T) {
	const n = 20_000
	next := make([]int, n)
	cost := make([]int64, n)
	queries := make([][2]int64, n)
	for i := range next {
		next[i] = min(i+1, n-1)
		cost[i] = 1
		start := i * 13 % n
		depth := int64(n - 1 - start)
		var ticks int64
		switch i % 6 {
		case 0:
			ticks = max(depth-1, 0)
		case 1:
			ticks = depth
		case 2:
			ticks = depth + 1
		case 3:
			ticks = 1_000_000_000_000_000 - int64(i)
		case 4:
			ticks = depth / 2
		}
		queries[i] = [2]int64{int64(start), ticks}
	}
	cost[n-1] = -3
	states, sums := Solve(next, cost, queries)
	if len(states) != n || len(sums) != n {
		t.Fatal("incomplete deep-chain result")
	}
	for i, q := range queries {
		moves := min(q[1], n-1-q[0])
		want := moves - 3*(q[1]-moves)
		if states[i] != int(q[0]+moves) || sums[i] == nil || sums[i].Cmp(big.NewInt(want)) != 0 {
			t.Fatalf("chain query %d %v got (%d,%v)", i, q, states[i], sums[i])
		}
	}
}

func TestSignedLongRuns(t *testing.T) {
	const h int64 = 1_000_000_000_000_000
	next := []int{1, 2, 1, 4, 5, 4, 6, 7, 9, 8}
	cost := []int64{-37, 1_000_000, 750_000, 19, -1_000_000, -500_000, 1_000_000, -1_000_000, 1_000_000, -1_000_000}
	queries := [][2]int64{{0, h}, {3, h}, {5, h - 1}, {2, h - 1}, {6, h}, {7, h}, {8, h}, {9, h - 1}, {0, h}, {4, 0}}
	// A full even horizon contains h/2 pairs. An incoming edge or an
	// odd horizon removes the cost of the final departure of that pair.
	pairs := func(unit, adjust int64) *big.Int {
		z := new(big.Int).Mul(big.NewInt(h/2), big.NewInt(unit))
		return z.Add(z, big.NewInt(adjust))
	}
	wantStates := []int{2, 5, 4, 1, 6, 7, 8, 8, 2, 4}
	wantSums := []*big.Int{
		pairs(1_750_000, -750_037), pairs(-1_500_000, 500_019),
		pairs(-1_500_000, 1_000_000), pairs(1_750_000, -1_000_000),
		pairs(2_000_000, 0), pairs(-2_000_000, 0), big.NewInt(0), big.NewInt(-1_000_000),
		pairs(1_750_000, -750_037), big.NewInt(0),
	}
	states, sums := Solve(next, cost, queries)
	if !slices.Equal(states, wantStates) || len(sums) != len(queries) {
		t.Fatalf("long endpoints %v", states)
	}
	for i, want := range wantSums {
		if sums[i] == nil || sums[i].Cmp(want) != 0 {
			t.Fatalf("query %v got %v want %v", queries[i], sums[i], want)
		}
	}
	sums[0].Add(sums[0], big.NewInt(1))
	if sums[8].Cmp(wantSums[8]) != 0 {
		t.Fatal("duplicate answers share writable storage")
	}
}
