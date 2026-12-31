package expert

import (
	"math/big"
	"slices"
	"testing"
)

// Use a zigzag numbering so that walking order differs from meter ID order.
func meterDistrict(next []int, cost []int64, base, size int, streets ...int) []int {
	order := make([]int, size)
	for j := range order {
		order[j] = base + j/2
		if j%2 == 1 {
			order[j] = base + size - 1 - j/2
		}
	}
	regular := size
	for _, d := range streets {
		regular -= d
	}
	for j, x := range order[:regular] {
		next[x] = order[(j+1)%regular]
		cost[x] = int64(j*23%55) - 35
		if j%9 == 8 || j == regular-1 {
			cost[x] += 63
		}
	}
	entries := [2]int{2 * regular / 3, regular / 4}
	pos := regular
	for k, length := range streets {
		street := order[pos : pos+length]
		for j, x := range street {
			cost[x] = int64(31 + j)
			if j+1 == length {
				next[x] = order[entries[k]]
			} else {
				next[x] = street[j+1]
			}
		}
		pos += length
	}
	return order
}

func checkForecasts(t *testing.T, next []int, cost []int64, queries [][2]int64, want func(int, int64) (int, *big.Int)) []*big.Int {
	t.Helper()
	n0, c0, q0 := slices.Clone(next), slices.Clone(cost), slices.Clone(queries)
	ends, sums := Solve(next, cost, queries)
	if !slices.Equal(next, n0) || !slices.Equal(cost, c0) || !slices.Equal(queries, q0) {
		t.Fatal("input changed")
	}
	if len(ends) != len(queries) || len(sums) != len(queries) {
		t.Fatalf("got %d meters and %d totals for %d queries", len(ends), len(sums), len(queries))
	}
	seen := make(map[*big.Int]bool, len(sums))
	for i, q := range queries {
		if sums[i] == nil || seen[sums[i]] {
			t.Fatalf("missing or aliased total at query %d", i)
		}
		seen[sums[i]] = true
		end, total := want(int(q[0]), q[1])
		if ends[i] != end || sums[i].Cmp(total) != 0 {
			t.Fatalf("query %d %v got (%d, %s), want (%d, %s)", i, q, ends[i], sums[i], end, total)
		}
	}
	return sums
}

func TestMeterRoundsAgainstWalking(t *testing.T) {
	for _, size := range []int{1, 2, 7, 8, 9, 23, 24, 40, 60, 100, 240, 279, 519} {
		next, cost := make([]int, size), make([]int64, size)
		switch size {
		case 24, 40:
			meterDistrict(next, cost, 0, size, 2)
		case 60, 100, 240:
			d := min(20, size/5)
			order := meterDistrict(next, cost, 0, size, d, d)
			// Two different streets can arrive at the same meter.
			next[order[size-1]] = next[order[size-d-1]]
		case 519:
			meterDistrict(next, cost, 0, 240, 17)
			meterDistrict(next, cost, 240, 279, 20, 11)
		default:
			meterDistrict(next, cost, 0, size)
		}
		direct := func(x int, ticks int64) (int, *big.Int) {
			var drift int64
			for ; ticks > 0; ticks-- {
				drift += cost[x]
				x = next[x]
			}
			return x, big.NewInt(drift)
		}
		checkForecasts(t, next, cost, nil, direct)
		var qs [][2]int64
		for x := size - 1; x >= 0; x-- {
			for _, n := range []int{0, 1, 2, 7, 8, 9, 12, 18, 19, 20, 21, size - 1, size, size + 1, 2*size + 3} {
				qs = append(qs, [2]int64{int64(x), int64(n)})
			}
		}
		checkForecasts(t, next, cost, qs, direct)
	}
}

func TestHandoverAndLongRounds(t *testing.T) {
	const horizon int64 = 1_000_000_000_000_000
	next, cost := make([]int, 100), make([]int64, 100)
	order := meterDistrict(next, cost, 0, 100, 20, 20)
	positions := make([]int, 100)
	for i, x := range order {
		positions[x] = i
		cost[x] = -11
		if i >= 60 {
			cost[x] = 44
		}
	}
	cost[order[59]] += 60
	// Start partway down a street, then discover its earlier stops.
	var qs [][2]int64
	for _, start := range []int{70, 60, 80, 99, 59, 0, 1, 79, 70} {
		for _, n := range []int64{horizon, 9, 0, 10, 19, 20, 21, 59, 60, 61, horizon - 1, horizon} {
			qs = append(qs, [2]int64{int64(order[start]), n})
		}
	}
	sums := checkForecasts(t, next, cost, qs, func(x int, n int64) (int, *big.Int) {
		pos := int64(positions[x])
		var seconds int64
		if pos >= 60 {
			left, entry := 80-pos, int64(40)
			if pos >= 80 {
				left, entry = 100-pos, 15
			}
			if n < left {
				return order[pos+n], big.NewInt(44 * n)
			}
			seconds, n, pos = 44*left, n-left, entry
		}
		// Each crossing of stop 59 adds a minute to the regular drift.
		seconds += -11*n + 60*((pos+n)/60)
		return order[(pos+n)%60], big.NewInt(seconds)
	})
	last := sums[len(sums)-1]
	saved := new(big.Int).Set(last)
	sums[0].SetInt64(1)
	Solve(next, cost, qs[:1])
	if last.Cmp(saved) != 0 || sums[0].Cmp(big.NewInt(1)) != 0 {
		t.Fatal("duplicate forecasts share storage or a later call changed a reply")
	}
}

func TestWideDepartureCharges(t *testing.T) {
	// These legal charges deliberately exceed the range of ordinary readings.
	const h int64 = 1_000_000_000_000_000
	for _, unit := range []int64{-1_000_000, 0, 1_000_000} {
		qs := [][2]int64{{0, 0}, {0, 1}, {0, 9_223_372_036_853}, {0, 9_223_372_036_855}, {0, h}, {0, h}}
		sums := checkForecasts(t, []int{0}, []int64{unit}, qs, func(_ int, n int64) (int, *big.Int) {
			return 0, new(big.Int).Mul(big.NewInt(n), big.NewInt(unit))
		})
		saved := new(big.Int).Set(sums[5])
		sums[4].SetInt64(13)
		if sums[5].Cmp(saved) != 0 {
			t.Fatal("editing one wide answer changed another")
		}
	}
}

func TestSparseHandoverAtHighMeterIDs(t *testing.T) {
	// Only three of the thousand districts receive requests. Every regular
	// departure earns the same amount, except for the last stop in the lap.
	const size, width = 200000, 200
	const h int64 = 1_000_000_000_000_000
	next, cost := make([]int, size), make([]int64, size)
	for x := range next {
		base := x / width * width
		next[x] = base + (x+1)%width
		cost[x] = -900000
		if (x+1)%width == 0 {
			cost[x] += 7
		}
	}
	qs := [][2]int64{{199999, h - 1}, {255, 10}, {199997, h}, {0, h}, {256, h - 3}, {199800, h - 1}, {199999, h - 1}}
	checkForecasts(t, next, cost, qs, func(x int, n int64) (int, *big.Int) {
		stop := int64(x%width) + n
		total := new(big.Int).Mul(big.NewInt(-900000), big.NewInt(n))
		total.Add(total, big.NewInt(7*(stop/width)))
		return x/width*width + int(stop%width), total
	})
}
