package expert

import (
	"math/big"
	"slices"
	"testing"
)

type crewSpec struct {
	circuit int
	lists   []int
}

// Lay out appointments by alternating low and high identifiers. Successive
// lists enter two different buildings, with some sharing an entry point.
func testRoutes(crews ...crewSpec) ([]int, []int64, []int) {
	n := 0
	for _, c := range crews {
		n += c.circuit
		for _, k := range c.lists {
			n += k
		}
	}
	next, cost, order := make([]int, n), make([]int64, n), make([]int, n)
	for i := range order {
		id := i / 2
		if i%2 != 0 {
			id = n - 1 - id
		}
		order[i] = id
		cost[id] = int64((7*i+3)%17 - 8)
	}
	pos := 0
	for _, c := range crews {
		start := pos
		for j := 0; j < c.circuit; j++ {
			next[order[pos]] = order[start+(j+1)%c.circuit]
			pos++
		}
		for h, size := range c.lists {
			for k := 0; k < size; k++ {
				target := start + 3*(h%2)
				if k+1 < size {
					target = pos + 1
				}
				next[order[pos]] = order[target]
				pos++
			}
		}
	}
	return next, cost, order
}

type forecast struct {
	end int
	sum *big.Int
}

func checkBatch(t *testing.T, next []int, cost []int64, qs [][2]int64, want []forecast) {
	t.Helper()
	beforeNext, beforeCost, beforeQ := slices.Clone(next), slices.Clone(cost), slices.Clone(qs)
	ends, totals := Solve(next, cost, qs)
	if !slices.Equal(beforeNext, next) || !slices.Equal(beforeCost, cost) || !slices.Equal(beforeQ, qs) {
		t.Fatal("an input changed")
	}
	if len(ends) != len(qs) || len(totals) != len(qs) || len(want) != len(qs) {
		t.Fatalf("unexpected result lengths %d and %d for %d requests", len(ends), len(totals), len(qs))
	}
	seen := make(map[*big.Int]bool)
	for i, w := range want {
		if ends[i] != w.end || totals[i] == nil || totals[i].Cmp(w.sum) != 0 {
			t.Fatalf("request %d %v got (%d,%v), want (%d,%v)", i, qs[i], ends[i], totals[i], w.end, w.sum)
		}
		if seen[totals[i]] {
			t.Fatalf("shared output pointer for request %d", i)
		}
		seen[totals[i]] = true
	}
	if len(totals) > 1 {
		totals[0].SetInt64(12345)
		for i := 1; i < len(totals); i++ {
			if totals[i].Cmp(want[i].sum) != 0 {
				t.Fatalf("mutation reached result %d", i)
			}
		}
	}
}

func TestCircuitAndBacklogBoundaries(t *testing.T) {
	settings := [][]crewSpec{
		{{1, nil}},
		{{203, nil}},
		{{6, []int{1, 1}}, {23, []int{7}}, {153, []int{7, 7, 7, 7, 7, 7, 7, 1}}},
	}
	for _, crews := range settings {
		next, cost, order := testRoutes(crews...)
		checkBatch(t, next, cost, nil, nil)
		checkBatch(t, next, cost, [][2]int64{{0, 0}, {0, 1}, {0, 0}},
			[]forecast{{0, big.NewInt(0)}, {next[0], big.NewInt(cost[0])}, {0, big.NewInt(0)}})
		var qs [][2]int64
		var want []forecast
		// Discover the end of each list before its earlier appointments.
		for j := len(order) - 1; j >= 0; j-- {
			for _, steps := range []int64{2, 0, 1, 3, 4, 5, 6, 7, 8, 23, 29, 203, 204, 501, 2} {
				x := order[j]
				qs = append(qs, [2]int64{int64(x), steps})
				var sum int64
				for k := int64(0); k < steps; k++ {
					sum += cost[x]
					x = next[x]
				}
				want = append(want, forecast{x, big.NewInt(sum)})
			}
		}
		checkBatch(t, next, cost, qs, want)
	}
}

func TestLongSignedBalances(t *testing.T) {
	const horizon int64 = 1_000_000_000_000_000
	next, cost, order := testRoutes(crewSpec{23, []int{7}})
	for _, sign := range []int64{-1, 1} {
		for i, x := range order {
			cost[x] = sign * 1_000_000
			if i >= 23 {
				cost[x] = -27 * sign
			}
		}
		var qs [][2]int64
		var want []forecast
		for _, start := range []int{23, 26, 22, 0, 29, 23} {
			for _, steps := range []int64{horizon, horizon - 1, 7, 23, 999_999, horizon} {
				qs = append(qs, [2]int64{int64(order[start]), steps})
				phase, backlog := int64(start), int64(0)
				if start >= 23 {
					phase, backlog = 0, int64(30-start)
				}
				regular := steps - backlog
				total := new(big.Int).Mul(big.NewInt(regular), big.NewInt(sign*1_000_000))
				total.Sub(total, big.NewInt(27*sign*backlog))
				want = append(want, forecast{order[(phase+regular)%23], total})
			}
		}
		checkBatch(t, next, cost, qs, want)
	}
}

func TestZeroNetAndWraparound(t *testing.T) {
	// The horizon leaves one departure after complete laps around three visits.
	const n int64 = 1_000_000_000_000_000
	checkBatch(t, []int{2, 0, 1}, []int64{5, -7, 2},
		[][2]int64{{1, n}, {0, n - 1}, {0, n}, {2, n}, {1, n}},
		[]forecast{{0, big.NewInt(-7)}, {0, big.NewInt(0)}, {2, big.NewInt(5)},
			{1, big.NewInt(2)}, {0, big.NewInt(-7)}})
}

func TestLastDepartureCrossesSignedLimit(t *testing.T) {
	// The complete laps leave 15807 units of headroom. One starting
	// phase adds 19000, the other adds only 1000.
	const laps int64 = (1<<63 - 1) / 20_000
	const steps = 2 * laps
	for _, sign := range []int64{-1, 1} {
		cost := []int64{19_000 * sign, 1_000 * sign}
		full := big.NewInt(sign * 20_000 * laps)
		first := new(big.Int).Add(full, big.NewInt(cost[0]))
		second := new(big.Int).Add(full, big.NewInt(cost[1]))
		checkBatch(t, []int{1, 0}, cost,
			[][2]int64{{0, steps}, {0, steps + 1}, {1, steps + 1}, {0, steps + 1}},
			[]forecast{{0, full}, {1, first}, {0, second}, {1, first}})
	}
}
