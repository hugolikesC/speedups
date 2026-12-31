package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

const horizonG int64 = 1000000000000000

func runG(t *testing.T, next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	t.Helper()
	n0, c0, q0 := slices.Clone(next), slices.Clone(cost), slices.Clone(queries)
	ends, sums := Solve(next, cost, queries)
	if !slices.Equal(next, n0) || !slices.Equal(cost, c0) || !slices.Equal(queries, q0) {
		t.Fatal("input changed")
	}
	if len(ends) != len(queries) || len(sums) != len(queries) {
		t.Fatal("wrong answer count")
	}
	seen := make(map[*big.Int]bool, len(sums))
	for i, sum := range sums {
		if sum == nil || seen[sum] {
			t.Fatalf("missing or repeated pointer at %d", i)
		}
		seen[sum] = true
	}
	return ends, sums
}

func literalG(t *testing.T, next []int, cost []int64, queries [][2]int64) {
	t.Helper()
	ends, sums := runG(t, next, cost, queries)
	for i, q := range queries {
		if q[1] > 500 {
			t.Fatal("literal oracle is only for short requests")
		}
		x := int(q[0])
		var paid int64
		for left := q[1]; left > 0; left-- {
			paid += cost[x]
			x = next[x]
		}
		if ends[i] != x || sums[i].Cmp(big.NewInt(paid)) != 0 {
			t.Fatalf("request %v got (%d,%v) want (%d,%d)", q, ends[i], sums[i], x, paid)
		}
	}
}

func TestRandomWorkflowsG(t *testing.T) {
	literalG(t, []int{0}, []int64{-4}, nil)
	r := rand.New(rand.NewSource(90637))
	for trial := 0; trial < 480; trial++ {
		n := 1 + r.Intn(48)
		next, cost := make([]int, n), make([]int64, n)
		for i := range next {
			next[i] = r.Intn(n)
			cost[i] = int64(r.Intn(2000001) - 1000000)
		}
		q := make([][2]int64, 4+r.Intn(18))
		for i := range q {
			q[i] = [2]int64{int64(r.Intn(n)), int64(r.Intn(210))}
		}
		q[0][1] = int64(trial % 5)
		q[len(q)-1] = q[1]
		literalG(t, next, cost, q)
	}
}

func TestSparseAndFullCycleG(t *testing.T) {
	// Four different states share a mask bit. The last three form a ring.
	next, cost := make([]int, 512), make([]int64, 512)
	next[0], next[64], next[128], next[192] = 64, 128, 192, 64
	cost[0], cost[64], cost[128], cost[192] = 19, -8, 21, 6
	for i := 1; i <= 25; i++ {
		next[i], cost[i] = i-1, int64(2*i-5)
	}
	literalG(t, next, cost, [][2]int64{
		{0, 3}, {0, 4}, {0, 7}, {0, 199}, {64, 98}, {25, 16}, {12, 100}, {25, 17}, {25, 100},
	})
	ends, sums := runG(t, next, cost, [][2]int64{{0, horizonG}})
	// After the first departure, exactly (horizonG-1)/3 laps remain.
	if ends[0] != 64 || sums[0].Cmp(big.NewInt(19+19*((horizonG-1)/3))) != 0 {
		t.Fatal("wrong sparse cycle answer")
	}

	// All vertices are in the same cycle. Exercise the one spare stack slot.
	for i := range next {
		next[i] = (i + 1) % len(next)
		cost[i] = int64(i - 300)
	}
	literalG(t, next, cost, [][2]int64{{510, 500}, {509, 7}, {3, 200}, {511, 5}, {0, 499}})
}

func scaledG(n, price, adjustment int64) *big.Int {
	product := new(big.Int).Mul(big.NewInt(n), big.NewInt(price))
	return product.Add(product, big.NewInt(adjustment))
}

func TestLongSignedAndRepeatedG(t *testing.T) {
	const h = horizonG
	next := []int{0, 1, 3, 2, 5, 4, 2, 5, 9, 10, 8, 8, 12}
	cost := []int64{1000000, -1000000, 1000000, 1000000, -1000000, -1000000, -7, 11, 10, -4, -6, 100, 0}
	tests := []struct {
		start, ticks int64
		end          int
		want         *big.Int
	}{
		{0, h, 0, scaledG(h, 1000000, 0)},
		{1, h, 1, scaledG(h, -1000000, 0)},
		{2, h - 1, 3, scaledG(h-1, 1000000, 0)},
		{5, h - 1, 4, scaledG(h-1, -1000000, 0)},
		{6, h, 3, scaledG(h-1, 1000000, -7)},
		{7, h, 4, scaledG(h-1, -1000000, 11)},
		{11, h, 8, big.NewInt(100)},
		{9, h, 10, big.NewInt(-4)},
		{12, h, 12, big.NewInt(0)},
		{1, 0, 1, big.NewInt(0)},
		{6, h, 3, scaledG(h-1, 1000000, -7)},
	}
	queries := make([][2]int64, len(tests))
	for i, test := range tests {
		queries[i] = [2]int64{test.start, test.ticks}
	}
	ends, sums := runG(t, next, cost, queries)
	for i, test := range tests {
		if ends[i] != test.end || sums[i].Cmp(test.want) != 0 {
			t.Fatalf("query %v got (%d,%v) want (%d,%v)", queries[i], ends[i], sums[i], test.end, test.want)
		}
	}
	if sums[0].IsInt64() || sums[1].IsInt64() {
		t.Fatal("expected both signs beyond int64")
	}
	sums[4].SetInt64(5)
	if sums[10].Cmp(tests[10].want) != 0 {
		t.Fatal("duplicate answers share digits")
	}
	sums[9].SetInt64(-3)
	if sums[8].Sign() != 0 {
		t.Fatal("zero answers share storage")
	}
}

func TestCarryBorrowAndSignG(t *testing.T) {
	const lapCount int64 = 1 << 49
	next := []int{0, 0, 0, 3, 3, 3, 7, 7, 9, 9}
	cost := []int64{32768, -1, 32769, -32768, 1, -32769, -9, 1, 9, -1}
	// The first four totals are just below or above a magnitude of 2^64.
	queries := [][2]int64{
		{1, lapCount + 1}, {2, lapCount}, {4, lapCount + 1}, {5, lapCount},
		{6, 4}, {8, 4}, {6, 10}, {8, 10}, {3, lapCount / 2}, {0, lapCount / 2},
	}
	ends, sums := runG(t, next, cost, queries)
	want := []*big.Int{
		scaledG(lapCount, 32768, -1), scaledG(lapCount, 32768, 1),
		scaledG(lapCount, -32768, 1), scaledG(lapCount, -32768, -1),
		big.NewInt(-6), big.NewInt(6), big.NewInt(0), big.NewInt(0),
		scaledG(lapCount/2, -32768, 0), scaledG(lapCount/2, 32768, 0),
	}
	for i, q := range queries {
		if ends[i] != next[q[0]] || sums[i].Cmp(want[i]) != 0 {
			t.Fatalf("query %v got (%d,%v) want (%d,%v)", q, ends[i], sums[i], next[q[0]], want[i])
		}
	}
}

func TestMergingPathsG(t *testing.T) {
	const n, spine = 20000, 10000
	next := make([]int, n)
	cost := make([]int64, n)
	queries := make([][2]int64, n)
	cost[0] = -1000000
	for x := 1; x < spine; x++ {
		next[x], cost[x] = x-1, int64(x)
	}
	// Ten thousand feeders converge on just 64 positions in a long chain.
	for x := spine; x < n; x++ {
		next[x] = spine - 1 - (x-spine)%64
		cost[x] = -int64(x)
	}
	for i := range queries {
		x := n - 1 - i
		depth := int64(x)
		if x >= spine {
			depth = int64(1 + next[x])
		}
		lengths := [...]int64{horizonG, depth, depth + 1, depth / 2, 0, horizonG - 17}
		queries[i] = [2]int64{int64(x), lengths[i%len(lengths)]}
	}
	ends, sums := runG(t, next, cost, queries)
	triangular := func(x int64) int64 { return x * (x + 1) / 2 }
	for i, q := range queries {
		x, ticks := q[0], q[1]
		var fee int64
		if x >= spine && ticks != 0 {
			fee = -x
			x = int64(next[x])
			ticks--
		}
		moves := min(ticks, x)
		end := x - moves
		fee += triangular(x) - triangular(end)
		want := scaledG(ticks-moves, -1000000, fee)
		if ends[i] != int(end) || sums[i].Cmp(want) != 0 {
			t.Fatalf("query %v got (%d,%v) want (%d,%v)", q, ends[i], sums[i], end, want)
		}
	}
}
