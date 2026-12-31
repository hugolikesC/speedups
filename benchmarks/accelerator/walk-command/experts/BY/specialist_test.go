package expert

import (
	"math/big"
	"slices"
	"testing"
)

// A route consists of the datum and holes, optional marks, and a service path.
func addProgram(edges []int, holes, marks, service int) []int {
	base := len(edges)
	for i := 0; i < holes; i++ {
		edges = append(edges, base+i+1)
	}
	edges = append(edges, base)
	if marks > 0 {
		for i := 1; i < marks; i++ {
			edges = append(edges, len(edges)+1)
		}
		edges = append(edges, base)
	}
	lastMark := len(edges) - 1
	if service > 0 {
		for i := 1; i < service; i++ {
			edges = append(edges, len(edges)+1)
		}
		edges = append(edges, lastMark)
	}
	return edges
}

func checkedSolve(t *testing.T, edges []int, cost []int64, queries [][2]int64) ([]int, []*big.Int) {
	t.Helper()
	beforeEdges, beforeCost, beforeQueries := slices.Clone(edges), slices.Clone(cost), slices.Clone(queries)
	states, sums := Solve(edges, cost, queries)
	if !slices.Equal(edges, beforeEdges) || !slices.Equal(cost, beforeCost) || !slices.Equal(queries, beforeQueries) {
		t.Fatal("input mutated")
	}
	if len(states) != len(queries) || len(sums) != len(queries) {
		t.Fatal("incorrect answer lengths")
	}
	seen := make(map[*big.Int]bool, len(sums))
	for i, sum := range sums {
		if sum == nil || seen[sum] {
			t.Fatalf("missing or repeated pointer at %d", i)
		}
		seen[sum] = true
	}
	return states, sums
}

func TestCarriageWalk(t *testing.T) {
	full := addProgram(nil, 20, 3, 1)
	long := addProgram(slices.Clone(full), 648, 4, 3)
	shapes := [][]int{
		addProgram(nil, 0, 0, 0),
		addProgram(nil, 1, 0, 0),
		addProgram(nil, 2, 1, 0),
		addProgram(nil, 4, 2, 1),
		addProgram(nil, 10, 3, 2),
		full,
		addProgram(slices.Clone(long), 0, 0, 0),
		addProgram(slices.Clone(long), 7, 3, 1),
	}
	for _, edges := range shapes {
		cost := make([]int64, len(edges))
		for i, j := range edges {
			if i != j {
				cost[i] = int64(250 + (i*91+17)%3300)
			}
		}
		var queries [][2]int64
		for start := len(edges) - 1; start >= 0; start-- {
			for _, steps := range []int64{0, 1, 2, 3, 4, 5, 7, 19, 20, 21, 22, 25, 42, 43, 648, 649, 650, 653, 1301, 1} {
				queries = append(queries, [2]int64{int64(start), steps})
			}
		}
		states, sums := checkedSolve(t, edges, cost, queries)
		for i, q := range queries {
			state := int(q[0])
			var expected int64
			for step := int64(0); step < q[1]; step++ {
				expected += cost[state]
				state = edges[state]
			}
			if states[i] != state || sums[i].Cmp(big.NewInt(expected)) != 0 {
				t.Fatalf("size %d request %v got (%d,%v) want (%d,%d)", len(edges), q, states[i], sums[i], state, expected)
			}
		}
	}
}

func TestCarriageHugeSigned(t *testing.T) {
	// Five departures per lap average 700000. Mark 6 is shared by 5 and 7.
	const horizon int64 = 1_000_000_000_000_000
	edges := []int{1, 2, 3, 4, 0, 6, 0, 6}
	queries := [][2]int64{{0, horizon}, {7, horizon}, {5, horizon}, {4, horizon - 1}, {6, horizon}, {2, horizon}, {0, horizon}}
	wantStates := []int{0, 3, 3, 3, 4, 2, 0}
	// For each query, subtract omitted cycle departures and add approach costs.
	deltas := []int64{0, -500000, -2200000, -600000, -900000, 0, 0}
	for _, sign := range []int64{1, -1} {
		cost := []int64{900000, 800000, 700000, 600000, 500000, -700000, -400000, 1000000}
		for i := range cost {
			cost[i] *= sign
		}
		states, sums := checkedSolve(t, edges, cost, queries)
		full := new(big.Int).Mul(big.NewInt(horizon), big.NewInt(700000*sign))
		for i, delta := range deltas {
			want := new(big.Int).Add(full, big.NewInt(delta*sign))
			if states[i] != wantStates[i] || sums[i].Cmp(want) != 0 {
				t.Fatalf("sign %d request %v got (%d,%v) want (%d,%v)", sign, queries[i], states[i], sums[i], wantStates[i], want)
			}
		}
		sums[0].SetInt64(5)
		if sums[len(sums)-1].Cmp(full) != 0 {
			t.Fatal("duplicate answers share storage")
		}
	}
}

func TestCarriageZeroAndCancellation(t *testing.T) {
	const horizon int64 = 1_000_000_000_000_000
	checkedSolve(t, []int{0}, []int64{0}, nil)
	states, sums := checkedSolve(t, []int{1, 0}, []int64{5, 7}, [][2]int64{{1, 0}, {0, 0}, {1, 0}})
	if !slices.Equal(states, []int{1, 0, 1}) || sums[0].Sign() != 0 || sums[1].Sign() != 0 || sums[2].Sign() != 0 {
		t.Fatal("zero steps must preserve the start without charge")
	}
	queries := [][2]int64{{0, horizon}, {1, horizon - 1}, {0, horizon - 1}}
	states, sums = checkedSolve(t, []int{1, 0}, []int64{1000000, -1000000}, queries)
	if !slices.Equal(states, []int{0, 0, 1}) || sums[0].Sign() != 0 || sums[1].Cmp(big.NewInt(-1000000)) != 0 || sums[2].Cmp(big.NewInt(1000000)) != 0 {
		t.Fatal("zero-sum lap lost a residual departure")
	}
	for _, unit := range []int64{-1000000, 1000000} {
		states, sums = checkedSolve(t, []int{1, 0}, []int64{unit, unit}, queries)
		for i, q := range queries {
			expected := new(big.Int).Mul(big.NewInt(q[1]), big.NewInt(unit))
			if states[i] != int((q[0]+q[1])%2) || sums[i].Cmp(expected) != 0 {
				t.Fatalf("unit %d request %v incorrect", unit, q)
			}
		}
	}
}
