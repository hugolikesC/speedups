package expert

import (
	"math/big"
	"slices"
	"testing"
)

// Catalogue numbers wrap in reverse order. Trails either extend a single
// long introduction or alternate between a highlight and a shared suffix.
func gallery(next []int, cost []int64, base, size, period int, chain bool) []int {
	clips := make([]int, size)
	for j := range clips {
		clips[j] = base + (size+3-j)%size
	}
	for i, x := range clips[:period] {
		next[x] = clips[(i+1)%period]
		cost[x] = int64((13*i+9)%47 - 18)
	}
	for start := period; start < size; start += 6 {
		target := 0
		if start > period {
			switch {
			case chain:
				target = start - 6
			case (start-period)%12 == 0:
				target = period + 2
			default:
				target = period - 1
			}
		}
		end := min(start+6, size)
		for i := start; i < end; i++ {
			x := clips[i]
			cost[x] = int64((17*i+7)%66 - 42)
			if i+1 < end {
				next[x] = clips[i+1]
			} else {
				next[x] = clips[target]
			}
		}
	}
	return clips
}

// Independent control for long previews. A round doubles the length of
// every jump using disjoint source and destination buffers.
func doubleJumps(next []int, cost []int64, q [][2]int64) ([]int, []big.Int) {
	states := make([]int, len(q))
	expected := make([]big.Int, len(q))
	var largest int64
	for i, pair := range q {
		states[i] = int(pair[0])
		largest = max(largest, pair[1])
	}
	jump, twice := slices.Clone(next), make([]int, len(next))
	drift, combined := make([]big.Int, len(next)), make([]big.Int, len(next))
	for x, value := range cost {
		drift[x].SetInt64(value)
	}
	for bit := int64(1); bit <= largest; bit <<= 1 {
		for i, pair := range q {
			if pair[1]&bit != 0 {
				state := states[i]
				expected[i].Add(&expected[i], &drift[state])
				states[i] = jump[state]
			}
		}
		if bit > largest/2 {
			break
		}
		for x, mid := range jump {
			twice[x] = jump[mid]
			combined[x].Add(&drift[x], &drift[mid])
		}
		jump, twice = twice, jump
		drift, combined = combined, drift
	}
	return states, expected
}

func checkGuide(t *testing.T, next []int, cost []int64, q [][2]int64, long bool) {
	t.Helper()
	savedNext, savedCost, savedQueries := slices.Clone(next), slices.Clone(cost), slices.Clone(q)
	var want []int
	var amounts []big.Int
	if long {
		want, amounts = doubleJumps(next, cost, q)
	} else {
		want, amounts = make([]int, len(q)), make([]big.Int, len(q))
		for i, pair := range q {
			x := int(pair[0])
			var sum int64
			for range pair[1] {
				sum += cost[x]
				x = next[x]
			}
			want[i] = x
			amounts[i].SetInt64(sum)
		}
	}
	states, totals := Solve(next, cost, q)
	if !slices.Equal(next, savedNext) || !slices.Equal(cost, savedCost) || !slices.Equal(q, savedQueries) {
		t.Fatal("modified input")
	}
	if len(states) != len(q) || len(totals) != len(q) {
		t.Fatal("wrong answer lengths")
	}
	seen := make(map[*big.Int]bool)
	for i, pair := range q {
		got := totals[i]
		if got == nil || seen[got] {
			t.Fatalf("missing or shared integer at query %d", i)
		}
		if states[i] != want[i] || got.Cmp(&amounts[i]) != 0 {
			t.Fatalf("query %v gave (%d, %v), want (%d, %v)", pair, states[i], got, want[i], &amounts[i])
		}
		seen[got] = true
		got.SetInt64(987654321) // Any shared backing storage can corrupt a later answer.
	}
}

func TestGuideShort(t *testing.T) {
	for _, spec := range [][2]int{{1, 1}, {2, 2}, {4, 4}, {5, 5}, {6, 5}, {12, 8}, {36, 9}, {131, 47}} {
		next, cost := make([]int, spec[0]), make([]int64, spec[0])
		clips := gallery(next, cost, 0, spec[0], spec[1], false)
		checkGuide(t, next, cost, nil, false)
		var queries [][2]int64
		for _, x := range clips {
			for _, steps := range [...]int64{0, 1, 2, 3, 4, 5, 6, 11, 12, 46, 47, 48, 130, 131, 132, 279, 1} {
				queries = append(queries, [2]int64{int64(x), steps})
			}
		}
		checkGuide(t, next, cost, queries, false)
	}
}

func TestGuideSharedIndex(t *testing.T) {
	next, cost := make([]int, 251), make([]int64, 251)
	first := gallery(next, cost, 0, 120, 44, false)
	last := gallery(next, cost, 120, 131, 5, true)
	// Starting the last six-clip trail visits all 131 clips before a repeat.
	deep := int64(last[125])
	const horizon int64 = 1_000_000_000_000_000
	q := [][2]int64{{deep, horizon}, {deep, 125}, {deep, 126}, {deep, 127},
		{deep, 130}, {deep, 131}, {deep, 132}, {deep, 6}, {deep, horizon}}
	for i, x := range first {
		q = append(q, [2]int64{int64(x), horizon - int64(i)})
	}
	checkGuide(t, next, cost, q, true)
}

func TestGuideSparse(t *testing.T) {
	next, cost := make([]int, 1155), make([]int64, 1155)
	for base := 0; base < 1024; base += 64 {
		gallery(next, cost, base, 64, 11, false)
	}
	last := gallery(next, cost, 1024, 131, 5, true)
	deep := int64(last[125])
	const far int64 = 1_000_000_000_000_000
	// The same low byte appears in different galleries.
	q := [][2]int64{{deep, far}, {3, far - 1}, {259, 17}, {515, far}, {771, 11},
		{deep, 131}, {deep, 7}, {deep, far}}
	checkGuide(t, next, cost, q, true)
}

func TestGuideSigned(t *testing.T) {
	const far int64 = 1_000_000_000_000_000
	for _, value := range []int64{-18, 0, 28, -1000000, 1000000} {
		// The extreme synthetic costs exercise the wider API on the same cycle.
		checkGuide(t, []int{0}, []int64{value}, [][2]int64{{0, far}, {0, 0}, {0, 2}, {0, far}}, true)
	}
	next, cost := make([]int, 36), make([]int64, 36)
	order := gallery(next, cost, 0, 36, 5, false)
	for i, v := range []int64{-18, -10, 0, 9, 19} {
		cost[order[i]] = v
	}
	checkGuide(t, next, cost, [][2]int64{{int64(order[2]), far}, {int64(order[15]), far - 3}}, true)
	// Large negative lap drift combined with a positive introduction.
	for i, x := range order {
		cost[x] = 1000000
		if i < 5 {
			cost[x] = -1000000 + int64(i)
		}
	}
	checkGuide(t, next, cost, [][2]int64{
		{int64(order[5]), far}, {int64(order[13]), far - 1}, {int64(order[20]), far - 2},
	}, true)
}
