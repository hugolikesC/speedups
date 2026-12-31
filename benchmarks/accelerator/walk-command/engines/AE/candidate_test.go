package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

func checkWorkflow(t *testing.T, next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	t.Helper()
	oldNext, oldCost, oldQueries := slices.Clone(next), slices.Clone(cost), slices.Clone(queries)
	ends, sums := Solve(next, cost, queries)
	if len(ends) != len(queries) || len(sums) != len(queries) {
		t.Fatalf("lengths %d and %d for %d requests", len(ends), len(sums), len(queries))
	}
	if !slices.Equal(next, oldNext) || !slices.Equal(cost, oldCost) || !slices.Equal(queries, oldQueries) {
		t.Fatal("input changed")
	}
	seen := make(map[*big.Int]bool, len(sums))
	for i, s := range sums {
		if s == nil || seen[s] {
			t.Fatalf("missing or shared sum at index %d", i)
		}
		seen[s] = true
	}
	return ends, sums
}

// This oracle is used only for small durations.
func checkLiteral(t *testing.T, next []int, cost []int64, queries [][2]int64) {
	t.Helper()
	ends, sums := checkWorkflow(t, next, cost, queries)
	for i, q := range queries {
		v := int(q[0])
		var sum int64
		for step := int64(0); step < q[1]; step++ {
			sum += cost[v]
			v = next[v]
		}
		if ends[i] != v || !sums[i].IsInt64() || sums[i].Int64() != sum {
			t.Fatalf("query %v got (%d, %s) want (%d, %d) next %v cost %v",
				q, ends[i], sums[i], v, sum, next, cost)
		}
	}
}

func TestSeededWorkflows(t *testing.T) {
	rng := rand.New(rand.NewSource(916027))
	checkLiteral(t, []int{0}, []int64{1}, nil)
	for trial := 0; trial < 512; trial++ {
		n := 1 + rng.Intn(55)
		next, cost := make([]int, n), make([]int64, n)
		for i := range next {
			next[i] = rng.Intn(n)
			cost[i] = int64(rng.Intn(2000001) - 1000000)
		}
		queries := make([][2]int64, 32)
		for i := range queries {
			queries[i] = [2]int64{int64(rng.Intn(n)), int64(rng.Intn(201))}
		}
		for i, steps := range []int{0, 1, 2, 3, n - 1, n, n + 1} {
			queries[i][1] = int64(steps)
		}
		queries[19] = queries[8]
		queries[31] = queries[8]
		checkLiteral(t, next, cost, queries)
	}
}

func TestManyMergingStarts(t *testing.T) {
	// Ten thousand leaves enter the top of one descending chain.
	// State zero then charges a fixed negative amount forever.
	const n = 20000
	const top = n/2 - 1
	next, cost := make([]int, n), make([]int64, n)
	cost[0] = -1000000
	for i := 1; i < n; i++ {
		next[i] = min(i-1, top)
		cost[i] = int64(i)
	}
	queries := make([][2]int64, n)
	for i := range queries {
		x := int64((i + n/2) % n)
		depth := min(x, int64(top+1))
		var steps int64
		switch i % 5 {
		case 0:
			steps = 1_000_000_000_000_000 - int64(i)
		case 1:
			steps = depth
		case 2:
			steps = max(0, depth-1)
		case 3:
			steps = depth + 1
		default:
			steps = 3
		}
		queries[i] = [2]int64{x, steps}
	}
	ends, sums := checkWorkflow(t, next, cost, queries)
	for i, q := range queries {
		v, remaining := q[0], q[1]
		var subtotal int64
		if v > top && remaining > 0 {
			subtotal = v
			v = top
			remaining--
		}
		used := min(remaining, v)
		subtotal += used * (2*v - used + 1) / 2
		want := new(big.Int).Mul(big.NewInt(remaining-used), big.NewInt(-1000000))
		want.Add(want, big.NewInt(subtotal))
		if ends[i] != int(v-used) || sums[i].Cmp(want) != 0 {
			t.Fatalf("merged query %v got (%d, %s) want (%d, %s)", q, ends[i], sums[i], v-used, want)
		}
	}
}

func TestLargeRotatedCycles(t *testing.T) {
	// Setting cost[v] = rate + next[v] - v makes the nonconstant
	// contributions telescope, independently of the number of turns.
	const n = 20000
	next, cost := make([]int, n), make([]int64, n)
	queries := make([][2]int64, n)
	for i := range next {
		next[i] = (i + 1) % n
		queries[i] = [2]int64{int64(n - 1 - i), 1_000_000_000_000_000 - int64(3*i)}
	}
	for _, rate := range []int64{900000, -900000, 0} {
		for i, v := range next {
			cost[i] = rate + int64(v-i)
		}
		ends, sums := checkWorkflow(t, next, cost, queries)
		for i, q := range queries {
			target := (q[0] + q[1]) % n
			var want, correction big.Int
			want.Mul(big.NewInt(rate), big.NewInt(q[1]))
			want.Add(&want, correction.SetInt64(target-q[0]))
			if ends[i] != int(target) || sums[i].Cmp(&want) != 0 {
				t.Fatalf("rate %d query %v got (%d, %s) want (%d, %s)",
					rate, q, ends[i], sums[i], target, &want)
			}
		}
	}
}

func TestSignedCarryAndOwnership(t *testing.T) {
	const power int64 = 1 << 48
	const horizon int64 = 1_000_000_000_000_000
	next := []int{0, 0, 0, 3, 3, 3, 6, 7, 8, 8, 10, 10, 13, 12}
	cost := []int64{65536, -1, 65536, -65536, 1, -65536, 1000000, -1000000, 1, -50, -1, 50, 1000000, -1000000}
	queries := [][2]int64{
		{1, power + 1}, {2, power}, {4, power + 1}, {5, power},
		{6, horizon}, {7, horizon}, {9, 4}, {11, 4}, {12, horizon - 1},
		{13, horizon}, {1, power + 1}, {12, 0}, {12, 0},
	}
	destinations := []int{0, 0, 3, 3, 6, 7, 8, 10, 13, 13, 0, 12, 12}
	want := []string{
		"18446744073709551615", "18446744073709551616",
		"-18446744073709551615", "-18446744073709551616",
		"1000000000000000000000", "-1000000000000000000000",
		"-47", "47", "1000000", "0", "18446744073709551615", "0", "0",
	}
	ends, sums := checkWorkflow(t, next, cost, queries)
	if !slices.Equal(ends, destinations) {
		t.Fatalf("destinations %v want %v", ends, destinations)
	}
	for i, s := range sums {
		if s.String() != want[i] {
			t.Fatalf("query %v got %s want %s", queries[i], s, want[i])
		}
	}
	sums[0].SetInt64(-17)
	sums[11].SetInt64(5)
	if sums[10].String() != want[10] || sums[12].Sign() != 0 {
		t.Fatal("duplicate answers share storage")
	}
	cost[0] = 1
	_, fresh := checkWorkflow(t, next, cost, queries[:1])
	if fresh[0].Cmp(big.NewInt(power-1)) != 0 || sums[10].String() != want[10] {
		t.Fatal("results leaked across calls")
	}
}

func TestSparseShortTrips(t *testing.T) {
	// Every state on this path has identical low six bits. The walk
	// visits distinct states until it reaches a cycle of length three.
	const n = 8192
	next, cost := make([]int, n), make([]int64, n)
	for i := range next {
		next[i], cost[i] = i, int64(1000-i)
	}
	for i := 0; i < 50; i++ {
		next[64*i] = 64 * (i + 1)
	}
	next[64*50] = 64 * 48
	var queries [][2]int64
	for _, start := range []int64{0, 36, 45, 48} {
		for steps := int64(0); steps <= 32; steps++ {
			queries = append(queries, [2]int64{64 * start, steps})
		}
	}
	checkLiteral(t, next, cost, queries)
	queries = append(queries, [2]int64{0, 33}, [2]int64{0, 49}, [2]int64{0, 82})
	checkLiteral(t, next, cost, queries)
}

func TestInterleavedComponents(t *testing.T) {
	// Three components have trees entering at different cycle rotations.
	next := []int{1, 2, 3, 4, 2, 4, 5, 5, 9, 10, 8, 10, 11, 12, 14, 14, 15, 13}
	cost := []int64{3, -7, 9, 8, -5, -20, 15, 4, 70, -3, -67, 9, 4, -2, 1, -11, -19, 34}
	var queries [][2]int64
	for steps := int64(0); steps < 48; steps++ {
		for _, start := range []int64{0, 17, 16, 7, 8, 2, 12, 4, 5, 13, 11, 6, 17, 0} {
			queries = append(queries, [2]int64{start, steps})
		}
	}
	checkLiteral(t, next, cost, queries)
}
