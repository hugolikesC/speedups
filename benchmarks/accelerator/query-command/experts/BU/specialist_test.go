package expert

import (
	"math/big"
	"math/rand"
	"testing"
)

// Interpret the original strict comparison independently for each pair.
func directSum(left, right []Row) *big.Int {
	total := new(big.Int)
	var higher, lower, diff big.Int
	for _, a := range left {
		higher.SetInt64(a[3])
		for _, b := range right {
			lower.SetInt64(b[3])
			if higher.Cmp(&lower) > 0 {
				diff.Sub(&higher, &lower)
				total.Add(total, &diff)
			}
		}
	}
	return total
}

func checkPairs(t *testing.T, trial int, left, right []Row) {
	t.Helper()
	leftCopy := append([]Row(nil), left...)
	rightCopy := append([]Row(nil), right...)
	want := directSum(left, right)
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("trial %d got %v, want %v for %v and %v", trial, got, want, left, right)
	}
	for i := range left {
		if left[i] != leftCopy[i] {
			t.Fatalf("trial %d changed left row %d", trial, i)
		}
	}
	for i := range right {
		if right[i] != rightCopy[i] {
			t.Fatalf("trial %d changed right row %d", trial, i)
		}
	}
}

func TestDirectionAndTies(t *testing.T) {
	a := []Row{{1, 0, -7, 4}, {1, 0, -7, 4}, {-23, 0, 9, -2}}
	b := []Row{{-1, 1, 7, -2}, {3, 0, 0, 4}, {3, 0, 0, -5}, {3, 0, 0, -5}}
	checkPairs(t, 0, a, b)
	checkPairs(t, 1, b, a)
	checkPairs(t, 2, a, a)
	checkPairs(t, 3, a, append([]Row(nil), a...))
	checkPairs(t, 4, nil, nil)
	checkPairs(t, 5, a, []Row{})
	checkPairs(t, 6, []Row{}, b)
	sample := []Row{{}, {3, 0, 0, 1}, {3, 0, 0, 4}}
	if got := Solve(sample, sample); got == nil || got.Cmp(big.NewInt(8)) != 0 {
		t.Fatalf("example gave %v", got)
	}
	zero := Solve(nil, b)
	again := Solve(a, nil)
	if zero == nil || again == nil || zero.Sign() != 0 || again.Sign() != 0 {
		t.Fatal("expected independent zero results")
	}
	zero.SetInt64(-1)
	if again.Sign() != 0 {
		t.Fatal("empty results share storage")
	}
}

func TestDeterministicPairs(t *testing.T) {
	rng := rand.New(rand.NewSource(39271))
	rows := func(n int) []Row {
		result := make([]Row, n)
		for i := range result {
			for f := range result[i] {
				result[i][f] = int64(rng.Intn(2000001) - 1000000)
			}
		}
		return result
	}
	for trial := 0; trial < 384; trial++ {
		a, b := rows(3+rng.Intn(12)), rows(3+rng.Intn(12))
		switch trial % 16 {
		case 0:
			a = nil
		case 1:
			b = b[:0]
		case 2:
			for i := range a {
				a[i][3] = -412
			}
			for i := range b {
				b[i][3] = -412
			}
		case 3:
			// All keys distinct even across tables.
			for i := range a {
				a[i][3] = int64(2*i - 11)
			}
			for j := range b {
				b[j][3] = int64(2*j - 10)
			}
			rng.Shuffle(len(a), func(i, j int) { a[i], a[j] = a[j], a[i] })
			rng.Shuffle(len(b), func(i, j int) { b[i], b[j] = b[j], b[i] })
		case 4:
			for i := range a {
				a[i][3] = int64(rng.Intn(11) - 5)
			}
			b[0][3], b[1][3] = -1000000, 1000000
		case 5:
			for i := range b {
				b[i][3] = int64(rng.Intn(11) - 5)
			}
			a[0][3], a[1][3] = 1000000, -1000000
		case 6:
			b = a
		case 7:
			b = append([]Row(nil), a...)
		case 8:
			for i := range a {
				a[i][3] = int64(rng.Intn(1000001))
			}
			for j := range b {
				b[j][3] = -int64(rng.Intn(1000001))
			}
			a[0][3], a[1][3] = 0, 1000000
			b[0][3], b[1][3] = 0, -1000000
		case 9:
			for i := range a {
				a[i][3] = int64(rng.Intn(4) - 9)
			}
			for j := range b {
				b[j][3] = int64(rng.Intn(4) - 9)
			}
			a[1], b[1] = a[0], b[0]
		case 10, 11:
			for i := range b {
				b[i][3] = -1000000 + int64(rng.Intn(256))
			}
			b[0][3], b[1][3] = -1000000, -1000000+255+int64(trial%16-10)
			a[0][3], a[1][3] = -1000000, 1000000
		case 12:
			a = a[:1]
		case 13:
			b = b[:1]
		case 14:
			a[0][3], a[1][3] = 1000000, -1000000
			b[0][3], b[1][3] = -1000000, 1000000
			a[2], b[2] = a[1], b[1]
		case 15:
			for i := range a {
				a[i][3] = 587
			}
			b[0][3], b[1][3] = -1000000, 1000000
		}
		checkPairs(t, 2*trial, a, b)
		checkPairs(t, 2*trial+1, b, a)
	}
}

func TestCompactBoundary(t *testing.T) {
	a := []Row{{0, 0, 0, -1000000}, {0, 0, 0, 0}, {0, 0, 0, 1000000}}
	b := make([]Row, 300)
	for i := range b {
		b[i][3] = int64(i - 150)
	}
	for i := 0; i < 3; i++ {
		b[len(b)-1][3] = int64(151 + i)
		checkPairs(t, i, a, b)
		checkPairs(t, i, b, a)
	}
}

func TestLargeExact(t *testing.T) {
	const n = 16384
	a, b := make([]Row, n), make([]Row, n)
	for i := 0; i < n; i++ {
		a[i][3], b[i][3] = 1000000, -1000000
	}
	if got := Solve(a, b); got == nil || got.Cmp(big.NewInt(536870912000000)) != 0 {
		t.Fatalf("maximum possible total gave %v", got)
	}
	// Three quarters of the first table beat three quarters of the second.
	// Every remaining pair ties or fails in this direction.
	for i := 0; i < n; i += 4 {
		a[i][3], b[i][3] = -1000000, 1000000
	}
	want := big.NewInt(2000000 * 12288 * 12288)
	if got := Solve(a, b); got == nil || got.Cmp(want) != 0 {
		t.Fatalf("extreme frequencies gave %v, want %v", got, want)
	}
}

func TestRadixBoundaries(t *testing.T) {
	// Values on either side of low digit rollover, with unsorted ties.
	a := []Row{
		{0, 0, 0, -998976}, {0, 0, 0, 1000000}, {0, 0, 0, -998977}, {0, 0, 0, -1000000},
		{0, 0, 0, 24}, {0, 0, 0, -999999}, {0, 0, 0, -998975}, {0, 0, 0, 999999},
	}
	b := []Row{{0, 0, 0, -998975}, {0, 0, 0, 24}, {0, 0, 0, -998976}, {0, 0, 0, -1000000}}
	repeat := func(rows []Row, copies int) []Row {
		out := make([]Row, 0, len(rows)*copies)
		for i := 0; i < copies; i++ {
			out = append(out, rows...)
		}
		return out
	}
	for _, copies := range []int{255, 256, 257} {
		left, right := repeat(a, 128), repeat(b, copies)
		want := directSum(a, b)
		want.Mul(want, big.NewInt(int64(128*copies)))
		if got := Solve(left, right); got == nil || got.Cmp(want) != 0 {
			t.Fatalf("size %d gave %v, want %v", len(left)+len(right), got, want)
		}
	}
}
