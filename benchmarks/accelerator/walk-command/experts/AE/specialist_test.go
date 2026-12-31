package expert

import (
	"math/big"
	"slices"
	"testing"
)

// Construct chosen board shapes directly. A canal pair gives its length
// and the local tile where it rejoins a previous channel.
func addBoard(t *testing.T, next []int, cost []int64, size, loop int, canals ...[2]int) ([]int, []int64) {
	t.Helper()
	at := len(next)
	coins := [...]int64{0, 1, -4, 0, 0, -2, 3, 0, 2, -1}
	for j := 0; j < size; j++ {
		next = append(next, at+j+1)
		cost = append(cost, coins[(at+j)%len(coins)])
	}
	next[at+loop-1] = at
	cost[at] = 3 + int64(at%4)
	if loop > 1 {
		cost[at+loop-1] = -4
	}
	pos := loop
	for _, canal := range canals {
		width, target := canal[0], canal[1]
		if target < 0 || target >= pos || width < 1 || width > 8 || (width == 1 && pos+1 != size) {
			t.Fatal("invalid canal")
		}
		pos += width
		next[at+pos-1] = at + target
	}
	if pos != size {
		t.Fatal("incorrect board length")
	}
	return next, cost
}

// Trace short queries literally. For long queries discover the first
// repeated state with a map, independently of tile numbering or run edges.
func expected(next []int, cost []int64, x int, steps int64) (int, *big.Int) {
	var sum int64
	if steps <= 256 {
		for ; steps > 0; steps-- {
			sum += cost[x]
			x = next[x]
		}
		return x, big.NewInt(sum)
	}

	seen := make(map[int]int)
	var path []int
	var before []int64
	for {
		if start, found := seen[x]; found {
			length := int64(len(path) - start)
			count := steps - int64(start)
			stop := start + int(count%length)
			result := new(big.Int).Mul(big.NewInt(sum-before[start]), big.NewInt(count/length))
			result.Add(result, big.NewInt(before[stop]))
			return path[stop], result
		}
		if int64(len(path)) == steps {
			return x, big.NewInt(sum)
		}
		seen[x] = len(path)
		path = append(path, x)
		before = append(before, sum)
		sum += cost[x]
		x = next[x]
	}
}

func compareBatch(t *testing.T, next []int, cost []int64, qs [][2]int64) {
	t.Helper()
	oldNext, oldCost, oldQueries := slices.Clone(next), slices.Clone(cost), slices.Clone(qs)
	states, sums := Solve(next, cost, qs)
	if !slices.Equal(next, oldNext) || !slices.Equal(cost, oldCost) || !slices.Equal(qs, oldQueries) {
		t.Fatal("input changed")
	}
	if len(states) != len(qs) || len(sums) != len(qs) {
		t.Fatal("wrong result lengths")
	}
	seen := make(map[*big.Int]bool)
	for i, q := range qs {
		state, amount := expected(next, cost, int(q[0]), q[1])
		if sums[i] == nil || states[i] != state || sums[i].Cmp(amount) != 0 {
			t.Fatalf("query %d %v got (%d, %v), want (%d, %v)", i, q, states[i], sums[i], state, amount)
		}
		if seen[sums[i]] {
			t.Fatal("duplicate result pointer")
		}
		seen[sums[i]] = true
		// A write and subsequent growth must leave all later answers intact.
		sums[i].SetInt64(93)
		sums[i].Lsh(sums[i], 140)
	}
}

func TestSmallBoards(t *testing.T) {
	for size := 1; size <= 3; size++ {
		next, cost := addBoard(t, nil, nil, size, size)
		compareBatch(t, next, cost, nil)
		var qs [][2]int64
		for i := size - 1; i >= 0; i-- {
			for _, steps := range []int64{1, 0, 2, 3, 4, 7, 257, 1_000_000_000_000_000, 1} {
				qs = append(qs, [2]int64{int64(i), steps})
			}
		}
		compareBatch(t, next, cost, qs)
	}
	next, cost := addBoard(t, nil, nil, 4, 2, [2]int{2, 1})
	cost[0] = 4 // Zero total per lap, nonzero partial laps.
	compareBatch(t, next, cost, [][2]int64{{2, 2}, {2, 3}, {2, 4}, {3, 999_999_999_999_999}, {2, 2}})
}

func TestMixedBoards(t *testing.T) {
	next, cost := addBoard(t, nil, nil, 32, 18, [2]int{5, 10}, [2]int{3, 20}, [2]int{6, 23})
	next, cost = addBoard(t, next, cost, 80, 60, [2]int{8, 35}, [2]int{5, 1}, [2]int{7, 64})
	next, cost = addBoard(t, next, cost, 32, 24, [2]int{7, 0}, [2]int{1, 29})
	var canals [][2]int
	for pos := 45; pos < 91; pos += 2 {
		dest := pos - 2
		if pos == 45 {
			dest = 0
		}
		canals = append(canals, [2]int{2, dest})
	}
	next, cost = addBoard(t, next, cost, 91, 45, canals...)
	var qs [][2]int64
	for i := len(next) - 1; i >= 0; i-- {
		for _, steps := range []int64{0, 1, 2, 7, 8, 17, 18, 19, 44, 45, 46, 59, 60, 61, 90, 91, 92, 204} {
			qs = append(qs, [2]int64{int64(i), steps})
		}
	}
	compareBatch(t, next, cost, qs)

	// A pair of requests uses the small workspace. Move its origin across
	// boards in both directions and compare with the same requests together.
	var long [][2]int64
	for i := 0; i < len(next); i++ {
		pair := [][2]int64{
			{int64(len(next) - 1 - i), 1_000_000_000_000_000},
			{int64(i), 999_999_999_999_999 - int64(i)},
		}
		compareBatch(t, next, cost, pair)
		long = append(long, pair...)
	}
	compareBatch(t, next, cost, long)
}

func TestWideTotals(t *testing.T) {
	// Retain the same valid channels and exercise the wider cost contract.
	next := []int{1, 0, 3, 1}
	for _, sign := range []int64{1, -1} {
		cost := []int64{sign * 1_000_000, sign * 1_000_000, -sign * 999_999, sign * 17}
		compareBatch(t, next, cost, [][2]int64{
			{2, 1_000_000_000_000_000}, {0, 1_000_000_000_000_000},
			{1, 999_999_999_999_999}, {2, 1_000_000_000_000_000}, {3, 0},
		})
	}
}

func TestSavedReplies(t *testing.T) {
	// One request for fewer than 181 tiles also exercises the clipped
	// workspace. The last canal visits two earlier canals before the loop.
	next, cost := addBoard(t, nil, nil, 32, 16, [2]int{8, 0}, [2]int{8, 16})
	next, cost = addBoard(t, next, cost, 91, 67, [2]int{8, 0}, [2]int{8, 67}, [2]int{8, 75})
	qs := [][2]int64{{122, 1_000_000_000_000_000}}
	compareBatch(t, next, cost, qs)
	wantState, wantSum := expected(next, cost, 122, qs[0][1])
	states, sums := Solve(next, cost, qs)
	revised := slices.Clone(cost)
	revised[32] = 6
	compareBatch(t, next, revised, qs)
	if states[0] != wantState || sums[0].Cmp(wantSum) != 0 {
		t.Fatal("a later call altered a saved reply")
	}
}
