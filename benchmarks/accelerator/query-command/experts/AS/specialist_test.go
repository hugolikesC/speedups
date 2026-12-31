package expert

import (
	"math/big"
	"math/rand"
	"testing"
)

// Evaluate the source expression directly, with no grouping or symmetry.
func pairOracle(left, right []Row) *big.Int {
	sum := new(big.Int)
	var x, y, delta big.Int
	for _, page := range left {
		x.SetInt64(page[3])
		for _, peer := range right {
			if page[2] == peer[2] {
				y.SetInt64(peer[3])
				delta.Sub(&x, &y)
				delta.Mul(&delta, &delta)
				sum.Add(sum, &delta)
			}
		}
	}
	return sum
}

func checkPairs(t *testing.T, id int, left, right []Row) {
	t.Helper()
	a := append([]Row(nil), left...)
	b := append([]Row(nil), right...)
	want := pairOracle(left, right)
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("case %d, left %v, right %v, got %v, want %v", id, a, b, got, want)
	}
	for i := range a {
		if left[i] != a[i] {
			t.Fatalf("case %d changed left row %d", id, i)
		}
	}
	for i := range b {
		if right[i] != b[i] {
			t.Fatalf("case %d changed right row %d", id, i)
		}
	}
}

func TestPairSums(t *testing.T) {
	r := rand.New(rand.NewSource(390037))
	labels := [...]int64{-1000000, -897, -256, -129, -128, -1, 0, 1, 3, 127, 128, 129, 256, 1000000}
	makeRows := func(n int) []Row {
		rows := make([]Row, n)
		for i := range rows {
			key := labels[r.Intn(len(labels))]
			value := int64(r.Intn(2000001) - 1000000)
			if i%4 == 0 {
				value = 1000000
			} else if i%4 == 1 {
				value = -1000000
			}
			rows[i] = Row{int64(r.Intn(5) - 2), int64(r.Intn(2000001) - 1000000), key, value}
		}
		return rows
	}
	for id := 0; id < 480; id++ {
		n := 2 + r.Intn(14)
		left, right := makeRows(n), makeRows(2+r.Intn(16))
		switch id % 12 {
		case 0:
			left = nil
		case 1:
			right = left
		case 2:
			right = append([]Row(nil), left...)
			for i := range right {
				right[i][0], right[i][1] = -1000000, 1000000
			}
		case 3:
			for i := range left {
				left[i][2] = -1000000
			}
			for i := range right {
				right[i][2] = -1000000
			}
		case 4:
			right = makeRows(n)
			for i := range left {
				key := int64(i*257 - 2000)
				left[i][2], right[n-i-1][2] = key, key
			}
		case 5:
			for i := range left {
				left[i][2] = int64(i + 1)
			}
			for i := range right {
				right[i][2] = -int64(i + 1)
			}
		case 6:
			left[1] = left[0]
			right[0][2] = left[0][2]
			right[0][3] = -1000000
			right[1] = right[0]
		case 7:
			right = append([]Row(nil), left...)
			right[n-1][3] = -right[n-1][3]
		case 8:
			right = right[:1]
			right[0][2] = left[1][2]
		case 9:
			for i := range left {
				left[i][2] = int64(r.Intn(5) - 3)
			}
			for i := range right {
				right[i][2] = int64(r.Intn(5) - 3)
			}
		case 10:
			right = makeRows(n)
			for i := range left {
				left[i][2] = int64(r.Intn(2000001) - 1000000)
				right[i][2] = left[i][2]
			}
		}
		checkPairs(t, id, left, right)
		checkPairs(t, id, right, left)
	}
}

func TestFreshZero(t *testing.T) {
	a, b := Solve(nil, nil), Solve([]Row{}, []Row{})
	if a == nil || b == nil || a.Sign() != 0 || b.Sign() != 0 {
		t.Fatal("expected two zero results")
	}
	a.SetInt64(1)
	if b.Sign() != 0 {
		t.Fatal("shared result storage")
	}
}

func TestLargePairSums(t *testing.T) {
	const size = 1 << 14
	left, right := make([]Row, size), make([]Row, size)
	for i := range left {
		left[i] = Row{0, 0, -1, -1000000}
		right[i] = Row{0, 0, -1, 1000000}
	}
	check := func(name string, want *big.Int) {
		t.Helper()
		if got := Solve(left, right); got == nil || got.Cmp(want) != 0 {
			t.Fatalf("%s got %v, want %v", name, got, want)
		}
	}
	// Every pair differs by two million lines.
	gapSquared := big.NewInt(4000000000000)
	check("opposite extremes", new(big.Int).Lsh(gapSquared, 28))

	// Exactly half the ordered pairs now cross from one extreme to the other.
	copy(left[size/2:], right[size/2:])
	copy(right, left)
	want := new(big.Int).Lsh(gapSquared, 27)
	check("equal copies", want)

	// A last-row change removes 8192 nonzero terms after the provisional
	// paired sum has already grown beyond a machine word.
	right[size-1][2] = 999999
	want.Sub(want, new(big.Int).Lsh(gapSquared, 13))
	check("late mismatch", want)
}
