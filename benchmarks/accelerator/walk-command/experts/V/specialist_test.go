package expert

import (
	"math/big"
	"slices"
	"testing"
)

// Independent binary lifting. This uses no assumptions about run numbering
// or which stages form cycles. It is used only for small graphs.
func referenceJumps(next []int, cost []int64, queries [][2]int64) ([]int, []big.Int) {
	positions := make([]int, len(queries))
	answers := make([]big.Int, len(queries))
	var maximum int64
	for i, query := range queries {
		positions[i] = int(query[0])
		if query[1] > maximum {
			maximum = query[1]
		}
	}
	jump := slices.Clone(next)
	weight := make([]big.Int, len(cost))
	for i, w := range cost {
		weight[i].SetInt64(w)
	}
	for bit := int64(1); bit <= maximum; bit <<= 1 {
		for i, q := range queries {
			if q[1]&bit != 0 {
				x := positions[i]
				answers[i].Add(&answers[i], &weight[x])
				positions[i] = jump[x]
			}
		}
		twice := make([]int, len(next))
		sum := make([]big.Int, len(next))
		for x, y := range jump {
			twice[x] = jump[y]
			sum[x].Add(&weight[x], &weight[y])
		}
		jump, weight = twice, sum
	}
	return positions, answers
}

func verifyBatch(t *testing.T, next []int, cost []int64, queries [][2]int64) {
	t.Helper()
	a, b, c := slices.Clone(next), slices.Clone(cost), slices.Clone(queries)
	wantState, wantCost := referenceJumps(next, cost, queries)
	state, totals := Solve(next, cost, queries)
	if len(state) != len(queries) || len(totals) != len(queries) {
		t.Fatal("wrong number of replies")
	}
	if !slices.Equal(next, a) || !slices.Equal(cost, b) || !slices.Equal(queries, c) {
		t.Fatal("changed input")
	}
	seen := make(map[*big.Int]bool)
	for i, z := range totals {
		if z == nil || seen[z] {
			t.Fatalf("missing or repeated integer pointer at %d", i)
		}
		seen[z] = true
		if state[i] != wantState[i] || z.Cmp(&wantCost[i]) != 0 {
			t.Fatalf("query %v got (%d, %v) want (%d, %v)", queries[i], state[i], z, wantState[i], &wantCost[i])
		}
	}
	// Overwrite every result. Even a duplicate query must own its digits.
	for i, z := range totals {
		if z.Cmp(&wantCost[i]) != 0 {
			t.Fatalf("shared digits at %d", i)
		}
		z.SetInt64(int64(i + 1))
	}
	for i, z := range totals {
		if z.Cmp(big.NewInt(int64(i+1))) != 0 {
			t.Fatalf("overlapping results at %d", i)
		}
	}
}

func TestShortSchedules(t *testing.T) {
	const limit int64 = 1_000_000_000_000_000
	for width := 1; width <= 6; width++ {
		next := make([]int, width)
		cost := make([]int64, width)
		var queries [][2]int64
		for j := 0; j < width; j++ {
			next[j] = (j + 1) % width
			cost[j] = int64(8 + 3*j)
			for _, duration := range []int64{limit, 1, 0, int64(width), int64(width + 1), limit - 1, limit} {
				queries = append(queries, [2]int64{int64(j), duration})
			}
		}
		verifyBatch(t, next, cost, queries)
		verifyBatch(t, next, cost, nil)
		verifyBatch(t, next, cost, [][2]int64{{0, 0}, {0, 1}, {0, 1}, {0, 0}})
	}
	for _, amount := range []int64{-1_000_000, -9224, -9223, -1, 0, 1, 9223, 9224, 1_000_000} {
		verifyBatch(t, []int{0}, []int64{amount}, [][2]int64{{0, limit}, {0, 2}, {0, limit - 1}, {0, limit}})
	}
}

func counterPair() ([]int, []int64) {
	var next []int
	var cost []int64
	appendRun := func(count, entry int, ticket []int64) {
		for j := 0; j < count; j++ {
			for _, seconds := range ticket {
				next = append(next, len(next)+1)
				cost = append(cost, seconds)
			}
		}
		next[len(next)-1] = entry
	}
	// Twelve tickets, seven regular. Optional groups rejoin near the
	// middle, at the base and at the final regular ticket respectively.
	short := []int64{12, 9, 23, 7}
	appendRun(7, 0, short)
	appendRun(2, 12, short)
	appendRun(1, 0, short)
	appendRun(2, 24, short)

	// Nine tickets, six regular. Indices use a different nonzero base.
	base := len(next)
	long := []int64{14, 10, 26, 19, 8}
	appendRun(6, base, long)
	appendRun(2, base+10, long)
	appendRun(1, base+25, long)
	return next, cost
}

func TestEveryStageAndBoundary(t *testing.T) {
	next, cost := counterPair()
	const limit int64 = 1_000_000_000_000_000
	var queries [][2]int64
	for x := len(next) - 1; x >= 0; x-- {
		for duration := int64(0); duration <= 64; duration++ {
			queries = append(queries, [2]int64{int64(x), duration})
		}
		for _, steps := range []int64{limit - 1, limit, limit - 37, limit} {
			queries = append(queries, [2]int64{int64(x), steps})
		}
	}
	verifyBatch(t, next, cost, queries)
	// Signed totals can have the opposite sign from the unfinished part.
	for i := range cost {
		cost[i] = 1_000_000 - int64(i)
		if i < 28 || i >= 78 {
			cost[i] = -cost[i]
		}
	}
	verifyBatch(t, next, cost, queries)
	for i := range cost {
		cost[i] = 1_000_000
		if i%2 == 1 {
			cost[i] = -cost[i]
		}
	}
	verifyBatch(t, next, cost, queries)
}

func TestSparseCounterWindows(t *testing.T) {
	// Six 60-ticket counters followed by a counter absorbing seven
	// additional tickets. Each ticket has six stages.
	const last = 6 * 360
	const n = last + 402
	const limit int64 = 1_000_000_000_000_000
	next := make([]int, n)
	cost := make([]int64, n)
	for i := range next {
		next[i] = i + 1
		cost[i] = int64(i%63) - 28
	}
	for base := 0; base < last; base += 360 {
		next[base+299] = base
		next[base+317] = base + 204
		next[base+359] = base
	}
	next[last+335] = last
	next[last+359] = last + 132
	next[last+401] = last
	queries := [][2]int64{{0, 37}, {3*360 + 312, limit - 1}, {last + 401, limit}}
	verifyBatch(t, next, cost, queries)
}

func TestAtStageLimit(t *testing.T) {
	const size = 200_000
	const limit int64 = 1_000_000_000_000_000
	next := make([]int, size)
	cost := make([]int64, size)
	// Each block has twelve four-stage regular tickets, then a group
	// of seven tickets and a separate one-ticket group.
	for i := range next {
		next[i] = i + 1
		cost[i] = -1_000_000
	}
	for base := 0; base < size; base += 80 {
		next[base+47] = base
		next[base+75] = base + 12
		next[base+79] = base + 44
	}
	const last = size - 80
	const middle = size / 2
	queries := [][2]int64{
		{last + 76, limit}, {last + 48, 28}, {last + 75, 1}, {last + 79, 1},
		{last, 0}, {0, limit}, {middle + 76, 4}, {middle + 29, limit - 1},
	}
	want := []int{
		last + int((limit-4+44)%48), last + 12, last + 12, last + 44,
		last, int(limit % 48), middle + 44, middle + int((limit+28)%48),
	}
	states, totals := Solve(next, cost, queries)
	if !slices.Equal(states, want) || len(totals) != len(queries) {
		t.Fatalf("unexpected state order %v", states)
	}
	for i, q := range queries {
		expected := new(big.Int).Mul(big.NewInt(q[1]), big.NewInt(-1_000_000))
		if totals[i] == nil || totals[i].Cmp(expected) != 0 {
			t.Fatalf("wrong large total for %v", q)
		}
	}
}
