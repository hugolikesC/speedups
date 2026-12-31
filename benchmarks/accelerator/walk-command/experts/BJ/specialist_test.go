package expert

import (
	"math/big"
	"slices"
	"testing"
)

// Interleave the low and high identifiers so route order differs from
// numeric order.
func toteID(i, n int) int {
	if i%2 == 0 {
		return i / 2
	}
	return n - 1 - i/2
}

// Each pair specifies a district size and shuttle length.
func toteNetwork(districts ...[2]int) ([]int, []int64) {
	n := 0
	for _, d := range districts {
		n += d[0]
	}
	next, cost := make([]int, n), make([]int64, n)
	base := 0
	for _, d := range districts {
		size, shuttle := d[0], d[1]
		for i := 0; i < size; i++ {
			to, km := i+1, 3+(i*11)%30
			if i < shuttle {
				to = (i + 1) % shuttle
				km = 1 + (i*7+4)%18
				if shuttle == 1 {
					km = 0
				}
			} else if (i-shuttle+1)%7 == 0 || i+1 == size {
				to = 0
				if shuttle >= 12 && (i-shuttle)/7%2 == 1 {
					to = shuttle / 2
				}
			}
			id := toteID(base+i, n)
			next[id] = toteID(base+to, n)
			cost[id] = int64(21 + 3*km - 60)
			if to == 0 || shuttle >= 12 && to == shuttle/2 {
				cost[id] += 12
			}
		}
		base += size
	}
	return next, cost
}

func checkTotes(t *testing.T, next []int, cost []int64, queries [][2]int64, ends []int, sums []big.Int) {
	t.Helper()
	n0, c0, q0 := slices.Clone(next), slices.Clone(cost), slices.Clone(queries)
	actual, totals := Solve(next, cost, queries)
	if !slices.Equal(n0, next) || !slices.Equal(c0, cost) || !slices.Equal(q0, queries) {
		t.Fatal("input changed")
	}
	if len(actual) != len(queries) || len(totals) != len(queries) {
		t.Fatal("incorrect result lengths")
	}
	seen := make(map[*big.Int]bool, len(totals))
	for i, query := range queries {
		if totals[i] == nil || seen[totals[i]] {
			t.Fatalf("missing or shared total at %d", i)
		}
		seen[totals[i]] = true
		if actual[i] != ends[i] || totals[i].Cmp(&sums[i]) != 0 {
			t.Fatalf("query %d %v gave (%d, %v), want (%d, %v)", i, query, actual[i], totals[i], ends[i], &sums[i])
		}
	}
	// Editing one answer must leave the following answers, even exact
	// duplicates, unchanged. Growing it also exercises slice capacity.
	if len(queries) != 0 {
		totals[0].SetBit(totals[0], 0, 1-totals[0].Bit(0))
		totals[0].Lsh(totals[0], 140)
		for i := 1; i < len(totals); i++ {
			if totals[i].Cmp(&sums[i]) != 0 {
				t.Fatalf("shared magnitude at %d", i)
			}
		}
	}
}

func checkShort(t *testing.T, next []int, cost []int64, queries [][2]int64) {
	t.Helper()
	ends, sums := make([]int, len(queries)), make([]big.Int, len(queries))
	for i, q := range queries {
		x := int(q[0])
		var sum int64
		for k := int64(0); k < q[1]; k++ {
			sum += cost[x]
			x = next[x]
		}
		ends[i] = x
		sums[i].SetInt64(sum)
	}
	checkTotes(t, next, cost, queries, ends, sums)
}

func TestShuttleStops(t *testing.T) {
	for _, plan := range [][][2]int{
		{{1, 1}}, {{2, 2}}, {{3, 2}}, {{7, 5}}, {{8, 4}}, {{14, 7}},
		{{20, 12}, {27, 18}, {8, 6}}, {{87, 65}},
	} {
		next, cost := toteNetwork(plan...)
		checkShort(t, next, cost, nil)
		var queries [][2]int64
		for i := len(next) - 1; i >= 0; i-- {
			for steps := 0; steps <= 2*len(next)+8; steps++ {
				queries = append(queries, [2]int64{int64(toteID(i, len(next))), int64(steps)})
			}
		}
		checkShort(t, next, cost, queries)
	}
}

func TestPickupBoundaries(t *testing.T) {
	next, cost := toteNetwork([2]int{24, 12})
	first, second := int64(toteID(12, 24)), int64(toteID(19, 24))
	checkShort(t, next, cost, [][2]int64{{first, 5}, {first, 5}, {second, 5}, {first, 7},
		{first, 8}, {second, 19}, {first, 0}, {second, 4}, {first, 31}, {first, 7}})
	checkShort(t, next, cost, [][2]int64{{first, 0}, {second, 1}, {first, 4}, {second, 3}})
}

func TestLargeDispatchIDs(t *testing.T) {
	// Sparse requests in a network where some IDs need more than 16 bits.
	plan := make([][2]int, 820)
	for i := range plan {
		plan[i] = [2]int{80, 48}
	}
	next, cost := toteNetwork(plan...)
	high := int64(len(next) - 1)
	checkShort(t, next, cost, [][2]int64{
		{high, 53}, {high - 24, 29}, {high - 80, 96}, {0, 49}, {high, 144},
	})
}

// Independent binary doubling with exact costs, without identifying
// districts, pickup paths, repeated stops or shuttle lengths.
func checkLong(t *testing.T, next []int, cost []int64, queries [][2]int64) {
	t.Helper()
	ends, sums := make([]int, len(queries)), make([]big.Int, len(queries))
	for i, q := range queries {
		ends[i] = int(q[0])
	}
	jumps := slices.Clone(next)
	charges := make([]big.Int, len(next))
	for i, v := range cost {
		charges[i].SetInt64(v)
	}
	for bit := int64(1); bit <= 1_000_000_000_000_000; bit <<= 1 {
		for i, q := range queries {
			if q[1]&bit != 0 {
				x := ends[i]
				sums[i].Add(&sums[i], &charges[x])
				ends[i] = jumps[x]
			}
		}
		doubled := make([]int, len(jumps))
		twice := make([]big.Int, len(jumps))
		for x, y := range jumps {
			doubled[x] = jumps[y]
			twice[x].Add(&charges[x], &charges[y])
		}
		jumps, charges = doubled, twice
	}
	checkTotes(t, next, cost, queries, ends, sums)
}

func TestLongTrips(t *testing.T) {
	const horizon = 1_000_000_000_000_000
	next, cost := toteNetwork([2]int{20, 12}, [2]int{87, 65})
	start := int64(toteID(85, len(next)))
	queries := [][2]int64{{start, horizon}, {start, horizon}, {start, horizon - 1}}
	for x := range next {
		queries = append(queries, [2]int64{int64(x), horizon - int64(x*11)})
	}
	checkLong(t, next, cost, queries)
	// Stress the wider cost contract on the same topology. Use opposite
	// signs in the two districts and different charges on their pickups.
	for i := range next {
		x := toteID(i, len(next))
		switch {
		case i < 12:
			cost[x] = -1_000_000 + int64(i)
		case i >= 20 && i < 85:
			cost[x] = 1_000_000 - int64(i)
		default:
			cost[x] = -777777
		}
	}
	checkLong(t, next, cost, queries)
}

func TestOneStopRates(t *testing.T) {
	const horizon = 1_000_000_000_000_000
	for _, rate := range []int64{-1_000_000, -9001, -9000, -27, 0, 9000, 9001, 1_000_000} {
		checkLong(t, []int{0}, []int64{rate}, [][2]int64{{0, horizon}, {0, horizon}, {0, 1}, {0, 0}})
	}
}

func TestBalancedShuttle(t *testing.T) {
	// With a 21-cent handling fee the 5 km outbound leg costs 24 cents
	// under budget. The 17 km return leg including dock arrival cancels it.
	const horizon = 1_000_000_000_000_000
	checkLong(t, []int{1, 0}, []int64{-24, 24}, [][2]int64{
		{1, horizon}, {1, horizon - 1}, {0, horizon - 1}, {0, horizon},
		{1, 0}, {1, 1}, {0, 1}, {0, horizon - 1},
	})
}
