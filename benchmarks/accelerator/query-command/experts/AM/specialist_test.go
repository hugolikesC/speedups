package expert

import (
	"math/big"
	"testing"
)

// Use the literal ordered pair calculation, including diagonal pairs.
func pairOracle(left, right []Row) *big.Int {
	answer := new(big.Int)
	var a, b big.Int
	for _, document := range left {
		for _, peer := range right {
			if document[2] != peer[2] {
				continue
			}
			a.SetInt64(document[3])
			b.SetInt64(peer[3])
			a.Sub(&a, &b)
			a.Mul(&a, &a)
			answer.Add(answer, &a)
		}
	}
	return answer
}

func compareSmall(t *testing.T, left, right []Row) {
	t.Helper()
	beforeLeft := append([]Row(nil), left...)
	beforeRight := append([]Row(nil), right...)
	want := pairOracle(left, right)
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("got %v, want %v for left %v and right %v", got, want, left, right)
	}
	for i := range left {
		if left[i] != beforeLeft[i] {
			t.Fatalf("left row %d changed", i)
		}
	}
	for i := range right {
		if right[i] != beforeRight[i] {
			t.Fatalf("right row %d changed", i)
		}
	}
}

func exampleRows(size, mode, side int) []Row {
	widths := [...]int64{-1000000, 1000000, 0, -46, 13, -999999, 7, 7, 85}
	sparse := [...]int64{-1000000, 1000000, -53, 123456, -1000000, 1000000, 0}
	rows := make([]Row, size)
	for i := range rows {
		j := i
		if mode == 6 {
			j = i / 2
		}
		key := int64(0)
		switch mode {
		case 0:
			key = -1000000
		case 1:
			key = int64(2*j + side)
		case 2:
			key = int64(j - size/2)
			if side == 1 {
				key = -key
			}
		case 3:
			key = sparse[(j+side)%len(sparse)]
		case 4:
			key = int64(3*((j*5+side)%7) - 9)
		case 5:
			key = int64(j*10000 - 40000)
			if side == 1 {
				key = int64(20000 - j*10000)
			}
		case 6:
			key = int64(j%3 - 1)
		case 7:
			key = int64((j*17+side)%41 - 20)
		}
		rows[i] = Row{int64(j - 3), int64(side*2000000 - 1000000), key, widths[(j+mode+2*side)%len(widths)]}
	}
	return rows
}

func TestOrderedPairs(t *testing.T) {
	for mode := 0; mode < 8; mode++ {
		for n := 0; n <= 7; n++ {
			for m := 0; m <= 7; m++ {
				compareSmall(t, exampleRows(n, mode, 0), exampleRows(m, mode, 1))
			}
		}
	}
	// Use larger spans with both compact offsets and sparse ranks.
	for _, mode := range []int{3, 5, 7} {
		compareSmall(t, exampleRows(48, mode, 0), exampleRows(39, mode, 1))
	}
	compareSmall(t, nil, nil)
}

func TestSeparateBindings(t *testing.T) {
	for _, mode := range []int{0, 3, 5, 6, 7} {
		rows := exampleRows(38, mode, 0)
		compareSmall(t, rows, rows)
		peers := append([]Row(nil), rows...)
		compareSmall(t, rows, peers)
		for i := range peers {
			peers[i][0] = -peers[i][0]
			peers[i][1] = 1000000
		}
		compareSmall(t, rows, peers)
		last := len(peers) - 1
		peers[last][3] = 314159
		compareSmall(t, rows, peers)
		peers[last] = rows[last]
		peers[last][2] = 999997
		compareSmall(t, rows, peers)
		compareSmall(t, rows[:len(rows)-1], rows[1:])
	}
	zero1, zero2 := Solve(nil, nil), Solve(nil, nil)
	if zero1 == nil || zero2 == nil || zero1 == zero2 || zero1.Sign() != 0 || zero2.Sign() != 0 {
		t.Fatal("empty calls must return fresh zero integers")
	}
}

func TestAnalyticExtremes(t *testing.T) {
	// Analytic expectations only. No large case visits pairs.
	const n = 16384
	left, right := make([]Row, n), make([]Row, n)
	for i := range left {
		left[i] = Row{0, 0, -1000000, -1000000}
		right[i] = Row{0, 0, -1000000, 1000000}
	}
	want := new(big.Int).Mul(big.NewInt(n*n), big.NewInt(4000000000000))
	if got := Solve(left, right); got == nil || got.Cmp(want) != 0 {
		t.Fatalf("maximum sum got %v, want %v", got, want)
	}
	copy(right, left)
	if got := Solve(left, right); got == nil || got.Sign() != 0 {
		t.Fatalf("large cancelling products gave %v", got)
	}

	// Each group has half its widths at each extreme. Its ordered
	// cross-sign pairs number count^2 / 2. Two small groups together
	// overflow a signed partial sum and the last needs wide products.
	want.SetInt64(0)
	start := 0
	for key, count := range []int{3000, 3000, n - 6000} {
		for j := 0; j < count; j++ {
			width := int64(-1000000)
			if j < count/2 {
				width = 1000000
			}
			left[start+j] = Row{1, 2, int64(key), width}
		}
		start += count
		term := new(big.Int).Mul(big.NewInt(int64(count*count)), big.NewInt(2000000000000))
		want.Add(want, term)
	}
	copy(right, left)
	if got := Solve(left, right); got == nil || got.Cmp(want) != 0 {
		t.Fatalf("mixed groups got %v, want %v", got, want)
	}
}
