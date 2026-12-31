package expert

import (
	"math/big"
	"slices"
	"testing"
)

type cartons struct {
	next []int
	cost []int64
}

func (g *cartons) list(length, resume int, pattern ...int64) {
	for k := 0; k < length; k++ {
		g.next = append(g.next, len(g.next)+1)
		g.cost = append(g.cost, pattern[k%len(pattern)])
	}
	g.next[len(g.next)-1] = resume
}

// Follow individual edges until a repeated state or the end of the request.
// Unlike the specialist this control assumes no ordering of the state labels.
func trace(g cartons, x int, ticks int64) (int, *big.Int) {
	first := make(map[int]int)
	var path []int
	prefix := []int64{0}
	for int64(len(path)) < ticks {
		if i, ok := first[x]; ok {
			period := int64(len(path) - i)
			remaining := ticks - int64(i)
			end := i + int(remaining%period)
			delta := prefix[len(path)] - prefix[i]
			total := new(big.Int).Mul(big.NewInt(remaining/period), big.NewInt(delta))
			return path[end], total.Add(total, big.NewInt(prefix[end]))
		}
		first[x] = len(path)
		path = append(path, x)
		prefix = append(prefix, prefix[len(prefix)-1]+g.cost[x])
		x = g.next[x]
	}
	return x, big.NewInt(prefix[len(path)])
}

func checkBatch(t *testing.T, g cartons, queries [][2]int64) {
	t.Helper()
	oldNext, oldCost, oldQueries := slices.Clone(g.next), slices.Clone(g.cost), slices.Clone(queries)
	states, sums := Solve(g.next, g.cost, queries)
	if len(states) != len(queries) || len(sums) != len(queries) {
		t.Fatalf("got %d positions and %d sums for %d requests", len(states), len(sums), len(queries))
	}
	for i, q := range oldQueries {
		x, amount := trace(cartons{oldNext, oldCost}, int(q[0]), q[1])
		if states[i] != x || sums[i] == nil || sums[i].Cmp(amount) != 0 {
			t.Fatalf("request %d %v gave %d and %v, want %d and %v", i, q, states[i], sums[i], x, amount)
		}
	}
	// Distinct pointers must also have independent mutable magnitudes.
	for i, v := range sums {
		v.SetInt64(int64(i + 1))
	}
	if len(sums) != 0 {
		sums[0].Lsh(sums[0], 300)
	}
	for i := 1; i < len(sums); i++ {
		if sums[i].Cmp(big.NewInt(int64(i+1))) != 0 {
			t.Fatalf("shared storage at result %d", i)
		}
	}
	if !slices.Equal(oldNext, g.next) || !slices.Equal(oldCost, g.cost) || !slices.Equal(oldQueries, queries) {
		t.Fatal("input changed")
	}
}

func TestTruncatedPallet(t *testing.T) {
	for _, n := range []int{1, 2, 7, 11} {
		for _, cost := range []int64{-180000, 0, 495000} {
			var g cartons
			g.list(n, 0, cost)
			checkBatch(t, g, nil)
			checkBatch(t, g, [][2]int64{
				{0, 1000000000000000}, {int64(n - 1), 0}, {0, 1}, {0, 1000000000000000},
				{0, 75000000001}, {0, 75000000002}, {int64(n - 1), 999999999999999},
			})
		}
	}
}

func TestMergingLists(t *testing.T) {
	var g cartons
	g.list(12, 0, -180000, 180000, 0)
	g.list(4, 7, 45000, 0)
	g.list(7, 13, -67500, 90000)
	g.list(3, 13, 495000)
	base := len(g.next)
	g.list(16, base, -180000, 0, -67500)
	g.list(5, base+15, 270000)
	g.list(2, base+17, 0, -180000)
	g.list(1, base+22, 45000)
	var queries [][2]int64
	for x := len(g.next) - 1; x >= 0; x-- {
		for ticks := int64(0); ticks <= 40; ticks++ {
			queries = append(queries, [2]int64{int64(x), ticks})
		}
		queries = append(queries, [2]int64{int64(x), 1000000000000000 - int64(x)})
	}
	checkBatch(t, g, queries)
}

func TestWindowEdges(t *testing.T) {
	var g cartons
	for i := 0; i < 32; i++ {
		base := len(g.next)
		g.list(120, base, 495000, 495000, 382500, 0)
		g.list(12, base, -180000, 0)
		g.list(12, base+120, 90000)
		g.list(12, base+132, -67500)
	}
	last := int64(len(g.next))
	g.list(1, len(g.next), -180000)
	const mid = 16 * 156
	queries := [][2]int64{
		{mid + 155, 1000000000000000}, {mid + 155, 25}, {mid + 155, 26},
		{0, 120}, {0, 119}, {0, 121}, {last, 999999999999998},
		{mid, 9000000000120}, {mid, 9000000000240}, {mid + 119, 2},
		{last - 1, 1000000000000000}, {mid + 155, 1000000000000000},
		{mid + 155, 0}, {0, 1}, {mid, 1000000000000000},
	}
	// The same positions exercise the small window and the full index.
	checkBatch(t, g, queries)
	slices.Reverse(queries)
	checkBatch(t, g, append(queries, queries...))
}

func TestHighPositions(t *testing.T) {
	const n = 200000
	g := cartons{make([]int, 0, n), make([]int64, 0, n)}
	for len(g.next) < n {
		start := len(g.next)
		g.list(min(n-start, 120), start, 495000, -180000, 0)
	}
	checkBatch(t, g, [][2]int64{{n - 1, 0}, {0, 0}, {n - 1, 0}})
	checkBatch(t, g, [][2]int64{
		{n - 1, 1}, {n - 1, 2}, {n - 1, 81}, {n - 80, 80},
		{n - 81, 999999999999999}, {n - 1, 1000000000000000},
	})
}
