package expert

import (
	"math/big"
	"slices"
	"testing"
)

type timetable struct {
	next []int
	cost []int64
}

func (s *timetable) addRun(count, destination int, change int64) {
	for range count {
		s.next = append(s.next, len(s.next)+1)
		s.cost = append(s.cost, change)
	}
	s.next[len(s.next)-1] = destination
}

func checked(t *testing.T, s timetable, q [][2]int64) ([]int, []*big.Int) {
	t.Helper()
	n, c, requests := slices.Clone(s.next), slices.Clone(s.cost), slices.Clone(q)
	ends, totals := Solve(s.next, s.cost, q)
	if !slices.Equal(n, s.next) || !slices.Equal(c, s.cost) || !slices.Equal(requests, q) {
		t.Fatal("input changed")
	}
	if len(ends) != len(q) || len(totals) != len(q) {
		t.Fatal("wrong batch length")
	}
	seen := make(map[*big.Int]bool, len(q))
	for i, v := range totals {
		if v == nil || seen[v] {
			t.Fatalf("invalid or reused result pointer at %d", i)
		}
		seen[v] = true
	}
	return ends, totals
}

func literal(t *testing.T, s timetable, q [][2]int64) {
	t.Helper()
	ends, totals := checked(t, s, q)
	for i, request := range q {
		x := int(request[0])
		var sum int64
		for left := request[1]; left > 0; left-- {
			sum += s.cost[x]
			x = s.next[x]
		}
		if ends[i] != x || totals[i].Cmp(big.NewInt(sum)) != 0 {
			t.Fatalf("request %v gave (%d, %v), want (%d, %d)", request, ends[i], totals[i], x, sum)
		}
	}
}

func everyStart(t *testing.T, s timetable) {
	t.Helper()
	var q [][2]int64
	for x := range s.next {
		for _, steps := range []int64{0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 69, 70, 71, 78, 79, 80, 143, 277} {
			q = append(q, [2]int64{int64(x), steps})
		}
	}
	literal(t, s, q)
}

func TestTimetableShapes(t *testing.T) {
	// Truncated tours, including a one-block turnaround. At six to
	// eight blocks only the shared approach follows the five-leg tour.
	for n := 1; n <= 8; n++ {
		var s timetable
		s.addRun(min(n, 5), 0, -30)
		s.cost[min(n, 5)-1] = 120
		if n > 5 {
			s.addRun(n-5, 0, 15)
		}
		literal(t, s, nil)
		everyStart(t, s)
	}

	var s timetable
	s.addRun(10, 0, 0)
	copy(s.cost, []int64{-30, 0, 45, 15, -60, -15, 15, 60, 30, 90})
	s.addRun(2, 0, 30)
	s.addRun(1, 10, -90)
	s.addRun(6, 10, 60)
	s.addRun(2, 10, 0)
	hub := len(s.next)
	s.addRun(70, hub, 0)
	for i := range 70 {
		if i%14 == 13 {
			s.cost[hub+i] = int64(30 * (i/14 - 2))
		} else {
			s.cost[hub+i] = int64(15 * (i%14 - 6 + i/14 - 2))
		}
	}
	s.addRun(3, hub, -45)
	s.addRun(6, hub+70, 120)
	s.addRun(7, len(s.next), 0)
	everyStart(t, s)
	// Single requests exercise the bounded trace at a nonzero hub.
	for _, x := range []int{2, 16, hub, hub + 38, hub + 69, hub + 71, hub + 73, hub + 78} {
		for _, steps := range []int64{6, 8, 9, 69, 70, 78, 79, 80, 241} {
			literal(t, s, [][2]int64{{int64(x), steps}})
		}
	}
}

func TestLongTrips(t *testing.T) {
	const horizon = 1_000_000_000_000_000
	requests := [][2]int64{
		{73, horizon}, {74, horizon - 1}, {70, horizon - 2}, {71, horizon},
		{69, horizon}, {0, horizon - 9}, {73, horizon}, {40, horizon - 13},
	}
	// The last two rates also exercise signed results outside int64.
	for _, rate := range []int64{-90, 0, 60, -1000000, 1000000} {
		var s timetable
		s.addRun(70, 0, rate)
		s.addRun(3, 0, -30)
		s.addRun(6, 70, 90)
		ends, totals := checked(t, s, requests)
		for i, q := range requests {
			// Add the two pickup adjustments, then a constant
			// change per remaining leg regardless of wrap count.
			x, remaining := q[0], q[1]
			var pickup int64
			if x >= 73 {
				pickup += 90 * (79 - x)
				remaining -= 79 - x
				x = 70
			}
			if x >= 70 {
				pickup -= 30 * (73 - x)
				remaining -= 73 - x
				x = 0
			}
			want := new(big.Int).Mul(big.NewInt(rate), big.NewInt(remaining))
			want.Add(want, big.NewInt(pickup))
			end := int((x + remaining) % 70)
			oneEnd, oneSum := checked(t, s, requests[i:i+1])
			if ends[i] != end || oneEnd[0] != end || totals[i].Cmp(want) != 0 || oneSum[0].Cmp(want) != 0 {
				t.Fatalf("incorrect long trip at rate %d for request %v, want (%d, %v)", rate, q, end, want)
			}
		}
		duplicate := new(big.Int).Set(totals[6])
		totals[0].SetInt64(777)
		if totals[6].Cmp(duplicate) != 0 {
			t.Fatal("editing one answer changed its duplicate")
		}
	}
}
