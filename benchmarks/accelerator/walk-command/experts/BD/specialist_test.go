package expert

import (
	"math/big"
	"slices"
	"testing"
)

// Widths list the lengths of alternating aisles. A non-nil spill slice
// adds a gate followed by one straight approach for each listed length.
type zone struct {
	widths []int
	spills []int
}

func layout(zones ...zone) ([]int, []int64) {
	var next []int
	var cost []int64
	for _, z := range zones {
		route := []int{}
		for lane, width := range z.widths {
			low := len(next)
			for j := 0; j < width; j++ {
				next = append(next, 0)
				cost = append(cost, int64(-1800+130*lane+40*(j%10)))
				id := low + j
				if lane%2 != 0 {
					id = low + width - 1 - j
				}
				route = append(route, id)
			}
			cost[route[len(route)-1]] += 2700
		}
		for pos, state := range route {
			next[state] = route[(pos+1)%len(route)]
		}
		cost[route[len(route)-1]] += 1400 * int64(len(z.widths)-1)
		if z.spills == nil {
			continue
		}
		gate := len(next)
		next = append(next, route[0])
		cost = append(cost, -5000)
		for _, size := range z.spills {
			for j := 0; j < size; j++ {
				next = append(next, len(next)+1)
				cost = append(cost, int64(3000+97*j))
			}
			next[len(next)-1] = gate
		}
	}
	return next, cost
}

func checkLiteral(t *testing.T, next []int, cost []int64, requests [][2]int64) {
	t.Helper()
	savedNext, savedCost := slices.Clone(next), slices.Clone(cost)
	savedRequests := slices.Clone(requests)
	states, totals := Solve(next, cost, requests)
	if len(states) != len(requests) || len(totals) != len(requests) {
		t.Fatal("incorrect answer count")
	}
	if !slices.Equal(next, savedNext) || !slices.Equal(cost, savedCost) || !slices.Equal(requests, savedRequests) {
		t.Fatal("input changed")
	}
	for i, request := range requests {
		x := int(request[0])
		var sum int64
		for step := int64(0); step < request[1]; step++ {
			sum += cost[x]
			x = next[x]
		}
		if states[i] != x || totals[i] == nil || totals[i].Cmp(big.NewInt(sum)) != 0 {
			t.Fatalf("request %d %v got (%d,%v), want (%d,%d)", i, request, states[i], totals[i], x, sum)
		}
	}
}

func TestAllPatrolPositions(t *testing.T) {
	small := zone{[]int{4, 4, 4, 3}, []int{4}}
	first := zone{[]int{6, 6, 6, 6, 6, 6}, []int{6, 4, 1}}
	second := zone{[]int{9, 9, 9, 9}, []int{10, 3}}
	largest := zone{[]int{22, 22, 22, 22, 21, 21, 21, 21}, []int{10, 10, 10, 10, 2}}
	for _, zones := range [][]zone{
		{{[]int{1}, nil}}, {{[]int{3}, nil}}, {{[]int{2, 2}, nil}},
		{{[]int{4, 3}, []int{}}}, {small}, {first, second, largest},
	} {
		next, cost := layout(zones...)
		n := int64(len(next))
		checkLiteral(t, next, cost, nil)
		checkLiteral(t, next, cost, [][2]int64{{n - 1, 1}, {0, 0}, {n - 1, 1}})
		var requests [][2]int64
		for x := n - 1; x >= 0; x-- {
			for _, steps := range []int64{11, 0, 1, 2, 5, 3, 4, 6, 7, 8, 9, 10, 12, 35, 36, 37, 171, 172, 173, 2*n + 3} {
				requests = append(requests, [2]int64{x, steps})
			}
		}
		requests = append(requests, requests[0], requests[2], requests[0])
		checkLiteral(t, next, cost, requests)
	}
}

// Independently discover the first repeat from a single long test start.
// This reference needs no knowledge of zones, numbered aisles or shared gates.
func longReference(next []int, cost []int64, x int, steps int64) (int, *big.Int) {
	seen := make(map[int]int)
	states := []int{}
	prefix := []int64{0}
	for {
		if entry, repeated := seen[x]; repeated {
			width := int64(len(states) - entry)
			turns := (steps - int64(entry)) / width
			at := entry + int((steps-int64(entry))%width)
			total := new(big.Int).Mul(big.NewInt(turns), big.NewInt(prefix[len(states)]-prefix[entry]))
			return states[at], total.Add(total, big.NewInt(prefix[at]))
		}
		seen[x] = len(states)
		states = append(states, x)
		prefix = append(prefix, prefix[len(prefix)-1]+cost[x])
		x = next[x]
	}
}

func TestLongPatrols(t *testing.T) {
	const horizon int64 = 1000000000000000
	next, cost := layout(zone{[]int{6, 6, 6, 6, 6, 6}, []int{6, 4, 1}},
		zone{[]int{9, 9, 9, 9}, []int{10, 3}})
	requests := [][2]int64{
		{47, horizon}, {35, horizon - 11}, {84, horizon - 3}, {0, horizon - 1},
		{37, horizon - 8}, {97, horizon - 5}, {71, horizon - 6}, {47, horizon},
	}
	// Also keep the topology but exercise both extremes of the general
	// cost range. These stronger controls force sums outside int64.
	for _, sign := range []int64{0, 1, -1} {
		if sign != 0 {
			for i := range cost {
				cost[i] = sign * (1000000 - int64(i))
			}
		}
		states, totals := Solve(next, cost, requests)
		for i, request := range requests {
			x, sum := longReference(next, cost, int(request[0]), request[1])
			if states[i] != x || totals[i] == nil || totals[i].Cmp(sum) != 0 {
				t.Fatalf("request %v got (%d,%v), want (%d,%v)", request, states[i], totals[i], x, sum)
			}
			if sign != 0 && (totals[i].IsInt64() || totals[i].Sign() != int(sign)) {
				t.Fatal("expected a signed total beyond int64")
			}
		}
		saved := new(big.Int).Set(totals[0])
		totals[0].SetInt64(7)
		if totals[len(totals)-1].Cmp(saved) != 0 {
			t.Fatal("duplicate answers share storage")
		}
	}
}

func TestZeroNetTour(t *testing.T) {
	// The two outbound departures and two returning departures cancel.
	// Partial laps still have nonzero cost after arbitrarily many tours.
	next := []int{1, 3, 0, 2}
	cost := []int64{-2500, 1800, 3200, -2500}
	const h int64 = 1000000000000000
	queries := [][2]int64{{3, h}, {0, h - 1}, {1, h - 2}, {2, h - 3}, {0, h - 1}}
	ends := []int{3, 2, 2, 0, 2}
	deviations := []int64{0, -3200, -700, 3200, -3200}
	states, totals := Solve(next, cost, queries)
	if !slices.Equal(states, ends) || len(totals) != len(queries) {
		t.Fatal("wrong zero-net tour destinations or length")
	}
	for i, amount := range deviations {
		if totals[i] == nil || totals[i].Cmp(big.NewInt(amount)) != 0 {
			t.Fatalf("zero-net partial lap %d got %v, want %d", i, totals[i], amount)
		}
	}
}
