package expert

import (
	"math/big"
	"math/rand"
	"testing"
)

// Sum the source expression directly with no grouping or expansion.
func exactPairs(left, right []Row) *big.Int {
	var score, h, n, k, m, first, second big.Int
	for _, doc := range left {
		h.SetInt64(doc[2])
		n.SetInt64(doc[3])
		for _, peer := range right {
			if doc[1] == peer[1] {
				continue
			}
			k.SetInt64(peer[2])
			m.SetInt64(peer[3])
			first.Mul(&h, &m)
			second.Mul(&n, &k)
			first.Sub(&first, &second)
			first.Mul(&first, &first)
			score.Add(&score, &first)
		}
	}
	return &score
}

func comparePairs(t *testing.T, left, right []Row) {
	t.Helper()
	beforeL := append([]Row(nil), left...)
	beforeR := append([]Row(nil), right...)
	want := exactPairs(left, right)
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("got %v, want %s for %v and %v", got, want, beforeL, beforeR)
	}
	for i := range left {
		if left[i] != beforeL[i] {
			t.Fatalf("modified left row %d", i)
		}
	}
	for i := range right {
		if right[i] != beforeR[i] {
			t.Fatalf("modified right row %d", i)
		}
	}
}

func TestHandExamples(t *testing.T) {
	a := Row{-7, -2, 1, 4}
	b := Row{-7, 2, 2, 6}
	ignored := Row{123, -2, -1000000, 1000000}
	for _, trial := range []struct {
		left, right []Row
		want        int64
	}{
		{nil, nil, 0},
		{[]Row{a}, nil, 0},
		{nil, []Row{b}, 0},
		{[]Row{a}, []Row{ignored}, 0},
		{[]Row{a}, []Row{b}, 4},
		{[]Row{a, b}, []Row{a, b}, 8},
		{[]Row{a, a}, []Row{b, ignored, b, b}, 24},
		{[]Row{{0, 0, 1000000, 999999}}, []Row{{0, 1, 999999, 999998}}, 1},
		{[]Row{{0, 0, -2, 0}}, []Row{{0, 1, 0, 3}}, 36},
	} {
		comparePairs(t, trial.left, trial.right)
		got := Solve(trial.left, trial.right)
		if got == nil || got.Cmp(big.NewInt(trial.want)) != 0 {
			t.Fatalf("got %v, want %d", got, trial.want)
		}
	}
}

func sampleRows(r *rand.Rand, size, keys, scale, offset int) []Row {
	draw := func() int64 {
		switch scale {
		case 0:
			return int64(r.Intn(31) - 15)
		case 1:
			return int64(r.Intn(2000001) - 1000000)
		case 2:
			v := [...]int64{-1000000, -999999, -1, 0, 1, 999999, 1000000}
			return v[r.Intn(len(v))]
		default:
			return int64(r.Intn(20001) - 10000)
		}
	}
	rows := make([]Row, size)
	for i := range rows {
		var key int64
		switch keys {
		case 0:
			key = -1000000
		case 1:
			key = int64(5 - i + offset)
		case 2:
			key = int64(r.Intn(5) - 2 + offset)
		case 3:
			labels := [...]int64{-1000000, 762341, 0, 1000000, -3}
			key = labels[r.Intn(len(labels))]
		case 4:
			key = int64((i/3+offset)%3-1) * 1000000
		case 5:
			key = int64(r.Intn(2000001) - 1000000)
		default:
			key = int64((i*7+offset)%11-5) * 100000
		}
		rows[i] = Row{int64(r.Intn(3) - 1), key, draw(), draw()}
		if keys != 1 && i != 0 && r.Intn(6) == 0 {
			rows[i] = rows[i-1]
		}
	}
	return rows
}

func TestGeneratedPairs(t *testing.T) {
	r := rand.New(rand.NewSource(390076))
	for trial := 0; trial < 448; trial++ {
		keys, scale := trial%7, (trial/7)%4
		left := sampleRows(r, r.Intn(15), keys, scale, 0)
		right := sampleRows(r, r.Intn(17), keys, scale, 1)
		switch trial % 11 {
		case 0:
			right = left
		case 1:
			right = append([]Row(nil), left...)
			for i := range right {
				right[i][0] = 1000000
			}
		case 2:
			right = append([]Row(nil), left...)
			if len(right) > 0 {
				last := len(right) - 1
				right[last][3] = -right[last][3]
			}
		case 3:
			if len(left) > 1 {
				right = left[1:]
			}
		case 4:
			right = sampleRows(r, len(left)+3, (keys+2)%7, (scale+1)%4, 2)
		}
		comparePairs(t, left, right)
		comparePairs(t, right, left)
	}
}

func TestLargeDeductions(t *testing.T) {
	// Each small matching folder contributes 2^58. The sum of these
	// deductions exceeds the signed limit. Interleave a wide deduction.
	var left, right, self []Row
	for i := int64(0); i < 70; i++ {
		a := Row{0, i, 1 << 14, 0}
		b := Row{0, i, 0, 1 << 15}
		if i == 36 {
			a[2], b[3] = -1000000, 1000000
		}
		left = append(left, a)
		right = append(right, b)
		self = append(self, a, b)
	}
	comparePairs(t, left, right)
	comparePairs(t, self, self)
}

func TestWideCancellation(t *testing.T) {
	// Two almost proportional rows yield a determinant of -1.
	a := Row{77, -1000000, 1000000, 999999}
	b := Row{77, 1000000, 999999, 999998}
	snapshot := []Row{a, b, a, b}
	comparePairs(t, snapshot, snapshot)
	// The same-folder exclusion removes the large terms of the full score.
	left := []Row{{2, -1, 1000000, 0}, {2, 1, 0, 1000000}}
	right := []Row{{3, -1, 0, -1000000}, {3, 1, 1000000, 0}}
	comparePairs(t, left, right)
}

func TestFolderOrder(t *testing.T) {
	rows := []Row{
		{-1, -1000000, 6, -11},
		{-1, -1000000, 3, 1},
		{-1, -20, 1, 0},
		{-1, 7000, 5, 7},
		{-1, 7000, 5, 7},
		{-1, 7000, 13, -8},
		{-1, 1000000, 0, 4},
	}
	comparePairs(t, rows, rows)
	reversed := make([]Row, len(rows))
	for i := range rows {
		reversed[len(rows)-1-i] = rows[i]
	}
	comparePairs(t, reversed, reversed)
	comparePairs(t, rows, reversed)
	// Changing direction splits both repeated labels into separate runs.
	rows[1], rows[5] = rows[5], rows[1]
	comparePairs(t, rows, rows)
	comparePairs(t, rows, reversed)
}

func TestFullCapacity(t *testing.T) {
	// Exactly half of the ordered pairs have different labels. Each
	// contributes (2 * 10^12)^2. No pair enumeration is needed here.
	const size = 16384
	rows := make([]Row, size)
	for i := range rows {
		sign := int64(1)
		if i%2 != 0 {
			sign = -1
		}
		rows[i] = Row{0, sign * 1000000, 1000000, sign * 1000000}
	}
	difference := big.NewInt(2000000000000)
	want := new(big.Int).Mul(difference, difference)
	want.Mul(want, big.NewInt(size*(size/2)))
	if got := Solve(rows, rows); got == nil || got.Cmp(want) != 0 {
		t.Fatalf("full self score %v, want %s", got, want)
	}
	want.Rsh(want, 1)
	if got := Solve(rows, rows[:size/2]); got == nil || got.Cmp(want) != 0 {
		t.Fatalf("unequal table score %v, want %s", got, want)
	}
}

func TestIndependentResults(t *testing.T) {
	a, b := Solve(nil, nil), Solve([]Row{{0}}, []Row{{0}})
	if a == nil || b == nil || a.Sign() != 0 || b.Sign() != 0 {
		t.Fatal("expected two non-nil zeros")
	}
	a.SetInt64(1)
	if b.Sign() != 0 {
		t.Fatal("zero answers share mutable state")
	}
}
