package engine

import (
	"math/big"
	"math/bits"
	"math/rand"
	"slices"
	"testing"
)

const horizon int64 = 1_000_000_000_000_000

func checkedBatch(t *testing.T, next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	t.Helper()
	n0, c0, q0 := slices.Clone(next), slices.Clone(cost), slices.Clone(queries)
	ends, totals := Solve(next, cost, queries)
	if !slices.Equal(next, n0) || !slices.Equal(cost, c0) || !slices.Equal(queries, q0) {
		t.Fatal("Solve modified its inputs")
	}
	if len(ends) != len(queries) || len(totals) != len(queries) {
		t.Fatal("wrong answer count")
	}
	for i, value := range totals {
		if value == nil {
			t.Fatalf("missing total at query %d", i)
		}
	}
	return ends, totals
}

func TestSeededWalks(t *testing.T) {
	rng := rand.New(rand.NewSource(9271))
	for trial := 0; trial < 512; trial++ {
		n := 1 + rng.Intn(35)
		next, cost := make([]int, n), make([]int64, n)
		for i := range next {
			next[i] = rng.Intn(n)
			cost[i] = int64(rng.Intn(2_000_001) - 1_000_000)
		}
		queries := make([][2]int64, 20)
		for i := range queries {
			steps := rng.Intn(140)
			if i < 4 {
				steps = i
			}
			queries[i] = [2]int64{int64(rng.Intn(n)), int64(steps)}
		}
		queries[19] = queries[18]
		ends, totals := checkedBatch(t, next, cost, queries)
		for i, q := range queries {
			v := int(q[0])
			var total int64
			for step := int64(0); step < q[1]; step++ {
				total += cost[v]
				v = next[v]
			}
			if ends[i] != v || !totals[i].IsInt64() || totals[i].Int64() != total {
				t.Fatalf("trial %d query %v got (%d,%v), want (%d,%d)",
					trial, q, ends[i], totals[i], v, total)
			}
		}
		copyOfLast := new(big.Int).Set(totals[19])
		totals[18].Add(totals[18], big.NewInt(17))
		if totals[19].Cmp(copyOfLast) != 0 || totals[18] == totals[19] {
			t.Fatal("duplicate answers alias each other")
		}
	}
}

func TestWideTotalsAndCancellation(t *testing.T) {
	next := []int{0, 1, 0, 1, 5, 4, 4}
	cost := []int64{1_000_000, -1_000_000, 775807, -775808, 900001, -900001, -85}
	const cut = 9_223_372_036_854
	queries := [][2]int64{
		{0, horizon}, {1, horizon}, {0, cut}, {2, cut + 1}, {3, cut + 1},
		{2, cut + 2}, {3, cut + 2}, {4, horizon}, {5, horizon - 1}, {6, horizon},
		{1, 0}, {0, horizon},
	}
	wantState := []int{0, 1, 0, 0, 1, 0, 1, 4, 4, 5, 1, 0}
	want := []string{
		"1000000000000000000000", "-1000000000000000000000", "9223372036854000000",
		"9223372036854775807", "-9223372036854775808", "9223372036855775807",
		"-9223372036855775808", "0", "-900001", "899916", "0", "1000000000000000000000",
	}
	ends, totals := checkedBatch(t, next, cost, queries)
	for i := range want {
		if ends[i] != wantState[i] || totals[i].String() != want[i] {
			t.Fatalf("query %v got (%d,%v), want (%d,%s)",
				queries[i], ends[i], totals[i], wantState[i], want[i])
		}
	}
	totals[0].SetInt64(9)
	totals[7].SetInt64(-1)
	if totals[11].String() != want[11] || totals[10].Sign() != 0 {
		t.Fatal("mutation leaked between answers")
	}
	checkedBatch(t, next, cost, nil)
}

func TestLongRing(t *testing.T) {
	const n = 20_000
	const offset int64 = -450_000
	next, cost := make([]int, n), make([]int64, n)
	queries := make([][2]int64, n)
	for i := range next {
		next[i] = (i + 1) % n
		// The varying part telescopes as F(i+1)-F(i), with F(0)=F(n).
		cost[i] = offset + int64(2*i+1-n)
		steps := horizon - int64(13*i)
		switch i % 5 {
		case 0:
			steps = int64(i/2 + 3)
		case 1:
			steps = n
		case 2:
			steps = 3*n + 17
		}
		queries[i] = [2]int64{int64((37*i + 119) % n), steps}
	}
	ends, totals := checkedBatch(t, next, cost, queries)
	for i, q := range queries {
		x, steps := q[0], q[1]
		y := (x + steps) % n
		want := new(big.Int).Mul(big.NewInt(offset), big.NewInt(steps))
		want.Add(want, big.NewInt(y*(y-n)-x*(x-n)))
		if ends[i] != int(y) || totals[i].Cmp(want) != 0 {
			t.Fatalf("ring query %v got (%d,%v), want (%d,%v)", q, ends[i], totals[i], y, want)
		}
	}
}

func TestOpposingCyclePrefixes(t *testing.T) {
	// The two cycles have opposite signs. At the first node of either
	// cycle a one-edge prefix opposes the entire lap.
	for _, rate := range []int64{27000, 27001, 1_000_000} {
		next := []int{1, 2, 0, 4, 5, 3}
		cost := []int64{-1_000_000, 1_000_000, rate, 1_000_000, -1_000_000, -rate}
		var queries [][2]int64
		for _, v := range []int64{1, 0, 2, 4, 3, 5} {
			for ticks := horizon - 2; ticks <= horizon; ticks++ {
				queries = append(queries, [2]int64{v, ticks})
			}
		}
		ends, totals := checkedBatch(t, next, cost, queries)
		for i, q := range queries {
			x := int(q[0])
			lap := rate
			if x >= 3 {
				lap = -lap
			}
			want := new(big.Int).Mul(big.NewInt(q[1]/3), big.NewInt(lap))
			for rem := q[1] % 3; rem > 0; rem-- {
				want.Add(want, big.NewInt(cost[x]))
				x = next[x]
			}
			if ends[i] != x || totals[i].Cmp(want) != 0 {
				t.Fatalf("query %v at rate %d got (%d,%v), want (%d,%v)", q, rate, ends[i], totals[i], x, want)
			}
		}
	}
}

func TestManyMerges(t *testing.T) {
	const n = 4096
	next, cost := make([]int, n), make([]int64, n)
	queries := make([][2]int64, 2*n)
	for v := range next {
		next[v] = v / 2
		cost[v] = int64(v - next[v])
		i := 2 * (n - 1 - v)
		queries[i] = [2]int64{int64(v), int64(v % 14)}
		queries[i+1] = [2]int64{int64(v), horizon - int64(v)}
	}
	cost[0] = 1_000_000
	ends, totals := checkedBatch(t, next, cost, queries)
	for i, q := range queries {
		// Every non-root cost equals the decrease of the state index.
		walk := min(q[1], int64(bits.Len(uint(q[0]))))
		dest := q[0] >> walk
		want := new(big.Int).Mul(big.NewInt(q[1]-walk), big.NewInt(cost[0]))
		want.Add(want, big.NewInt(q[0]-dest))
		if ends[i] != int(dest) || totals[i].Cmp(want) != 0 {
			t.Fatalf("merging query %v got (%d,%v), want (%d,%v)", q, ends[i], totals[i], dest, want)
		}
	}
}

func TestLongStem(t *testing.T) {
	const n = 20_000
	next, cost := make([]int, n), make([]int64, n)
	queries := make([][2]int64, n)
	for v := range next {
		next[v] = min(v+1, n-1)
		cost[v] = int64(10002 - 2*v)
		depth := n - 1 - v
		steps := int64(depth)
		switch v % 4 {
		case 0:
			steps /= 2
		case 1:
			steps++
		case 2:
			steps = horizon
		}
		// Increasing depths force new walks to join an existing suffix.
		queries[depth] = [2]int64{int64(v), steps}
	}
	cost[n-1] = 0
	ends, totals := checkedBatch(t, next, cost, queries)
	for i, q := range queries {
		x := q[0]
		y := min(x+q[1], int64(n-1))
		want := (y - x) * (10003 - x - y)
		if ends[i] != int(y) || !totals[i].IsInt64() || totals[i].Int64() != want {
			t.Fatalf("stem query %v got (%d,%v), want (%d,%d)", q, ends[i], totals[i], y, want)
		}
	}
}
