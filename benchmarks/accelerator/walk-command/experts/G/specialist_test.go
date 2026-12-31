package expert

import (
	"math/big"
	"slices"
	"testing"
)

type billboard struct {
	next  []int
	drift []int64
}

// Add one contiguous run whose last card jumps to target.
func (b *billboard) add(target int, drifts ...int64) {
	for _, d := range drifts {
		b.next = append(b.next, len(b.next)+1)
		b.drift = append(b.drift, d)
	}
	b.next[len(b.next)-1] = target
}

func (b *billboard) venue(period, booked, sponsors int, welcomes ...int) {
	base := len(b.next)
	cards := make([]int64, period)
	for i := range cards {
		cards[i] = [4]int64{5000, -4000, -2000, 2000}[i%4] + 40*int64(i%13)
	}
	b.add(base, cards...)
	if sponsors == 0 {
		return
	}
	breakStart := len(b.next)
	ads := []int64{0, 5000, -2000, 2000, -4000}
	b.add(base+booked, ads[:sponsors]...)
	greeting := []int64{-6000, -4000, -5000, -2000}
	for _, size := range welcomes {
		b.add(breakStart, greeting[:size]...)
	}
}

func (b billboard) checked(t *testing.T, queries [][2]int64) ([]int, []*big.Int) {
	t.Helper()
	before, costs, requests := slices.Clone(b.next), slices.Clone(b.drift), slices.Clone(queries)
	ends, sums := Solve(b.next, b.drift, queries)
	if !slices.Equal(before, b.next) || !slices.Equal(costs, b.drift) || !slices.Equal(requests, queries) {
		t.Fatal("inputs changed")
	}
	if len(ends) != len(queries) || len(sums) != len(queries) {
		t.Fatalf("wrong result lengths %d and %d for %d requests", len(ends), len(sums), len(queries))
	}
	for i, sum := range sums {
		if sum == nil {
			t.Fatalf("nil drift at query %d", i)
		}
	}
	return ends, sums
}

func (b billboard) compare(t *testing.T, queries [][2]int64) {
	t.Helper()
	ends, sums := b.checked(t, queries)
	for i, q := range queries {
		x := int(q[0])
		var expected int64
		for j := int64(0); j < q[1]; j++ {
			expected += b.drift[x]
			x = b.next[x]
		}
		if ends[i] != x || sums[i].Cmp(big.NewInt(expected)) != 0 {
			t.Fatalf("query %d %v got (%d, %v) want (%d, %d)", i, q, ends[i], sums[i], x, expected)
		}
	}
}

func TestEveryStartingCard(t *testing.T) {
	var b billboard
	b.venue(8, 7, 1, 1)
	b.venue(36, 0, 0)
	b.venue(40, 0, 5, 2, 1, 4)
	b.venue(120, 73, 5, 4, 4, 4, 4)
	b.venue(3, 0, 0) // truncated last rotation
	b.compare(t, nil)
	var queries [][2]int64
	for x := len(b.next) - 1; x >= 0; x-- {
		for _, steps := range []int64{0, 1, 9, 2, 3, 10, 7, 8, 39, 36, 40, 41, 119, 120, 121, 128, 129, 130, 541, 0, 9} {
			queries = append(queries, [2]int64{int64(x), steps})
		}
	}
	b.compare(t, queries)
}

func TestSparseAcrossByteBoundary(t *testing.T) {
	var b billboard
	b.venue(120, 0, 5, 4, 4)
	b.venue(120, 117, 5, 4, 4, 4, 4)
	start := int64(len(b.next) - 4)
	// The final entrance crosses from IDs above 255 to lower IDs,
	// then visits 120 rotation cards after nine welcome and ad plays.
	for _, steps := range []int64{0, 1, 4, 5, 9, 10, 128, 129, 130, 249, 607} {
		b.compare(t, [][2]int64{{start, steps}, {start + 2, steps}})
	}
}

func TestLongDrift(t *testing.T) {
	var b billboard
	b.add(0, 2000, -4000, -2000, 0, 5000, 2000, -4000, 0)
	b.add(5, 5000, -2000, 0)
	b.add(8, -4000, -6000)
	const h int64 = 1_000_000_000_000_000
	// The eight-card rotation loses 1000 ms. From card 11, five
	// lead cards cost -7000 ms and the last three plays cost -2000.
	const whole = (h - 5) / 8
	queries := [][2]int64{{11, h}, {9, h - 1}, {11, h}, {0, h}, {0, 0}, {0, 0}}
	ends, sums := b.checked(t, queries)
	want := []int64{-1000*whole - 9000, -1000*whole - 6000, -1000*whole - 9000, -1000 * (h / 8), 0, 0}
	if !slices.Equal(ends, []int{0, 2, 0, 0, 0, 0}) {
		t.Fatalf("wrong final cards %v", ends)
	}
	for i, drift := range want {
		if sums[i].Cmp(big.NewInt(drift)) != 0 {
			t.Fatalf("request %d got %v want %d", i, sums[i], drift)
		}
	}
	// A caller can mutate a saved reply, even enough to grow its storage.
	sums[0].Lsh(sums[0], 130)
	sums[4].SetInt64(1)
	for _, i := range []int{1, 2, 3, 5} {
		if sums[i].Cmp(big.NewInt(want[i])) != 0 {
			t.Fatalf("reply %d shared storage", i)
		}
	}
}

func TestOneCardTotals(t *testing.T) {
	const h int64 = 1_000_000_000_000_000
	// A 20-second teaser with 12 fade frames can exceed signed int64.
	// Also exercise the wider permitted cost bounds on the same graph.
	for _, test := range []struct {
		cost int64
		want string
	}{
		{10480, "10480000000000000000"},
		{-4000, "-4000000000000000000"},
		{0, "0"},
		{1000000, "1000000000000000000000"},
		{-1000000, "-1000000000000000000000"},
	} {
		for _, sparseBatch := range []bool{false, true} {
			var b billboard
			if sparseBatch {
				b.venue(120, 31, 5, 4, 3)
			}
			x := len(b.next)
			b.add(x, test.cost)
			ends, sums := b.checked(t, [][2]int64{{int64(x), h}})
			if ends[0] != x || sums[0].String() != test.want {
				t.Fatalf("card %d cost %d got (%d, %v) want (%d, %s)", x, test.cost, ends[0], sums[0], x, test.want)
			}
		}
	}
}

func TestBalancedRotationAtIndexThreshold(t *testing.T) {
	var b billboard
	b.venue(120, 0, 0)
	b.add(120, 2000, -2000, 0, 0, 2000, -2000, 0, 0)
	b.add(125, 5000) // Last sponsor card. No space remains for welcomes.
	// One request fits the 129-card budget exactly. Two need the index.
	// Every full rotation cancels. Seven plays omit card 124 and its
	// 2000 ms, leaving 3000 ms of the sponsor's original 5000 ms.
	q := [2]int64{128, 1_000_000_000_000_000}
	for _, queries := range [][][2]int64{{q}, {q, q}} {
		ends, sums := b.checked(t, queries)
		for i := range queries {
			if ends[i] != 124 || sums[i].Cmp(big.NewInt(3000)) != 0 {
				t.Fatalf("batch size %d reply %d got (%d, %v)", len(queries), i, ends[i], sums[i])
			}
		}
	}
}
