package expert

import (
	"math/big"
	"testing"
)

// Evaluate the original ordered pairs directly on small inputs. Even
// subtraction and squaring here use arbitrary precision.
func directPairs(left, right []Row) *big.Int {
	var answer, a, b, difference big.Int
	for _, page := range left {
		for _, peer := range right {
			if page[0] != peer[0] {
				continue
			}
			a.SetInt64(page[3])
			b.SetInt64(peer[3])
			difference.Sub(&a, &b)
			difference.Mul(&difference, &difference)
			answer.Add(&answer, &difference)
		}
	}
	return &answer
}

func checkPairs(t *testing.T, left, right []Row) {
	t.Helper()
	a, b := append([]Row(nil), left...), append([]Row(nil), right...)
	want := directPairs(left, right)
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("got %v want %v for %v and %v", got, want, a, b)
	}
	for i := range a {
		if left[i] != a[i] {
			t.Fatalf("left input changed at row %d", i)
		}
	}
	for j := range b {
		if right[j] != b[j] {
			t.Fatalf("right input changed at row %d", j)
		}
	}
}

func makeTraffic(n, side, mode int) []Row {
	values := [...]int64{-1000000, 1000000, 0, -64, 291, 1000000, -1, -999999, 4, 17, 0}
	keys := [...]int64{-1000000, 1000000, -23, -1000000, -23, 900007, 1000000}
	rows := make([]Row, n)
	for i := range rows {
		var directory int64
		switch mode {
		case 0:
			directory = -1000000
		case 1:
			// Unique directories on each side in opposite orders.
			index := i
			if side == 1 {
				index = n - 1 - i
			}
			directory = int64(index*123457 - 700000)
		case 2:
			// Compact ranges. Probe both sides of the indexed interval.
			directory = int64((2*i+side)%(3+2*side) - 1 - side)
		case 3:
			directory = keys[(i+2*side)%len(keys)]
		case 4:
			directory = int64(2*i + side)
		case 5:
			directory = keys[(i/2+side)%len(keys)]
		}
		rows[i] = Row{directory, int64(i%3 - 1), values[(n+i+side)%len(values)], values[(3*i+side+mode)%len(values)]}
		if mode == 5 && i%2 != 0 {
			rows[i] = rows[i-1]
		}
	}
	return rows
}

func TestTrafficPairs(t *testing.T) {
	for mode := 0; mode < 6; mode++ {
		for n := 0; n <= 10; n++ {
			left := makeTraffic(n, 0, mode)
			for m := 0; m <= 10; m++ {
				checkPairs(t, left, makeTraffic(m, 1, mode))
			}
			checkPairs(t, left, left)
			checkPairs(t, left, append([]Row(nil), left...))
		}
	}
}

func TestIndependentAnswers(t *testing.T) {
	pages := []Row{{0, 5, 9, 1}, {0, 5, 9, 1}, {0, 5, 9, 4}}
	a, b := Solve(nil, pages), Solve(pages, nil)
	if a == nil || b == nil || a.Sign() != 0 || b.Sign() != 0 {
		t.Fatalf("empty results were %v and %v", a, b)
	}
	a.SetInt64(42)
	if b.Sign() != 0 {
		t.Fatal("empty answers shared mutable storage")
	}
	first := Solve(pages, pages)
	second := Solve(pages, append([]Row(nil), pages...))
	if first == nil || second == nil || first.Cmp(big.NewInt(36)) != 0 || second.Cmp(first) != 0 {
		t.Fatalf("ordered duplicate pairs got %v and %v want 36", first, second)
	}
	first.Add(first, big.NewInt(1))
	if second.Cmp(big.NewInt(36)) != 0 {
		t.Fatal("nonempty answers shared mutable storage")
	}
}

func TestLargeDirectory(t *testing.T) {
	left, right := make([]Row, 2048), make([]Row, 2305)
	for i := range left {
		left[i] = Row{-1000000, 0, 3, 1000000}
	}
	for i := range right {
		right[i] = Row{-1000000, -9, 0, -1000000}
	}
	// Every contributing pair differs by exactly two million. Derive
	// each expected answer from the pair count without visiting pairs.
	verify := func(a, b []Row, pairs int64) {
		t.Helper()
		want := new(big.Int).Mul(big.NewInt(pairs), big.NewInt(4_000_000_000_000))
		got := Solve(a, b)
		if got == nil || got.Cmp(want) != 0 {
			t.Fatalf("got %v want %v for %d unequal pairs", got, want, pairs)
		}
	}
	verify(left, right, int64(len(left)*len(right)))
	// A single unmatched outlier in each table forces a sparse index.
	left[10][0] = 1000000
	right[900][0] = 24
	verify(right, left, int64((len(left)-1)*(len(right)-1)))
	// Opposite signs within one directory contribute in both directions.
	right[900][0] = -1000000
	half := len(right) / 2
	for i := 0; i < half; i++ {
		right[i][3] = 1000000
	}
	verify(right, right, int64(2*half*(len(right)-half)))
}
