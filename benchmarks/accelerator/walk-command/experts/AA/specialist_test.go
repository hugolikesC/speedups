package expert

import (
	"math/big"
	"slices"
	"testing"
)

// Append a numbered belt, then its feeder and the two launch arms.
func section(next []int, cost []int64, size, feed, shared, arm, gate, rate int) ([]int, []int64) {
	base := len(next)
	for j := 0; j < size; j++ {
		next = append(next, base+j+1)
		cost = append(cost, int64(rate+(17*j)%81-40))
	}
	end := base + size
	belt := end - feed
	next[belt-1] = base
	cost[base+(size-feed)/2] += 251
	if feed > 0 {
		a, b := belt+shared, belt+shared+arm
		next[a-1], next[b-1], next[end-1] = base+gate, belt, belt
		cost[a-1] += 90
		cost[b-1] += 165
		cost[end-1] += 210
	}
	return next, cost
}

func compareLiteral(t *testing.T, next []int, cost []int64, queries [][2]int64) {
	t.Helper()
	edges, prices, requests := slices.Clone(next), slices.Clone(cost), slices.Clone(queries)
	ends, sums := Solve(next, cost, queries)
	if !slices.Equal(next, edges) || !slices.Equal(cost, prices) || !slices.Equal(queries, requests) {
		t.Fatal("input changed")
	}
	if len(ends) != len(queries) || len(sums) != len(queries) {
		t.Fatal("wrong output lengths")
	}
	seen := make(map[*big.Int]bool)
	for i, q := range queries {
		if q[1] > 1024 {
			t.Fatal("literal check too long")
		}
		x := int(q[0])
		var value int64
		for step := int64(0); step < q[1]; step++ {
			value += cost[x]
			x = next[x]
		}
		if sums[i] == nil || seen[sums[i]] {
			t.Fatalf("missing or shared sum at index %d", i)
		}
		seen[sums[i]] = true
		if ends[i] != x || sums[i].Cmp(big.NewInt(value)) != 0 {
			t.Fatalf("query %v got (%d, %v), want (%d, %d)", q, ends[i], sums[i], x, value)
		}
	}
}

func TestConveyorSegments(t *testing.T) {
	for _, cfg := range [][6]int{
		{1, 0, 0, 0, 0, -20},
		{9, 0, 0, 0, 0, 15},
		{10, 3, 1, 1, 3, -85},
		{36, 12, 4, 4, 0, 0},
		{72, 24, 7, 15, 39, -12},
		{126, 52, 17, 34, 73, -72},
		{135, 33, 11, 1, 101, 15},
	} {
		next, cost := section(nil, nil, cfg[0], cfg[1], cfg[2], cfg[3], cfg[4], cfg[5])
		compareLiteral(t, next, cost, nil)
		var queries [][2]int64
		for x := len(next) - 1; x >= 0; x-- {
			for _, k := range []int64{17, 0, 1, 2, 3, 11, 51, 73, 101, 135, 513, 17} {
				queries = append(queries, [2]int64{int64(x), k})
			}
		}
		compareLiteral(t, next, cost, queries)
	}
}

func TestSparseSections(t *testing.T) {
	var next []int
	var cost []int64
	for j := 0; j < 20; j++ {
		next, cost = section(next, cost, 126, 52, 17, 34, j, j-40)
	}
	next, cost = section(next, cost, 135, 33, 11, 1, 0, 15)
	queries := [][2]int64{
		{0, 1}, {0, 729}, {125, 417}, {126, 80}, {1274, 258},
		{2520, 395}, {2654, 489}, {2654, 489}, {2654, 0},
	}
	compareLiteral(t, next, cost, queries)
	compareLiteral(t, next, cost, append(slices.Clone(queries), queries...))
}

func TestLongPartialLaps(t *testing.T) {
	const horizon int64 = 1_000_000_000_000_000
	next := []int{1, 2, 3, 4, 5, 6, 0, 3, 7, 7}
	// Both launches take two steps to marker 3. The unmodified belt
	// totals zero but its proper nonempty prefixes all have positive cost.
	prefix := [...]int64{0, 180, 150, 100, 60, 30, 10}
	position := [...]int{3, 4, 5, 6, 0, 1, 2}
	for _, extra := range []int64{-5, 0, 75} {
		cost := []int64{-30, -20, -10, 180 + extra, -30, -50, -40, 70, 100, 80}
		var queries [][2]int64
		for i := int64(0); i < 7; i++ {
			queries = append(queries, [2]int64{9, horizon - i}, [2]int64{8, horizon - i})
		}
		ends, sums := Solve(next, cost, queries)
		for i, q := range queries {
			laps, rest := (q[1]-2)/7, (q[1]-2)%7
			want := cost[q[0]] + 70 + laps*extra + prefix[rest]
			if rest > 0 {
				want += extra
			}
			if ends[i] != position[rest] || sums[i] == nil || sums[i].Cmp(big.NewInt(want)) != 0 {
				t.Fatalf("query %v with lap drift %d gave (%d, %v)", q, extra, ends[i], sums[i])
			}
		}
	}
}

func TestWideDepartureCosts(t *testing.T) {
	// Stress the interface cost limits on the single-marker topology.
	const horizon int64 = 1_000_000_000_000_000
	for _, price := range []int64{-1_000_000, 1_000_000} {
		queries := [][2]int64{{0, horizon}, {0, 0}, {0, horizon - 1}, {0, horizon}}
		ends, sums := Solve([]int{0}, []int64{price}, queries)
		for i, q := range queries {
			want := new(big.Int).Mul(big.NewInt(price), big.NewInt(q[1]))
			if ends[i] != 0 || sums[i] == nil || sums[i].Cmp(want) != 0 {
				t.Fatalf("query %v at %d gave %v, want %v", q, price, sums[i], want)
			}
		}
		sums[0].SetInt64(0)
		if sums[3].Sign() == 0 {
			t.Fatal("duplicate queries shared one answer")
		}
	}
}
