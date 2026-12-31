package expert

import (
	"math/big"
	"slices"
	"testing"
)

type warehouse struct {
	next []int
	cost []int64
}

func (w *warehouse) add(to int, drift int64) int {
	w.next = append(w.next, to)
	w.cost = append(w.cost, drift)
	return len(w.next) - 1
}

// Each lane lists an aisle length followed by the lengths of its spurs.
func (w *warehouse) hall(period int, station int64, lanes ...[]int) {
	start := len(w.next)
	for j := 0; j < period; j++ {
		drift := station
		if j == 0 {
			drift = 33
		}
		w.add(start+(j+1)%period, drift)
	}
	for j, lane := range lanes {
		gate := start + (period-1-j)%period
		first := len(w.next)
		for a := 0; a < lane[0]; a++ {
			gate = w.add(gate, int64(a-6))
		}
		for k, length := range lane[1:] {
			target := gate
			if k%2 != 0 {
				target = first + lane[0]/2
			}
			for s := 0; s < length; s++ {
				drift := int64(s - 13)
				if s == length-1 {
					drift = 18
				}
				target = w.add(target, drift)
			}
		}
	}
}

// Separate neighbouring physical waypoints in the scanner numbering.
func (w warehouse) shuffled() warehouse {
	n := len(w.next)
	id := func(j int) int {
		if j%2 == 0 {
			return n/2 + j/2
		}
		return j / 2
	}
	out := warehouse{make([]int, n), make([]int64, n)}
	for j, to := range w.next {
		out.next[id(j)] = id(to)
		out.cost[id(j)] = w.cost[j]
	}
	return out
}

func (w warehouse) walk(x int, steps int64) (int, int64) {
	var drift int64
	for ; steps > 0; steps-- {
		drift += w.cost[x]
		x = w.next[x]
	}
	return x, drift
}

func checkBatch(t *testing.T, w warehouse, queries [][2]int64, commonPeriod int64) {
	t.Helper()
	next := slices.Clone(w.next)
	cost := slices.Clone(w.cost)
	original := slices.Clone(queries)
	states, sums := Solve(w.next, w.cost, queries)
	if len(states) != len(queries) || len(sums) != len(queries) {
		t.Fatal("wrong answer lengths")
	}
	if !slices.Equal(next, w.next) || !slices.Equal(cost, w.cost) || !slices.Equal(original, queries) {
		t.Fatal("input mutated")
	}

	seen := make(map[*big.Int]bool)
	for i, q := range queries {
		x, steps := int(q[0]), q[1]
		var repeats int64
		if steps > 500 {
			// Every fixture reaches a circuit within fifteen steps.
			// Remove known whole periods at the end of this trip.
			repeats = (steps - 15) / commonPeriod
			steps -= repeats * commonPeriod
		}
		end, drift := w.walk(x, steps)
		want := big.NewInt(drift)
		if repeats > 0 {
			back, delta := w.walk(end, commonPeriod)
			if back != end {
				t.Fatal("invalid fixture period")
			}
			want.Add(want, new(big.Int).Mul(big.NewInt(repeats), big.NewInt(delta)))
		}
		if sums[i] == nil || seen[sums[i]] {
			t.Fatalf("nil or shared result at %d", i)
		}
		seen[sums[i]] = true
		if states[i] != end || sums[i].Cmp(want) != 0 {
			t.Fatalf("query %d %v got (%d, %v), want (%d, %v)", i, q, states[i], sums[i], end, want)
		}
		// Mutate each answer before inspecting its neighbours, including
		// both a replacement within one word and growth to several words.
		sums[i].SetInt64(474747)
		sums[i].Lsh(sums[i], 125)
	}
}

func exercise(t *testing.T, w warehouse, period int64) {
	t.Helper()
	w = w.shuffled()
	checkBatch(t, w, nil, period)
	checkBatch(t, w, [][2]int64{{0, 0}, {0, 1}, {0, 0}, {0, 1}}, period)
	var queries [][2]int64
	for x := len(w.next) - 1; x >= 0; x-- {
		for _, steps := range []int64{
			1_000_000_000_000_000, 0, 2, 3, 4, 5, 6, 7, 8, 10, 14, 15, 16,
			19, 20, 21, 93, 94, 95, 108, 109, 110, 205, 410,
			999_999_999_999_999, 1_000_000_000_000_000,
		} {
			queries = append(queries, [2]int64{int64(x), steps})
		}
	}
	checkBatch(t, w, queries, period)
	slices.Reverse(queries)
	checkBatch(t, w, queries, period)
}

func TestCartLayouts(t *testing.T) {
	for size := 1; size <= 3; size++ {
		var small warehouse
		small.hall(size, -9)
		exercise(t, small, int64(size))
	}
	var clipped warehouse
	clipped.hall(3, 9, []int{1})
	exercise(t, clipped, 3)

	var halls warehouse
	halls.hall(20, -8, []int{8, 7, 6, 7})
	halls.hall(5, 8, []int{2, 5, 4})
	exercise(t, halls, 20)

	var largest warehouse
	largest.hall(94, -5, []int{8, 7, 7, 7, 7}, []int{8, 7, 6, 7})
	// Discover all 109 distinct states on the first walk.
	checkBatch(t, largest, [][2]int64{{157, 109}, {157, 14}, {157, 15}, {157, 110}}, 94)
	exercise(t, largest, 94)
}

func TestSignedTotals(t *testing.T) {
	var w warehouse
	w.hall(5, -7, []int{2, 5, 4})
	queries := [][2]int64{
		{1, 9_000_000_000_000}, {1, 9_000_000_000_001},
		{15, 1_000_000_000_000_000}, {2, 0}, {15, 1_000_000_000_000_000},
		{8, 999_999_999_999_999}, {8, 1}, {3, 55},
	}
	// Exercise the full signed cost contract on the same hall layout.
	for _, rate := range []int64{-1_000_000, 1_000_000, -9000, 9000, 0} {
		for j := range w.cost {
			w.cost[j] = rate
		}
		checkBatch(t, w, queries, 5)
	}
}
