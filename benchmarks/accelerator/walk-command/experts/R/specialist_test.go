package expert

import (
	"math/big"
	"slices"
	"testing"
)

type section struct {
	round int   // including the loading desk
	paths []int // nil means no lift, empty means the lift is the only intake
}

func layout(sections ...section) ([]int, []int64) {
	var next []int
	var cost []int64
	for _, part := range sections {
		desk := len(next)
		for i := 0; i < part.round; i++ {
			to, seconds := desk+i+1, int64(24+i%5)
			if i+1 == part.round {
				to, seconds = desk, 45
			}
			if i == 0 {
				seconds = 61
			}
			next = append(next, to)
			cost = append(cost, seconds)
		}
		if part.paths == nil {
			continue
		}
		lift := len(next)
		next = append(next, desk)
		cost = append(cost, 31)
		for _, size := range part.paths {
			for j := 0; j < size; j++ {
				to := len(next) + 1
				if j+1 == size {
					to = lift
				}
				next = append(next, to)
				cost = append(cost, int64(7+j))
			}
		}
	}
	return next, cost
}

func checked(t *testing.T, next []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	t.Helper()
	beforeNext, beforeCost, beforeQ := slices.Clone(next), slices.Clone(cost), slices.Clone(queries)
	stops, elapsed := Solve(next, cost, queries)
	if !slices.Equal(next, beforeNext) || !slices.Equal(cost, beforeCost) || !slices.Equal(queries, beforeQ) {
		t.Fatal("input changed")
	}
	if len(stops) != len(queries) || len(elapsed) != len(queries) {
		t.Fatal("incorrect number of replies")
	}
	for i, value := range elapsed {
		if value == nil {
			t.Fatalf("nil result at %d", i)
		}
	}
	return stops, elapsed
}

func TestEveryDeparture(t *testing.T) {
	shapes := [][]section{
		{{1, nil}},
		{{2, nil}},
		{{3, nil}},
		{{3, []int{}}},
		{{6, []int{1}}},
		{{11, []int{}}, {31, []int{3, 2}}, {25, []int{1, 3, 2, 1}}, {204, []int{3, 3, 1}}},
	}
	for _, shape := range shapes {
		next, cost := layout(shape...)
		checked(t, next, cost, nil)
		for _, reverse := range []bool{false, true} {
			var queries [][2]int64
			for i := range next {
				x := i
				if reverse {
					x = len(next) - 1 - i
				}
				for _, moves := range []int64{0, 1, 2, 3, 4, 5, 7, 12, 13, 24, 25, 31, 203, 204, 205, 411} {
					queries = append(queries, [2]int64{int64(x), moves})
				}
			}
			stops, elapsed := checked(t, next, cost, queries)
			for i, query := range queries {
				x := int(query[0])
				var seconds int64
				for j := int64(0); j < query[1]; j++ {
					seconds += cost[x]
					x = next[x]
				}
				if stops[i] != x || !elapsed[i].IsInt64() || elapsed[i].Int64() != seconds {
					t.Fatalf("query %v got (%d,%v), want (%d,%d)", query, stops[i], elapsed[i], x, seconds)
				}
			}
		}
	}
}

func TestLongTrolleyRuns(t *testing.T) {
	// Thirteen round stops, one lift and a three-stop intake. The intake
	// takes 7+11+13 seconds and the lift takes another 30.
	next, cost := layout(section{13, []int{3}})
	for i := range cost {
		cost[i] = 30
	}
	cost[14], cost[15], cost[16] = 7, 11, 13
	const h = 1_000_000_000_000_000
	queries := [][2]int64{{14, h}, {8, h - 3}, {15, h - 1}, {13, h}, {0, 0}, {14, h}, {0, 0}}
	stops, elapsed := checked(t, next, cost, queries)
	wantStops := []int{(h - 4) % 13, (8 + h - 3) % 13, (h - 4) % 13, (h - 1) % 13, 0, (h - 4) % 13, 0}
	want := []int64{30*h - 59, 30 * (h - 3), 30*(h-1) - 36, 30 * h, 0, 30*h - 59, 0}
	for i := range queries {
		if stops[i] != wantStops[i] || elapsed[i].Cmp(big.NewInt(want[i])) != 0 {
			t.Fatalf("wrong long reply %d, got (%d,%v)", i, stops[i], elapsed[i])
		}
	}
	elapsed[0].SetInt64(-5)
	elapsed[0].Lsh(elapsed[0], 96)
	elapsed[4].SetInt64(2)
	for i, v := range elapsed {
		if i != 0 && i != 4 && v.Cmp(big.NewInt(want[i])) != 0 {
			t.Fatalf("mutation of another reply changed result %d", i)
		}
	}
}

func TestDistantDesk(t *testing.T) {
	// The last section absorbs five extra shelf stops. Global stop numbers
	// exceed 16 bits while offsets within each section remain small.
	sections := make([]section, 995)
	for i := range sections {
		sections[i] = section{193, []int{3, 3, 1}}
	}
	sections[len(sections)-1].round += 5
	next, cost := layout(sections...)
	const desk = 994 * 201
	const laps = (1_000_000_000_000_000 - 15) / 198
	queries := [][2]int64{
		{desk + 199, 4 + 198*laps + 11},
		{0, 193},
		{desk + 205, 2},
		{desk + 202, 3},
		{desk + 197, 1 + 198*laps},
	}
	stops, totals := checked(t, next, cost, queries)
	sum := func(part []int64) int64 {
		var seconds int64
		for _, v := range part {
			seconds += v
		}
		return seconds
	}
	full := laps * sum(cost[desk:desk+198])
	want := []int64{
		7 + 8 + 9 + 31 + full + sum(cost[desk:desk+11]),
		sum(cost[:193]),
		7 + 31,
		7 + 8 + 9,
		45 + full,
	}
	wantStops := []int{desk + 11, 0, desk, desk + 198, desk}
	for i := range queries {
		if stops[i] != wantStops[i] || totals[i].Cmp(big.NewInt(want[i])) != 0 {
			t.Fatalf("query %v got (%d,%v), want (%d,%d)", queries[i], stops[i], totals[i], wantStops[i], want[i])
		}
	}
}

func TestExtendedSignedCosts(t *testing.T) {
	// Same numbering with costs outside the timetable but inside the API.
	// Both totals exceed signed 64-bit range in magnitude.
	const h int64 = 1_000_000_000_000_000
	for _, sign := range []int64{1, -1} {
		unit := sign * 1_000_000
		stops, totals := checked(t, []int{0}, []int64{unit}, [][2]int64{{0, h}, {0, h}})
		want := new(big.Int).Mul(big.NewInt(unit), big.NewInt(h))
		if stops[0] != 0 || totals[0].Cmp(want) != 0 || totals[1].Cmp(want) != 0 {
			t.Fatal("wrong signed self-loop total")
		}
		totals[0].SetInt64(0)
		if totals[1].Cmp(want) != 0 {
			t.Fatal("wide replies share storage")
		}
		stops, totals = checked(t, []int{1, 2, 0}, []int64{-unit, unit, unit}, [][2]int64{{0, h}})
		// Whole laps contribute unit each. The last departure subtracts one unit.
		want.Mul(big.NewInt(h/3-1), big.NewInt(unit))
		if stops[0] != 1 || totals[0].Cmp(want) != 0 {
			t.Fatal("wrong signed lap with opposing prefix")
		}
	}
}

func TestCancellationAtLift(t *testing.T) {
	// A zero-cost round need not have zero-cost partial trips.
	next, cost := layout(section{6, []int{1}})
	copy(cost, []int64{10, -30, 5, 15, -1, 1, -8, 8})
	const laps = 100_000_000_000_000
	queries := [][2]int64{{7, 2 + 6*laps}, {6, 3 + 6*laps}, {3, 2}, {1, 5 + 6*laps}, {1, 1}}
	stops, totals := checked(t, next, cost, queries)
	wantStops := []int{0, 2, 5, 0, 2}
	want := []int64{0, -28, 14, -10, -30}
	for i := range queries {
		if stops[i] != wantStops[i] || totals[i].Cmp(big.NewInt(want[i])) != 0 {
			t.Fatalf("wrong cancellation reply %d, got (%d,%v)", i, stops[i], totals[i])
		}
	}
}
