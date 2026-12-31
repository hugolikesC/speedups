package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

func checkedBatch(t *testing.T, next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	t.Helper()
	beforeNext, beforeCost, beforeQueries := slices.Clone(next), slices.Clone(cost), slices.Clone(queries)
	ends, totals := Solve(next, cost, queries)
	if len(ends) != len(queries) || len(totals) != len(queries) {
		t.Fatal("wrong answer count")
	}
	if !slices.Equal(next, beforeNext) || !slices.Equal(cost, beforeCost) || !slices.Equal(queries, beforeQueries) {
		t.Fatal("input modified")
	}
	seen := make(map[*big.Int]bool, len(totals))
	for i, z := range totals {
		if z == nil || seen[z] {
			t.Fatalf("missing or shared integer at %d", i)
		}
		seen[z] = true
	}
	return ends, totals
}

// These literal checks take at most 128 departures per query.
func compareShort(t *testing.T, next []int, cost []int64, queries [][2]int64) {
	t.Helper()
	ends, totals := checkedBatch(t, next, cost, queries)
	for i, query := range queries {
		x := int(query[0])
		var sum int64
		for j := int64(0); j < query[1]; j++ {
			sum += cost[x]
			x = next[x]
		}
		if ends[i] != x || totals[i].Cmp(big.NewInt(sum)) != 0 {
			t.Fatalf("query %d %v gave (%d, %v), want (%d, %d)", i, query, ends[i], totals[i], x, sum)
		}
	}
}

func TestRandomWorkflows(t *testing.T) {
	rng := rand.New(rand.NewSource(517427))
	for trial := 0; trial < 480; trial++ {
		n := 1 + rng.Intn(57)
		next := make([]int, n)
		cost := make([]int64, n)
		for i := range next {
			next[i] = rng.Intn(n)
			cost[i] = int64(rng.Intn(2000001) - 1000000)
		}
		queries := make([][2]int64, 18)
		for i := range queries {
			ticks := rng.Intn(129)
			if i < 5 {
				ticks = i
			}
			queries[i] = [2]int64{int64(rng.Intn(n)), int64(ticks)}
		}
		queries[17] = queries[8]
		compareShort(t, next, cost, queries)
	}
}

func TestProbesAndMerges(t *testing.T) {
	next, cost := make([]int, 96), make([]int64, 96)
	for i := range next {
		next[i] = i + 1
		cost[i] = int64(2*i - 71)
	}
	next[95] = 90
	compareShort(t, next, cost, nil)
	compareShort(t, next, cost, [][2]int64{{0, 8}, {90, 7}, {89, 8}, {92, 3}})
	// Two short unfinished probes overlap the later indexed path.
	compareShort(t, next, cost, [][2]int64{{0, 14}, {5, 11}, {0, 112}, {17, 10}, {2, 37}, {1, 0}})
	// Here the initial cycle discovery starts partway around the cycle.
	compareShort(t, next, cost, [][2]int64{{93, 128}, {50, 65}, {0, 92}, {7, 84}, {2, 88}, {90, 6}})
	compareShort(t, []int{0}, []int64{-15}, [][2]int64{{0, 0}, {0, 1}, {0, 2}, {0, 128}})
}

func scaledTotal(unit, turns, extra int64) *big.Int {
	n := new(big.Int).Mul(big.NewInt(unit), big.NewInt(turns))
	return n.Add(n, big.NewInt(extra))
}

func TestHugeSignedCycles(t *testing.T) {
	const ticks int64 = 1_000_000_000_000_000
	const turns = ticks / 3
	next := []int{1, 2, 0, 4, 5, 3, 6, 7, 9, 10, 8, 1}
	cost := []int64{1000000, 900000, 800000, -1000000, -900000, -800000,
		1000000, -1000000, 900000, -900010, 10, 37}
	queries := [][2]int64{
		{1, ticks}, {4, ticks}, {6, ticks}, {7, ticks}, {8, ticks},
		{9, ticks - 2}, {2, ticks - 2}, {11, ticks}, {1, ticks}, {0, 4}, {0, 0},
	}
	wantEnds := []int{2, 5, 6, 7, 9, 8, 1, 1, 2, 1, 0}
	want := []*big.Int{
		scaledTotal(2700000, turns, 900000), scaledTotal(-2700000, turns, -900000),
		scaledTotal(1000000, ticks, 0), scaledTotal(-1000000, ticks, 0),
		big.NewInt(900000), big.NewInt(-900000), scaledTotal(2700000, turns, -900000),
		scaledTotal(2700000, turns, 37), scaledTotal(2700000, turns, 900000),
		big.NewInt(3700000), big.NewInt(0),
	}
	ends, totals := checkedBatch(t, next, cost, queries)
	for i, v := range want {
		if ends[i] != wantEnds[i] || totals[i].Cmp(v) != 0 {
			t.Fatalf("query %v gave (%d, %v), want (%d, %v)", queries[i], ends[i], totals[i], wantEnds[i], v)
		}
	}
	totals[0].SetInt64(4)
	totals[4].Lsh(totals[4], 180)
	for i, v := range want {
		if i != 0 && i != 4 && totals[i].Cmp(v) != 0 {
			t.Fatalf("answer %d changed when a different integer was edited", i)
		}
	}
}

func TestSignedBoundaries(t *testing.T) {
	// Each repeated charge contributes exactly 2^16 or its negative.
	// A single entry fee moves the answer across the signed boundary.
	const laps int64 = 1 << 47
	next := []int{0, 1, 0, 0, 1, 1}
	cost := []int64{65536, -65536, -1, 1, -1, 1}
	queries := [][2]int64{
		{0, laps}, {1, laps}, {2, laps + 1}, {3, laps + 1}, {4, laps + 1}, {5, laps + 1},
	}
	want := []string{
		"9223372036854775808", "-9223372036854775808",
		"9223372036854775807", "9223372036854775809",
		"-9223372036854775809", "-9223372036854775807",
	}
	ends, totals := checkedBatch(t, next, cost, queries)
	for i, q := range queries {
		if ends[i] != next[q[0]] || totals[i].String() != want[i] {
			t.Fatalf("query %v gave (%d, %v), want (%d, %s)", q, ends[i], totals[i], next[q[0]], want[i])
		}
	}
}

func TestWideCycle(t *testing.T) {
	const n = 200000
	const ticks = 1_000_000_000_000_000
	next := make([]int, n)
	cost := make([]int64, n)
	for i := range next {
		next[i] = (i + 1) % n
		cost[i] = 1000000
	}
	cost[n-1] = -1000000
	queries := [][2]int64{
		{73153, ticks - 3}, {n - 1, ticks}, {0, n - 1}, {0, n}, {0, n + 1},
		{n - 1, n - 1}, {n - 2, n + 2}, {n - 1, 1}, {n - 1, 0},
	}
	ends, totals := checkedBatch(t, next, cost, queries)
	for i, q := range queries {
		// One negative charge each time we cross from n-1 to zero.
		position := q[0] + q[1]
		want := scaledTotal(1000000, q[1], -2000000*(position/n))
		if ends[i] != int(position%n) || totals[i].Cmp(want) != 0 {
			t.Fatalf("query %v gave (%d, %v), want (%d, %v)", q, ends[i], totals[i], position%n, want)
		}
	}
}

func TestManyMergingBranches(t *testing.T) {
	// States 1 through 9999 form a countdown to a negative self-loop.
	// The other 10000 states enter the countdown at 257 different depths.
	const half = 10000
	next := make([]int, 2*half)
	cost := make([]int64, 2*half)
	queries := make([][2]int64, 2*half)
	cost[0] = -1000000
	for i := 1; i < half; i++ {
		next[i] = i - 1
		cost[i] = int64(i)
	}
	for i := 0; i < half; i++ {
		leaf := half + i
		join := half - 1 - i%257
		next[leaf] = join
		cost[leaf] = -int64(i + 7)
		queries[i] = [2]int64{int64(leaf), 1_000_000_000_000_000 - int64(i)}
		queries[half+i] = [2]int64{int64(leaf), int64(3 + (i*193)%(join-3))}
	}
	ends, totals := checkedBatch(t, next, cost, queries)
	for i, q := range queries {
		top := int64(next[q[0]])
		remaining := q[1] - 1
		moves := min(top, remaining)
		tail := cost[q[0]] + moves*(2*top-moves+1)/2
		want := scaledTotal(-1000000, remaining-moves, tail)
		if ends[i] != int(top-moves) || totals[i].Cmp(want) != 0 {
			t.Fatalf("query %d gave (%d, %v), want (%d, %v)", i, ends[i], totals[i], top-moves, want)
		}
	}
}
