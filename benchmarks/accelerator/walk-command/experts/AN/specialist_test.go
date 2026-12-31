package expert

import (
	"math/big"
	"slices"
	"testing"
)

// Build independent contiguous tracks. Entry pairs give length and join.
func trackAN(next []int, cost []int64, size, direction int, entries ...[2]int) ([]int, []int64) {
	start := len(next)
	for j := 0; j < size; j++ {
		next = append(next, start+(j+direction+size)%size)
		cost = append(cost, int64(5*((7*j+size)%9-4)))
	}
	for k, e := range entries {
		for j := 0; j < e[0]; j++ {
			next = append(next, len(next)+1)
			cost = append(cost, int64(5*((j+4*k)%9-4)))
		}
		next[len(next)-1] = start + e[1]
	}
	return next, cost
}

func runAN(t *testing.T, next []int, cost []int64, q [][2]int64) ([]int, []*big.Int) {
	t.Helper()
	a, b, c := slices.Clone(next), slices.Clone(cost), slices.Clone(q)
	ends, sums := Solve(next, cost, q)
	if !slices.Equal(next, a) || !slices.Equal(cost, b) || !slices.Equal(q, c) {
		t.Fatal("input changed")
	}
	if len(ends) != len(q) || len(sums) != len(q) {
		t.Fatalf("wrong lengths %d and %d for %d", len(ends), len(sums), len(q))
	}
	for i, s := range sums {
		if s == nil {
			t.Fatalf("nil amount at %d", i)
		}
	}
	return ends, sums
}

func directAN(t *testing.T, next []int, cost []int64, q [][2]int64) {
	t.Helper()
	ends, sums := runAN(t, next, cost, q)
	for i, ask := range q {
		state := int(ask[0])
		var amount int64
		for j := int64(0); j < ask[1]; j++ {
			amount += cost[state]
			state = next[state]
		}
		if state != ends[i] || sums[i].Cmp(big.NewInt(amount)) != 0 {
			t.Fatalf("request %d %v got (%d, %s) want (%d, %d)", i, ask, ends[i], sums[i], state, amount)
		}
	}
}

func TestSmallTracksAN(t *testing.T) {
	directAN(t, []int{0}, []int64{-20}, nil)
	for _, dir := range []int{-1, 1} {
		for size := 1; size <= 19; size++ {
			next, cost := trackAN(nil, nil, size, dir, [2]int{(size + 3) / 4, size - 1})
			for first := range next {
				q := [][2]int64{{int64(first), int64(2*size + 5)}}
				for x := range next {
					for step := 0; step <= 2*size+2; step++ {
						q = append(q, [2]int64{int64(x), int64(step)})
					}
				}
				q = append(q, q[0])
				directAN(t, next, cost, q)
			}
		}
	}
}

func TestMultipleScenesAN(t *testing.T) {
	next, cost := trackAN(nil, nil, 15, -1, [2]int{1, 14}, [2]int{3, 0}, [2]int{11, 8})
	next, cost = trackAN(next, cost, 24, 1, [2]int{3, 10}, [2]int{3, 0})
	next, cost = trackAN(next, cost, 422, -1, [2]int{1, 421}, [2]int{42, 0}, [2]int{63, 111})
	next, cost = trackAN(next, cost, 264, 1, [2]int{264, 166})
	next, cost = trackAN(next, cost, 1, 1)
	var q [][2]int64
	for x := len(next) - 1; x >= 0; x-- {
		for _, steps := range []int64{1, 0, 2, 3, 11, 15, 24, 63, 263, 264, 265, 421, 422, 423, 1057} {
			q = append(q, [2]int64{int64(x), steps})
		}
	}
	directAN(t, next, cost, q)
}

func TestRisingEntryAN(t *testing.T) {
	// Three opening cues rise from zero through three and five banks
	// before the reverse drum supplies eight banks at position three.
	next := []int{4, 0, 1, 2, 3, 6, 7, 3}
	cost := []int64{-20, 0, 20, 20, 0, -20, -5, 5}
	q := [][2]int64{{5, 3}, {5, 2}, {5, 4}, {5, 8}, {6, 6}, {4, 14}, {5, 3}}
	directAN(t, next, cost, q)
	doubledAN(t, next, cost, [][2]int64{{5, 1_000_000_000_000_000}, {7, 999_999_999_999_999}})
}

// Binary doubling is independent of physical layout and signed suffixes.
func doubledAN(t *testing.T, next []int, cost []int64, q [][2]int64) []*big.Int {
	t.Helper()
	ends, sums := runAN(t, next, cost, q)
	states := make([]int, len(q))
	want := make([]big.Int, len(q))
	for i, ask := range q {
		states[i] = int(ask[0])
	}
	to := slices.Clone(next)
	price := make([]big.Int, len(cost))
	for i, v := range cost {
		price[i].SetInt64(v)
	}
	for bit := int64(1); bit <= 1_000_000_000_000_000; bit *= 2 {
		for i, ask := range q {
			if ask[1]&bit != 0 {
				s := states[i]
				want[i].Add(&want[i], &price[s])
				states[i] = to[s]
			}
		}
		twice := make([]int, len(to))
		pair := make([]big.Int, len(to))
		for i, j := range to {
			twice[i] = to[j]
			pair[i].Add(&price[i], &price[j])
		}
		to, price = twice, pair
	}
	for i, ask := range q {
		if ends[i] != states[i] || sums[i].Cmp(&want[i]) != 0 {
			t.Fatalf("request %d %v got (%d, %s) want (%d, %s)", i, ask, ends[i], sums[i], states[i], &want[i])
		}
	}
	return sums
}

func TestLongRehearsalsAN(t *testing.T) {
	const max int64 = 1_000_000_000_000_000
	next, cost := trackAN(nil, nil, 15, -1, [2]int{8, 0}, [2]int{6, 14}, [2]int{1, 5})
	next, cost = trackAN(next, cost, 24, 1, [2]int{6, 23})
	next, cost = trackAN(next, cost, 1, 1, [2]int{1, 0})
	q := [][2]int64{{29, max}, {29, max}, {59, max - 1}, {59, max - 1}, {60, max}, {0, 0}, {0, 0}}
	for i := range next {
		q = append(q, [2]int64{int64(i), max - int64(i)})
	}
	normal := doubledAN(t, next, cost, q)
	// Exercise the full departure bound too, on the identical layout.
	for i := range cost {
		if i < 30 || i >= 60 {
			cost[i] = 1_000_000
		} else {
			cost[i] = -1_000_000
		}
	}
	cost[29], cost[59] = -1_000_000, 1_000_000
	wide := doubledAN(t, next, cost, q)
	if wide[0].IsInt64() || wide[0].Sign() != 1 || wide[2].IsInt64() || wide[2].Sign() != -1 {
		t.Fatal("wide cases did not cross both signed limits")
	}
	for _, out := range [][]*big.Int{normal, wide} {
		for _, i := range []int{0, 2, 5} {
			original := new(big.Int).Set(out[i])
			out[i].SetInt64(123456789)
			if out[i+1].Cmp(original) != 0 {
				t.Fatalf("aliased duplicate at %d", i)
			}
		}
	}
}
