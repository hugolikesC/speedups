package engine

import (
	"math/big"
	"math/rand"
	"slices"
	"testing"
)

func unchangedSolve(t *testing.T, next []int, cost []int64, q [][2]int64) ([]int, []*big.Int) {
	t.Helper()
	beforeNext, beforeCost, beforeQ := slices.Clone(next), slices.Clone(cost), slices.Clone(q)
	states, sums := Solve(next, cost, q)
	if !slices.Equal(next, beforeNext) || !slices.Equal(cost, beforeCost) || !slices.Equal(q, beforeQ) {
		t.Fatal("inputs changed")
	}
	if len(states) != len(q) || len(sums) != len(q) {
		t.Fatalf("received lengths %d and %d for %d queries", len(states), len(sums), len(q))
	}
	seen := make(map[*big.Int]bool, len(q))
	for i, z := range sums {
		if z == nil || seen[z] {
			t.Fatalf("nil or repeated answer pointer for query %d", i)
		}
		seen[z] = true
	}
	return states, sums
}

func literalSteps(next []int, cost []int64, state int, ticks int64) (int, *big.Int) {
	if ticks > 200 {
		panic("literal comparison too large")
	}
	var sum, term big.Int
	for ; ticks > 0; ticks-- {
		sum.Add(&sum, term.SetInt64(cost[state]))
		state = next[state]
	}
	return state, &sum
}

func requireStep(t *testing.T, q [2]int64, got int, total *big.Int, want int, expected *big.Int) {
	t.Helper()
	if got != want || total.Cmp(expected) != 0 {
		t.Fatalf("query %v returned (%d, %v) expected (%d, %v)", q, got, total, want, expected)
	}
}

func TestSeededWalks(t *testing.T) {
	unchangedSolve(t, []int{0}, []int64{-1}, nil)
	for seed := int64(0); seed < 480; seed++ {
		r := rand.New(rand.NewSource(91375 + seed))
		n := 1 + r.Intn(72)
		next, cost := make([]int, n), make([]int64, n)
		for v := range next {
			switch seed % 6 {
			case 0:
				next[v] = r.Intn(n)
			case 1:
				next[v] = (v + 1) % n
			case 2:
				next[v] = v / 2
			case 3:
				next[v] = min(v+1, n-1)
			case 4:
				next[v] = v - v%5
				if v%5 != 4 && v+1 < n {
					next[v] = v + 1
				}
			case 5:
				next[v] = r.Intn(v + 1)
			}
			cost[v] = int64(r.Intn(2_000_001) - 1_000_000)
			if v%13 == 0 {
				cost[v] = 0
			}
		}
		q := make([][2]int64, 25)
		for i := range q {
			q[i] = [2]int64{int64(r.Intn(n)), int64(r.Intn(155))}
		}
		for i, steps := range []int64{0, 1, 2, 3, 15, 16, 17, int64(n), 2*int64(n) + 1} {
			q[i][1] = steps
		}
		q[23], q[24] = q[0], q[6]
		states, sums := unchangedSolve(t, next, cost, q)
		for i, query := range q {
			v, z := literalSteps(next, cost, int(query[0]), query[1])
			requireStep(t, query, states[i], sums[i], v, z)
		}
	}
}

func TestLongMergingSpine(t *testing.T) {
	const n = 20000
	const split = n / 2
	next, cost := make([]int, n), make([]int64, n)
	cost[0] = -1_000_000
	for v := 1; v < split; v++ {
		next[v], cost[v] = v-1, 17*int64(v)-91000
	}
	for v := split; v < n; v++ {
		next[v], cost[v] = 9800+v%97, 500000-int64(v)
	}
	q := make([][2]int64, n)
	for i := range q {
		v := (7919*i + 9999) % n
		depth := int64(v)
		if v >= split {
			depth = int64(next[v] + 1)
		}
		steps := [...]int64{1_000_000_000_000_000 - int64(i), depth, max(0, depth-1), depth + 1, 17, 1009, 1, 0}
		q[i] = [2]int64{int64(v), steps[i%8]}
	}
	states, sums := unchangedSolve(t, next, cost, q)
	for i, query := range q {
		x, k := query[0], query[1]
		if k == 0 {
			requireStep(t, query, states[i], sums[i], int(x), new(big.Int))
			continue
		}
		var part int64
		if x >= split {
			part = cost[x]
			x = int64(next[x])
			k--
		}
		// Descending arithmetic series followed by repetitions of state 0.
		used := min(k, x)
		part += 17*used*(2*x-used+1)/2 - 91000*used
		z := new(big.Int).Mul(big.NewInt(k-used), big.NewInt(cost[0]))
		z.Add(z, big.NewInt(part))
		requireStep(t, query, states[i], sums[i], int(x-used), z)
	}
}

func TestWideSignedAnswers(t *testing.T) {
	const huge int64 = 1_000_000_000_000_000
	next := []int{1, 2, 0, 4, 5, 3, 6, 7, 9, 8, 11, 12, 10, 12}
	cost := []int64{1000000, 1000000, 1000000, -1000000, -1000000, -1000000,
		1000000, -1000000, 999999, 1000000, 91, -400, 309, -31}
	var q [][2]int64
	for _, k := range []int64{huge, huge - 1, 9_000_000_000_000, 9_000_000_000_001,
		9_223_372_036_854, 9_223_372_036_855} {
		for v := range next {
			q = append(q, [2]int64{int64(v), k})
		}
	}
	states, sums := unchangedSolve(t, next, cost, q)
	for i, query := range q {
		x, k := int(query[0]), query[1]
		dest := x
		var z big.Int
		switch {
		case x < 8:
			if x < 6 {
				dest = x - x%3 + int((int64(x%3)+k)%3)
			}
			z.Mul(big.NewInt(k), big.NewInt(cost[x]))
		case x < 10:
			z.Mul(big.NewInt(k/2), big.NewInt(1999999))
			if k%2 == 1 {
				z.Add(&z, big.NewInt(cost[x]))
				dest = next[x]
			}
		default:
			// The three costs around this cycle cancel.
			if x == 13 {
				k--
				z.SetInt64(cost[x])
				x = next[x]
			}
			last, delta := literalSteps(next, cost, x, k%3)
			dest = last
			z.Add(&z, delta)
		}
		requireStep(t, query, states[i], sums[i], dest, &z)
	}
	if sums[0].IsInt64() || sums[3].IsInt64() || sums[0].Sign() != 1 || sums[3].Sign() != -1 {
		t.Fatal("missing wide signed coverage")
	}
}

func TestShortProbeCollisionsAndSavedReplies(t *testing.T) {
	const huge int64 = 1_000_000_000_000_000
	next, cost := make([]int, 1024), make([]int64, 1024)
	// All sixteen states occupy the same bit in a 64-bit visited mask.
	for i := 0; i < 16; i++ {
		next[64*i] = 64 * (i + 1)
		cost[64*i] = -950000 + int64(i)
	}
	next[64*15] = 64 * 4
	q := [][2]int64{{0, huge}, {0, huge}, {0, 16}, {0, 17}, {0, 4}, {0, 0}}
	states, sums := unchangedSolve(t, next, cost, q)
	_, lap := literalSteps(next, cost, 64*4, 12)
	for i, query := range q {
		k := query[1]
		var turns int64
		if k > 4 {
			turns = (k - 4) / 12
		}
		dest, part := literalSteps(next, cost, 0, k-12*turns)
		expected := new(big.Int).Mul(lap, big.NewInt(turns))
		expected.Add(expected, part)
		requireStep(t, query, states[i], sums[i], dest, expected)
	}

	saved := new(big.Int).Set(sums[1])
	sums[0].Add(sums[0], big.NewInt(103))
	sums[0].SetBit(sums[0], 180, 1)
	cost[0]++
	_, updated := unchangedSolve(t, next, cost, q)
	if sums[1].Cmp(saved) != 0 || updated[0].Cmp(new(big.Int).Add(saved, big.NewInt(1))) != 0 {
		t.Fatal("a duplicate or a later call shared mutable answer storage")
	}
}

func TestSparseFallbackAndCycleOffsets(t *testing.T) {
	// The first path outlasts the probe and enters the cycle at state 11.
	// The remaining starts cover every rotation of the signed lap.
	const m = 23
	next, cost := make([]int, 4096), make([]int64, 4096)
	for i := 0; i < m; i++ {
		next[i] = (i + 1) % m
		cost[i] = -999983 + 79000*int64(i)
	}
	next[m], cost[m] = 11, 1000000
	next[m+1], cost[m+1] = m, -81
	q := make([][2]int64, m+2)
	for i := range q {
		q[i] = [2]int64{int64(m + 1 - i), 1_000_000_000_000_000 - int64(i)}
	}
	states, sums := unchangedSolve(t, next, cost, q)
	_, lap := literalSteps(next, cost, 0, m)
	for i, query := range q {
		v, k := query[0], query[1]
		tail := max(0, v-m+1)
		turns := (k - tail) / m
		dest, part := literalSteps(next, cost, int(v), k-m*turns)
		expected := new(big.Int).Mul(lap, big.NewInt(turns))
		requireStep(t, query, states[i], sums[i], dest, expected.Add(expected, part))
	}
}
