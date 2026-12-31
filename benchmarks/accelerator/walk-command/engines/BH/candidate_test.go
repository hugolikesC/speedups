package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

const hugeSteps int64 = 1_000_000_000_000_000

func checkedBatch(t *testing.T, next []int, cost []int64, requests [][2]int64) ([]int, []*big.Int) {
	t.Helper()
	beforeNext, beforeCost := slices.Clone(next), slices.Clone(cost)
	beforeRequests := slices.Clone(requests)
	states, sums := Solve(next, cost, requests)
	if !slices.Equal(next, beforeNext) || !slices.Equal(cost, beforeCost) || !slices.Equal(requests, beforeRequests) {
		t.Fatal("input slices were modified")
	}
	if len(states) != len(requests) || len(sums) != len(requests) {
		t.Fatalf("returned %d states and %d sums for %d requests", len(states), len(sums), len(requests))
	}
	seen := make(map[*big.Int]bool, len(sums))
	for i, value := range sums {
		if value == nil || seen[value] {
			t.Fatalf("missing or repeated pointer at index %d", i)
		}
		seen[value] = true
	}
	return states, sums
}

func TestLiteralWorkflows(t *testing.T) {
	for seed := int64(1); seed <= 420; seed++ {
		rng := rand.New(rand.NewSource(seed))
		n := 1 + rng.Intn(41)
		next := make([]int, n)
		cost := make([]int64, n)
		for i := range next {
			next[i] = rng.Intn(n)
			cost[i] = int64(rng.Intn(2_000_001)) - 1_000_000
		}
		requests := make([][2]int64, 24)
		for i := range requests {
			count := i
			if i >= 12 {
				count = rng.Intn(5*n + 15)
			}
			requests[i] = [2]int64{int64(rng.Intn(n)), int64(count)}
		}
		requests[23] = requests[11]
		states, sums := checkedBatch(t, next, cost, requests)
		for i, request := range requests {
			v := int(request[0])
			var sum int64
			for step := int64(0); step < request[1]; step++ {
				sum += cost[v]
				v = next[v]
			}
			if states[i] != v || sums[i].Cmp(big.NewInt(sum)) != 0 {
				t.Fatalf("seed %d request %v gave (%d,%v), want (%d,%d)", seed, request, states[i], sums[i], v, sum)
			}
		}
	}
}

func TestDeepChain(t *testing.T) {
	// Before reaching zero, departing a positive vertex i charges
	// i^2 - (i-1)^2. Afterwards each step charges minus one million.
	const n = 20_000
	next := make([]int, n)
	cost := make([]int64, n)
	cost[0] = -1_000_000
	for i := 1; i < n; i++ {
		next[i] = i - 1
		cost[i] = int64(2*i - 1)
	}
	requests := make([][2]int64, n)
	for i := range requests {
		x := int64(n - 1 - i)
		steps := [6]int64{x / 2, x, x + 1, hugeSteps, 0, 9}
		requests[i] = [2]int64{x, steps[i%6]}
	}
	states, sums := checkedBatch(t, next, cost, requests)
	for i, request := range requests {
		x, steps := request[0], request[1]
		dest := max(x-steps, 0)
		extra := max(steps-x, 0)
		want := new(big.Int).Mul(big.NewInt(extra), big.NewInt(-1_000_000))
		want.Add(want, big.NewInt(x*x-dest*dest))
		if int64(states[i]) != dest || sums[i].Cmp(want) != 0 {
			t.Fatalf("chain request %v got (%d,%v), want (%d,%v)", request, states[i], sums[i], dest, want)
		}
	}
}

func TestSharedBranches(t *testing.T) {
	// Binary trees feeding all three phases of a ring. Input order first
	// explores a leaf and later discovers paths merging on its way down.
	const n = 2049
	for _, sign := range []int64{-1, 1} {
		next := make([]int, n)
		cost := make([]int64, n)
		next[0], next[1], next[2] = 1, 2, 0
		cost[0], cost[1], cost[2] = sign*1_000_000, sign*999_999, -sign*150_001
		for i := 3; i < n; i++ {
			next[i] = (i - 3) / 2
			cost[i] = int64(3*i - 4000)
		}
		requests := make([][2]int64, n)
		for i := range requests {
			requests[i] = [2]int64{int64(n - i - 1), hugeSteps - int64(i%7)}
		}
		states, sums := checkedBatch(t, next, cost, requests)
		for i, request := range requests {
			v, left := int(request[0]), request[1]
			var tail int64
			for v >= 3 {
				tail += cost[v]
				v = next[v]
				left--
			}
			want := new(big.Int).Mul(big.NewInt(left/3), big.NewInt(sign*1_849_998))
			for k := int64(0); k < left%3; k++ {
				tail += cost[v]
				v = (v + 1) % 3
			}
			want.Add(want, big.NewInt(tail))
			if states[i] != v || sums[i].Cmp(want) != 0 || sums[i].IsInt64() || sums[i].Sign() != int(sign) {
				t.Fatalf("merged request %v gave (%d,%v), want (%d,%v)", request, states[i], sums[i], v, want)
			}
		}
	}
}

func TestExtremesAndOwnership(t *testing.T) {
	next := []int{0, 1, 3, 2}
	cost := []int64{1_000_000, -1_000_000, 37, -37}
	checkedBatch(t, next, cost, nil)
	requests := [][2]int64{
		{0, hugeSteps}, {1, hugeSteps}, {2, hugeSteps}, {3, hugeSteps - 1},
		{0, hugeSteps}, {3, 0}, {2, 7}, {3, 8}, {2, 9}, {1, 1},
		{0, 9_223_372_036_854}, {0, 9_223_372_036_855},
		{1, 9_223_372_036_854}, {1, 9_223_372_036_855},
	}
	states, sums := checkedBatch(t, next, cost, requests)
	otherStates, otherSums := checkedBatch(t, next, cost, requests)
	for i, request := range requests {
		v, steps := int(request[0]), request[1]
		want := new(big.Int)
		if v <= 1 {
			want.Mul(big.NewInt(steps), big.NewInt(cost[v]))
		} else if steps%2 == 1 {
			want.SetInt64(cost[v])
			v = next[v]
		}
		if states[i] != v || otherStates[i] != v || sums[i].Cmp(want) != 0 || otherSums[i].Cmp(want) != 0 {
			t.Fatalf("unexpected answer for %v, want (%d,%v)", request, v, want)
		}
	}
	// Touch existing limbs and force growth. Check both same-batch
	// neighbors and all results from the second invocation.
	for i, sum := range sums {
		backup := new(big.Int).Set(sum)
		sum.SetInt64(23)
		sum.Lsh(sum, 256)
		for j, other := range otherSums {
			expected := sums[j]
			if i == j {
				expected = backup
			}
			if other.Cmp(expected) != 0 {
				t.Fatalf("changing index %d affected answer %d", i, j)
			}
		}
		sum.Set(backup)
	}
}

func TestLongRing(t *testing.T) {
	// Lift an increasing odd-number cost sequence to an unwrapped index.
	// Crossing each full period adds n^2. Prefixes within a lap are squares.
	const n = 20_003
	next := make([]int, n)
	cost := make([]int64, n)
	for i := range next {
		next[i] = (i + 1) % n
		cost[i] = int64(2*i + 1)
	}
	var requests [][2]int64
	for _, x := range []int64{n - 2, 0, n / 2, n - 1, 1} {
		for _, steps := range []int64{9, n - 1, n, n + 1, 3*n - 1, hugeSteps - 1, hugeSteps} {
			requests = append(requests, [2]int64{x, steps})
		}
	}
	states, sums := checkedBatch(t, next, cost, requests)
	for i, request := range requests {
		x := request[0]
		lifted := x + request[1]
		dest := lifted % n
		want := new(big.Int).Mul(big.NewInt(lifted/n), big.NewInt(n*n))
		want.Add(want, big.NewInt(dest*dest-x*x))
		if states[i] != int(dest) || sums[i].Cmp(want) != 0 {
			t.Fatalf("ring request %v gave (%d,%v), want (%d,%v)", request, states[i], sums[i], dest, want)
		}
	}
}

func TestSparseTraceBoundary(t *testing.T) {
	// In a batch of four, 64 steps is the exact sparse work boundary. The
	// first trace repeats, the second fills the trace, and 65 uses the index.
	const n = 4 * 64 * 64
	next := make([]int, n)
	cost := make([]int64, n)
	for i := range next {
		next[i] = (i + 1) % n
		cost[i] = int64(i - 107)
	}
	next[18] = 7
	requests := [][2]int64{{0, 64}, {100, 64}, {101, 65}, {6, 63}}
	states, sums := checkedBatch(t, next, cost, requests)
	for i, q := range requests {
		state := int(q[0])
		var sum int64
		for step := int64(0); step < q[1]; step++ {
			sum += cost[state]
			state = next[state]
		}
		if states[i] != state || sums[i].Cmp(big.NewInt(sum)) != 0 {
			t.Fatalf("sparse query %v got (%d,%v), want (%d,%d)", q, states[i], sums[i], state, sum)
		}
	}
}
