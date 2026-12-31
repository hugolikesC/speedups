package expert

import (
	"math/big"
	"slices"
	"testing"
)

func verify(t *testing.T, next []int, cost []int64, queries [][2]int64, want func(int, int64) (int, *big.Int)) {
	t.Helper()
	oldNext, oldCost, oldQueries := slices.Clone(next), slices.Clone(cost), slices.Clone(queries)
	states, totals := Solve(next, cost, queries)
	if !slices.Equal(next, oldNext) || !slices.Equal(cost, oldCost) || !slices.Equal(queries, oldQueries) {
		t.Fatal("Solve modified an input")
	}
	if len(states) != len(queries) || len(totals) != len(queries) {
		t.Fatalf("got %d endpoints and %d totals for %d queries", len(states), len(totals), len(queries))
	}
	// Modifying each previous answer before checking the next also catches
	// aliasing between distinct integers backed by the same writable words.
	seen := make(map[*big.Int]bool)
	for i, q := range queries {
		x, z := want(int(q[0]), q[1])
		got := totals[i]
		if got == nil || seen[got] || states[i] != x || got.Cmp(z) != 0 {
			t.Fatalf("query %d %v got (%d,%v) want (%d,%v)", i, q, states[i], got, x, z)
		}
		seen[got] = true
		got.SetInt64(222222222)
	}
}

func testShort(t *testing.T, next []int, cost []int64) {
	t.Helper()
	var queries [][2]int64
	for _, steps := range []int64{0, 1, 2, 3, 4, 5, 10, 34, 35, 36, 37, 98, 157} {
		for i := len(next) - 1; i >= 0; i-- {
			q := [2]int64{int64(i), steps}
			queries = append(queries, q, q)
		}
	}
	direct := func(x int, steps int64) (int, *big.Int) {
		var total int64
		for j := int64(0); j < steps; j++ {
			total += cost[x]
			x = next[x]
		}
		return x, big.NewInt(total)
	}
	verify(t, next, cost, nil, direct)
	verify(t, next, cost, queries, direct)
}

func TestMixedDispatch(t *testing.T) {
	testShort(t, []int{0}, []int64{260})
	testShort(t, []int{1, 0}, []int64{781, 326})
	// Three circuits, including a shared inspection and two yards.
	testShort(t,
		[]int{1, 2, 0, 0, 3, 3, 7, 8, 9, 6, 11, 10},
		[]int64{2880, 1674, 2801, 175, 840, 568, 3234, 956, 1682, 1267, 646, 201})
	// Even a small lap total can have large opposite-signed partial sums.
	testShort(t, []int{1, 2, 0}, []int64{-999999, 1000000, -17})
}

func TestLongDispatch(t *testing.T) {
	const horizon int64 = 1_000_000_000_000_000
	for _, cfg := range [][3]int64{
		// Number of circuit stages, number of yards, per-stage base cost.
		{1, 0, 340}, {36, 0, 600}, {35, 4, 410}, {7, 1, 260}, {8, 2, 350},
		{35, 4, 999900}, {35, 4, -1000000}, {3, 0, -9000}, {3, 0, 9000},
	} {
		width, yards, base := int(cfg[0]), int(cfg[1]), cfg[2]
		next := make([]int, width)
		cost := make([]int64, width)
		for i := range next {
			next[i] = (i + 1) % width
			cost[i] = base
		}
		// Add a loading charge at the depot, including in the signed cases.
		const fee int64 = 100
		cost[0] += fee
		if yards > 0 {
			next = append(next, 0)
			cost = append(cost, 193)
			for j := 0; j < yards; j++ {
				next = append(next, width)
				cost = append(cost, int64(324+j))
			}
		}
		testShort(t, next, cost)
		var queries [][2]int64
		for i := range next {
			for _, steps := range []int64{horizon, horizon - 1, horizon - 37, horizon - 501, horizon} {
				queries = append(queries, [2]int64{int64(i), steps})
			}
		}
		// Count depot departures by the location of the first one and its
		// stride. All these requests are longer than the whole approach.
		formula := func(x int, steps int64) (int, *big.Int) {
			var approach int64
			if x > width {
				approach = int64(324 + x - width - 1)
				x = width
				steps--
			}
			if x == width {
				approach += 193
				x = 0
				steps--
			}
			delay := int64((width - x) % width)
			visits := 1 + (steps-1-delay)/int64(width)
			total := new(big.Int).Mul(big.NewInt(base), big.NewInt(steps))
			total.Add(total, big.NewInt(approach+fee*visits))
			return int((int64(x) + steps) % int64(width)), total
		}
		verify(t, next, cost, queries, formula)
	}
}
