package expert

import (
	"math/big"
	"math/rand"
	"testing"
)

// Compare physical row pairs and charge each qualifying pair separately.
func directBytes(left, right []Row) *big.Int {
	total := new(big.Int)
	three := big.NewInt(3)
	var delta, depth big.Int
	for _, source := range left {
		for _, target := range right {
			if source[2] > target[2] {
				delta.SetInt64(source[2])
				delta.Sub(&delta, depth.SetInt64(target[2]))
				delta.Mul(&delta, three)
				total.Add(total, &delta)
			}
		}
	}
	return total
}

func checkBytes(t *testing.T, left, right []Row) {
	t.Helper()
	a := append([]Row(nil), left...)
	b := append([]Row(nil), right...)
	want := directBytes(left, right)
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("got %v, want %v for origins %v and targets %v", got, want, a, b)
	}
	for i := range left {
		if left[i] != a[i] {
			t.Fatalf("changed origin %d", i)
		}
	}
	for i := range right {
		if right[i] != b[i] {
			t.Fatalf("changed target %d", i)
		}
	}
}

func depthRows(values ...int64) []Row {
	rows := make([]Row, len(values))
	for i, v := range values {
		rows[i] = Row{-7, int64(i) - 5, v, 1000000}
	}
	return rows
}

func TestANBoundaries(t *testing.T) {
	// A window centered at zero spans -32 through 31. Indexing origins
	// reverses the signs, so test both sets of endpoints.
	keys := depthRows(0, -32, 31, -32, 1, 2, 0, 0, -1)
	mirrored := depthRows(0, 32, -31, 32, -1, -2, 0, 0, 1)
	probes := depthRows(32, -33, 31, -32, 0, 1000000, -1000000, 30, 1, -31, 33)
	broad := depthRows(-1000000, 7, 1000000, -1, -1, 0, -7, 15, 31, -32)
	inputs := [][]Row{nil, {}, keys, mirrored, probes, broad, keys[:8], keys[:1]}
	for _, left := range inputs {
		for _, right := range inputs {
			checkBytes(t, left, right)
		}
	}
	// The smaller side fails the narrow check. Its probes span both
	// sides of the second window, which fits in either orientation.
	cluster := depthRows(-500, -508, -489, -500, -510, -503, -501, -505, -499, -495, -490, -491)
	checkBytes(t, broad, cluster)
	checkBytes(t, cluster, broad)
	checkBytes(t, depthRows(5), depthRows(2))
	checkBytes(t, depthRows(2), depthRows(5))
}

func TestANRandomTables(t *testing.T) {
	rng := rand.New(rand.NewSource(390027))
	draw := func() int64 { return int64(rng.Intn(2000001)) - 1000000 }
	limits := []int64{-1000000, -999999, -1, 0, 1, 999999, 1000000}
	for trial := 0; trial < 384; trial++ {
		left := make([]Row, 9+rng.Intn(15))
		right := make([]Row, 9+rng.Intn(15))
		center := int64(rng.Intn(1800001)) - 900000
		for side, rows := range [][]Row{left, right} {
			for i := range rows {
				v := draw()
				switch trial % 8 {
				case 0:
					v = center
				case 1:
					v = center + int64(rng.Intn(13)-6)
				case 2:
					v = limits[rng.Intn(len(limits))]
				case 3:
					// All depths are distinct even across the two tables.
					v = 900000 - int64(2*i+side)*35000
				case 4:
					if side == 1 {
						v = center + int64(rng.Intn(16))
					}
				case 5:
					v = int64(1-2*side) * 1000000
				case 6:
					if i > 0 && rng.Intn(2) == 0 {
						rows[i] = rows[rng.Intn(i)]
						continue
					}
				}
				rows[i] = Row{draw(), draw(), v, draw()}
			}
		}
		switch trial % 13 {
		case 0:
			right = left
		case 1:
			right = append([]Row(nil), left...)
		case 2:
			right = nil
		case 3:
			left = left[:0]
		case 4:
			left = left[:rng.Intn(8)]
			right = right[:rng.Intn(8)]
		}
		checkBytes(t, left, right)
		checkBytes(t, right, left)
	}
}

func TestANMaximumAndMixed(t *testing.T) {
	const n = 16384
	left, right := make([]Row, n), make([]Row, n)
	for i := range left {
		left[i][2] = 1000000
		right[i][2] = -1000000
	}
	// Each of 2^28 pairs contributes six million bytes.
	want := new(big.Int).Lsh(big.NewInt(6000000), 28)
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("maximum got %v, want %v", got, want)
	}
	zero := Solve(right, left)
	if zero == nil || zero.Sign() != 0 {
		t.Fatalf("reversed maximum got %v", zero)
	}
	// Two broad tables now have equal populations at both limits. Only
	// the high-to-low quarter contributes, including in a self join.
	for i := 0; i < n; i += 2 {
		left[i][2] = -1000000
		right[i][2] = 1000000
	}
	want.Rsh(want, 2)
	for _, targets := range [][]Row{right, left} {
		got = Solve(left, targets)
		if got == nil || got.Cmp(want) != 0 {
			t.Fatalf("mixed extrema got %v, want %v", got, want)
		}
	}
}
