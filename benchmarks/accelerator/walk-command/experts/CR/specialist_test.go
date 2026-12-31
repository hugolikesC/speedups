package expert

import (
	"math/big"
	"slices"
	"testing"
)

func checkBatch(t *testing.T, next []int, cost []int64, qs [][2]int64, reference func(int, int64) (int, *big.Int)) {
	t.Helper()
	savedNext, savedCost, savedQs := slices.Clone(next), slices.Clone(cost), slices.Clone(qs)
	ends, totals := Solve(next, cost, qs)
	if !slices.Equal(next, savedNext) || !slices.Equal(cost, savedCost) || !slices.Equal(qs, savedQs) {
		t.Fatal("input changed")
	}
	if len(ends) != len(qs) || len(totals) != len(qs) {
		t.Fatalf("got lengths %d and %d for %d previews", len(ends), len(totals), len(qs))
	}
	distinct := make(map[*big.Int]bool)
	for i, q := range qs {
		end, total := reference(int(q[0]), q[1])
		got := totals[i]
		if got == nil || distinct[got] || ends[i] != end || got.Cmp(total) != 0 {
			t.Fatalf("preview %d %v got (%d,%v), want (%d,%v)", i, q, ends[i], got, end, total)
		}
		distinct[got] = true
		// Force writable low digits to change before inspecting duplicates.
		got.SetInt64(123456789)
	}
}

func shortPreviews(t *testing.T, next []int, cost []int64) {
	t.Helper()
	direct := func(x int, steps int64) (int, *big.Int) {
		var sum int64
		for j := int64(0); j < steps; j++ {
			sum += cost[x]
			x = next[x]
		}
		return x, big.NewInt(sum)
	}
	checkBatch(t, next, cost, nil, direct)
	// Start near the end first to expose partially populated suffixes.
	var qs [][2]int64
	for x := len(next) - 1; x >= 0; x-- {
		for steps := 2*len(next) + 1; steps >= 0; steps-- {
			qs = append(qs, [2]int64{int64(x), int64(steps)})
		}
	}
	checkBatch(t, next, cost, qs, direct)
	slices.Reverse(qs)
	checkBatch(t, next, cost, qs, direct)
}

func TestShortClips(t *testing.T) {
	for n := 1; n < 8; n++ {
		next := make([]int, n)
		cost := make([]int64, n)
		for i := range next {
			next[i] = i + 1
			cost[i] = int64(3*i - 6)
		}
		for loop := 0; loop < n; loop++ {
			next[n-1] = loop
			shortPreviews(t, next, cost)
		}
	}
}

func TestAdjacentClips(t *testing.T) {
	// One 75-frame title/reveal/loop/poster clip, then a six-frame clip.
	next := make([]int, 81)
	cost := make([]int64, 81)
	for i := range next {
		next[i] = i + 1
		cost[i] = int64(89*i - 4000)
	}
	next[5], next[73], next[74], next[80] = 20, 29, 74, 78
	cost[0], cost[6], cost[20], cost[29], cost[74] = 12000, 15000, 20000, 10450, -28750
	shortPreviews(t, next, cost)
}

func TestLongPreviews(t *testing.T) {
	// Title paths 0 and 1,2 merge into 3,4. Frames 5 and 6 alternate.
	next := []int{3, 2, 3, 4, 5, 6, 5, 7}
	const h int64 = 1_000_000_000_000_000
	for _, pair := range [][2]int64{{18200, 8200}, {3000, -3000}, {1800, -7999}, {1000000, 999999}, {-999999, -1000000}} {
		cost := []int64{10001, 11002, -5000, 30000, -8100, pair[0], pair[1], -30000}
		shortPreviews(t, next, cost)
		var qs [][2]int64
		for _, x := range []int64{6, 1, 4, 0, 2, 7, 5, 3, 7} {
			for _, steps := range []int64{h, h, h - 1, h / 2, 123456789101} {
				qs = append(qs, [2]int64{x, steps})
			}
		}

		// Sum the known path into frame 5, then count alternating pairs.
		// The independent poster never leaves its own state.
		lead := []int64{3, 4, 3, 2, 1, 0, 1}
		formula := func(x int, steps int64) (int, *big.Int) {
			if x == 7 {
				return 7, new(big.Int).Mul(big.NewInt(steps), big.NewInt(cost[7]))
			}
			var fixed int64
			count := lead[x]
			for j := int64(0); j < count; j++ {
				fixed += cost[x]
				x = next[x]
			}
			remaining := steps - count
			if remaining%2 != 0 {
				fixed += cost[5]
				x = 6
			}
			total := new(big.Int).Mul(big.NewInt(remaining/2), big.NewInt(pair[0]+pair[1]))
			return x, total.Add(total, big.NewInt(fixed))
		}
		checkBatch(t, next, cost, qs, formula)
	}
}

func TestSignedCarries(t *testing.T) {
	for _, laps := range []int64{0, 1, 18446744073709, 18446744073710, 1_000_000_000_000_000} {
		for _, cycle := range []int64{-1000000, 0, 1000000} {
			for _, delta := range []int64{-1000000, -700000, 0, 700000, 1000000} {
				var out amount
				got := out.set(laps, cycle, delta)
				want := new(big.Int).Mul(big.NewInt(laps), big.NewInt(cycle))
				want.Add(want, big.NewInt(delta))
				if got.Cmp(want) != 0 {
					t.Fatalf("%d * %d + %d yielded %v, want %v", laps, cycle, delta, got, want)
				}
			}
		}
	}
}

func TestHighFrameNumbers(t *testing.T) {
	// The final six-frame run ends at the maximum exclusive index.
	const n = 200000
	next := make([]int, n)
	cost := make([]int64, n)
	for i := range next {
		next[i] = i + 1
		cost[i] = -2000
	}
	for start := 0; start < n-6; start += 4000 {
		limit := min(start+4000, n-6)
		next[start+6], next[limit-2], next[limit-1] = start+28, start+75, limit-1
		cost[start], cost[start+7], cost[start+28], cost[start+75], cost[limit-1] = 14000, 14000, 22000, 8000, -29000
	}
	next[n-1] = n - 5
	qs := [][2]int64{{n - 2, 2}, {n - 6, 33}, {n - 1, 37}, {196000, 4200}, {n - 7, 55}, {n - 4, 53}, {0, 11}}
	checkBatch(t, next, cost, qs, func(x int, steps int64) (int, *big.Int) {
		var total int64
		for i := int64(0); i < steps; i++ {
			total += cost[x]
			x = next[x]
		}
		return x, big.NewInt(total)
	})
}
