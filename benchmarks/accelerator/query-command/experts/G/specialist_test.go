package expert

import (
	"math/big"
	"math/rand"
	"testing"
)

// Independent pair evaluator. Both subtraction and squaring use big.Int.
func directPairsG(left, right []Row) *big.Int {
	var total, x, y big.Int
	for _, a := range left {
		for _, b := range right {
			if a[1] == b[1] {
				x.SetInt64(a[2])
				y.SetInt64(b[2])
				x.Sub(&x, &y)
				x.Mul(&x, &x)
				total.Add(&total, &x)
			}
		}
	}
	return &total
}

func verifyG(t *testing.T, trial int, left, right []Row) {
	t.Helper()
	want := directPairsG(left, right)
	savedLeft := append([]Row(nil), left...)
	savedRight := append([]Row(nil), right...)
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("case %d got %v, want %v for %v and %v", trial, got, want, left, right)
	}
	for i := range savedLeft {
		if left[i] != savedLeft[i] {
			t.Fatalf("case %d changed left row %d", trial, i)
		}
	}
	for i := range savedRight {
		if right[i] != savedRight[i] {
			t.Fatalf("case %d changed right row %d", trial, i)
		}
	}
}

func testRowsG(r *rand.Rand, n, mode int) []Row {
	rows := make([]Row, n)
	sparse := [...]int64{-1000000, -819, 0, 999983, 1000000}
	field := func() int64 { return int64(r.Intn(2000001)) - 1000000 }
	for i := range rows {
		var key int64
		switch mode {
		case 0:
			key = -1000000
		case 1:
			key = int64(i) - 11
		case 2:
			key = int64(r.Intn(7)) - 4
		case 3:
			key = sparse[r.Intn(len(sparse))]
		case 4:
			key = 37001*int64(i) - 900000
		default:
			key = field()
		}
		x := field()
		if i%5 == 0 {
			x = -1000000
		} else if i%5 == 1 {
			x = 1000000
		}
		rows[i] = Row{int64(r.Intn(3)) - 1, key, x, field()}
		if i > 0 && i%4 == 0 && (mode == 0 || mode == 2 || mode == 3) {
			rows[i] = rows[i-1]
		}
	}
	r.Shuffle(n, func(i, j int) { rows[i], rows[j] = rows[j], rows[i] })
	return rows
}

func TestDirectoryPairs(t *testing.T) {
	r := rand.New(rand.NewSource(39017))
	for trial := 0; trial < 432; trial++ {
		mode := trial % 6
		n, m := 9+r.Intn(13), 9+r.Intn(21)
		a := testRowsG(r, n, mode)
		b := testRowsG(r, m, mode)
		switch (trial / 6) % 12 {
		case 0:
			a = nil
		case 1:
			b = b[:0]
		case 2:
			a, b = a[:r.Intn(9)], b[:r.Intn(9)]
		case 3:
			b = a
		case 4, 5, 6, 7:
			b = append([]Row(nil), a...)
			switch (trial / 6) % 12 {
			case 5:
				for i := range b {
					b[i][0] = -1000000
					b[i][3] = 1000000
				}
			case 6:
				b[n-1][1] = 777777
			case 7:
				b[n-1][2] = 777777
			}
		case 8:
			b = append([]Row(nil), a...)
			r.Shuffle(n, func(i, j int) { b[i], b[j] = b[j], b[i] })
		case 9:
			b = testRowsG(r, m, (mode+1)%6)
		case 10:
			b = append(b, a[0], a[0])
		}
		verifyG(t, trial, a, b)
		verifyG(t, trial, b, a)
	}
}

func TestDirectoryBoundaries(t *testing.T) {
	verifyG(t, -1, nil, nil)
	// The largest direct sum and the next possible pair count.
	left, right := []Row{{-1, 0, -1000000, 1}}, make([]Row, 65)
	for i := range right {
		right[i] = Row{-1, 0, 1000000, -1}
	}
	verifyG(t, 490, left, right[:64])
	verifyG(t, 491, left, right)
	verifyG(t, 492, right, left)

	a, b := make([]Row, 9), make([]Row, 19)
	for i := range a {
		a[i] = Row{-1, -8, 1000000, 0}
	}
	for i := range b {
		b[i] = Row{-1, int64(i) - 9, -1000000, 0}
	}
	// Widths 18 and 19 straddle the dense index cutoff. Test misses
	// on both sides of that range, including extreme signed keys.
	b[0][1], b[18][1] = -1000000, 1000000
	for j, upper := range []int64{9, 10} {
		a[0][1], b[17][1] = upper, upper
		verifyG(t, 500+j, a, b)
		verifyG(t, 510+j, b, a)
	}
	for i := range a {
		a[i][1] = -999999
	}
	verifyG(t, 520, a, b)
}

func TestBeyondMachineWord(t *testing.T) {
	const n = 4096
	a, b := make([]Row, n), make([]Row, n)
	for i := range a {
		a[i] = Row{0, -73, -1000000, 11}
		b[i] = Row{0, -73, 1000000, -11}
	}
	// All 2^24 pairs have squared distance 4*10^12.
	want := new(big.Int).Lsh(big.NewInt(4000000000000), 24)
	first := Solve(a, b)
	if first == nil || first.Cmp(want) != 0 {
		t.Fatalf("opposite sizes got %v, want %v", first, want)
	}
	// Equal projections in separate slices. Exactly half the ordered
	// pairs cross between the two halves.
	for i := range a {
		if i < n/2 {
			b[i][2] = a[i][2]
		} else {
			a[i][2] = b[i][2]
		}
	}
	half := new(big.Int).Rsh(want, 1)
	got := Solve(a, b)
	if got == nil || got.Cmp(half) != 0 {
		t.Fatalf("self join got %v, want %v", got, half)
	}
	got.SetInt64(0)
	if first.Cmp(want) != 0 {
		t.Fatal("a later result changed an earlier answer")
	}
}
