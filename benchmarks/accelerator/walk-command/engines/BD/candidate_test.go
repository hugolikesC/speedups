package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

func captureBD(t *testing.T, next []int, cost []int64, q [][2]int64) ([]int, []*big.Int) {
	t.Helper()
	n0, c0, q0 := slices.Clone(next), slices.Clone(cost), slices.Clone(q)
	ends, sums := Solve(next, cost, q)
	if !slices.Equal(next, n0) || !slices.Equal(cost, c0) || !slices.Equal(q, q0) {
		t.Fatal("mutated input")
	}
	if len(ends) != len(q) || len(sums) != len(q) {
		t.Fatalf("lengths %d and %d for %d queries", len(ends), len(sums), len(q))
	}
	for i, v := range sums {
		if v == nil {
			t.Fatalf("missing amount for query %d", i)
		}
	}
	return ends, sums
}

func literalBD(t *testing.T, seed int64, next []int, cost []int64, q [][2]int64) {
	t.Helper()
	ends, sums := captureBD(t, next, cost, q)
	for i, ask := range q {
		x := int(ask[0])
		var sum int64
		for k := int64(0); k < ask[1]; k++ {
			sum += cost[x]
			x = next[x]
		}
		if ends[i] != x || sums[i].Cmp(big.NewInt(sum)) != 0 {
			t.Fatalf("seed %d query %d %v got (%d, %s) want (%d, %d)", seed, i, ask, ends[i], sums[i], x, sum)
		}
	}
}

func TestSeededBD(t *testing.T) {
	literalBD(t, -1, []int{0}, []int64{-1}, nil)
	for seed := int64(1); seed <= 512; seed++ {
		r := rand.New(rand.NewSource(seed))
		n := 1 + r.Intn(80)
		next := make([]int, n)
		cost := make([]int64, n)
		for i := range next {
			next[i] = r.Intn(n)
			cost[i] = int64(r.Intn(2_000_001) - 1_000_000)
		}
		q := make([][2]int64, 36)
		for i := range q {
			q[i] = [2]int64{int64(r.Intn(n)), int64(r.Intn(210))}
		}
		for i, ticks := range []int64{0, 1, 2, 15, 16, 17, 18, 90} {
			q[i][1] = ticks
		}
		q[35] = q[7]
		literalBD(t, seed, next, cost, q)
		literalBD(t, seed, next, cost, q[:8])
	}
}

func TestMergingBD(t *testing.T) {
	const n = 20_000
	next := make([]int, n)
	cost := make([]int64, n)
	q := make([][2]int64, n)
	for i := range next {
		switch {
		case i == 0:
			next[i], cost[i] = 0, -5
		case i < n/2:
			next[i], cost[i] = i-1, 3
		default:
			next[i], cost[i] = n/2-1, 7
		}
		ticks := int64((i * 7919) % 30000)
		if i%7 == 0 {
			ticks = 1_000_000_000_000_000
		}
		q[n-1-i] = [2]int64{int64(i), ticks}
	}
	ends, sums := captureBD(t, next, cost, q)
	for i, ask := range q {
		start, ticks := ask[0], ask[1]
		depth := min(start, int64(n/2))
		used := min(ticks, depth)
		want := 3*used - 5*(ticks-used)
		end := int(depth - used)
		if ticks == 0 {
			end = int(start)
		} else if start >= n/2 {
			want += 4
		}
		if ends[i] != end || sums[i].Cmp(big.NewInt(want)) != 0 {
			t.Fatalf("merging query %v got (%d, %s) want (%d, %d)", ask, ends[i], sums[i], end, want)
		}
	}
}

func TestHugeBD(t *testing.T) {
	const limit int64 = 1_000_000_000_000_000
	next := []int{1, 1, 1, 4, 4, 4, 7, 6, 9, 8, 11, 10}
	cost := []int64{900000, 1000000, -900000, -900000, -1000000, 900000, 1000000, 1000000, -1000000, -1000000, 1000000, -1000000}
	q := [][2]int64{
		{1, limit}, {4, limit}, {6, limit}, {8, limit}, {6, limit - 1}, {8, limit - 1},
		{10, limit}, {11, limit - 1}, {0, 18_446_744_073_710}, {2, 18_446_744_073_711},
		{3, 18_446_744_073_710}, {5, 18_446_744_073_711}, {6, limit}, {8, limit}, {6, 0}, {6, 0},
		{1, 9_223_372_036_854}, {4, 9_223_372_036_855},
	}
	ends, sums := captureBD(t, next, cost, q)
	for i, ask := range q {
		start, ticks := int(ask[0]), ask[1]
		end := start
		want := new(big.Int)
		if ticks != 0 {
			end = next[start]
			if start >= 6 && ticks%2 == 0 {
				end = start
			}
			if start >= 10 {
				want.SetInt64((ticks % 2) * cost[start])
			} else {
				want.Mul(big.NewInt(ticks-1), big.NewInt(cost[next[start]]))
				want.Add(want, big.NewInt(cost[start]))
			}
		}
		if ends[i] != end || sums[i].Cmp(want) != 0 {
			t.Fatalf("wide query %v got (%d, %s) want (%d, %s)", ask, ends[i], sums[i], end, want)
		}
	}
	_, again := captureBD(t, next, cost, q)
	for i, pair := range [][2]int{{2, 12}, {3, 13}, {14, 15}} {
		first, second := pair[0], pair[1]
		copyOfValue := new(big.Int).Set(sums[first])
		sums[first].SetInt64(int64(19 + i))
		if sums[second].Cmp(copyOfValue) != 0 || again[first].Cmp(copyOfValue) != 0 {
			t.Fatalf("shared output storage for query %d", first)
		}
	}
}

func TestMaskAndLongCycleBD(t *testing.T) {
	next := make([]int, 193)
	cost := make([]int64, 193)
	next[0], next[64], next[128], next[192] = 64, 128, 192, 64
	cost[0], cost[64], cost[128], cost[192] = -9, 4, -15, 20
	literalBD(t, -2, next, cost, [][2]int64{{0, 16}, {64, 201}, {0, 202}, {128, 17}, {192, 18}})

	const n = 20_000
	next = make([]int, n)
	cost = make([]int64, n)
	for i := range next {
		next[i] = (i + 1) % n
		cost[i] = 1_000_000
		if i >= n/2 {
			cost[i] = -1_000_000
		}
	}
	cost[n-1]++
	// Each whole cycle adds one. The second half subtracts 9,999,999,999.
	const ticks int64 = 500_000_000*n + n/2
	for _, sign := range []int64{1, -1} {
		q := [][2]int64{{n / 2, ticks}, {0, ticks}, {0, 499_999_999*n + n/2}, {n / 2, 9_999_999_999*n + n/2}}
		ends, sums := captureBD(t, next, cost, q)
		for i, want := range []int64{-9_499_999_999, 10_500_000_000, 10_499_999_999, 0} {
			if ends[i] != (int(q[i][0])+n/2)%n || sums[i].Cmp(big.NewInt(sign*want)) != 0 {
				t.Fatalf("cycle query %v sign %d got (%d, %s)", q[i], sign, ends[i], sums[i])
			}
		}
		for i := range cost {
			cost[i] = -cost[i]
		}
	}
}
