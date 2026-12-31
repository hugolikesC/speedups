package expert

import (
	"math/big"
	"math/rand"
	"testing"
)

// Add each of the three document sizes separately for every physical pair.
func directBundles(left, right []Row) *big.Int {
	total := new(big.Int)
	var size big.Int
	for _, first := range left {
		for _, second := range right {
			if first[1] == second[0] {
				total.Add(total, size.SetInt64(first[2]))
				total.Add(total, size.SetInt64(first[3]))
				total.Add(total, size.SetInt64(second[3]))
			}
		}
	}
	return total
}

func checkBundles(t *testing.T, left, right []Row) {
	t.Helper()
	a, b := append([]Row(nil), left...), append([]Row(nil), right...)
	want := directBundles(left, right)
	got := Solve(left, right)
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("left %v right %v got %v want %v", a, b, got, want)
	}
	for i := range a {
		if a[i] != left[i] {
			t.Fatalf("left row %d changed", i)
		}
	}
	for i := range b {
		if b[i] != right[i] {
			t.Fatalf("right row %d changed", i)
		}
	}
}

func TestBundlePairs(t *testing.T) {
	rng := rand.New(rand.NewSource(324857))
	limits := [...]int64{-1000000, -999999, -7, 0, 1, 37, 1000000}
	for trial := 0; trial < 320; trial++ {
		left := make([]Row, rng.Intn(21))
		right := make([]Row, rng.Intn(21))
		for side, rows := range [][]Row{left, right} {
			key := 1 - side
			for i := range rows {
				for f := range rows[i] {
					rows[i][f] = int64(rng.Intn(2000001) - 1000000)
				}
				switch trial % 8 {
				case 0:
					rows[i][key] = -1000000
				case 1:
					rows[i][key] = int64(len(rows) - i - 12)
				case 2:
					rows[i][key] = int64((1 - 2*side) * (i + 1))
				case 3:
					rows[i][key] = limits[rng.Intn(len(limits))]
				case 4:
					rows[i][key] = int64(2*rng.Intn(5) - 4)
				case 5:
					for f := range rows[i] {
						rows[i][f] = limits[rng.Intn(len(limits))]
					}
				case 6:
					rows[i][key] = int64(i % 3)
					if i%2 == 1 {
						rows[i] = rows[i-1]
					}
				case 7:
					rows[i][0] = int64(rng.Intn(5) - 2)
					rows[i][1] = int64(rng.Intn(5) - 2)
				}
			}
		}
		if trial%8 == 7 {
			right = append([]Row(nil), left...)
			checkBundles(t, left, left)
		}
		checkBundles(t, left, right)
	}
}

func TestBundleRangeEdges(t *testing.T) {
	// Width 74 fits two slots per indexed row. Width 75 needs the map.
	indexed, probes := make([]Row, 37), make([]Row, 53)
	for i := range indexed {
		key := int64(2*i - 101)
		indexed[i] = Row{key, key, -1000000, -11}
	}
	for i := range probes {
		key := int64((3*i)%78 - 103)
		probes[i] = Row{key, key, 81000, 31}
	}
	for _, last := range []int64{-28, -27} {
		indexed[36][0], indexed[36][1] = last, last
		probes[0][0], probes[0][1] = last, last
		checkBundles(t, indexed, probes)
		checkBundles(t, probes, indexed)
	}
}

func TestBundleEmptyAndIndependent(t *testing.T) {
	link := []Row{{8, 7, -1, 12}}
	checkBundles(t, nil, link)
	checkBundles(t, link, nil)
	checkBundles(t, link, link)
	a, b := Solve(nil, nil), Solve(link, link)
	if a == nil || b == nil || a.Sign() != 0 || b.Sign() != 0 {
		t.Fatal("missing zero result")
	}
	a.SetInt64(1)
	if b.Sign() != 0 {
		t.Fatal("zero results shared storage")
	}
}

func TestBundleMaximumMultiplicity(t *testing.T) {
	const count = 16384
	left, right := make([]Row, count), make([]Row, count)
	for _, size := range []int64{-1000000, 1000000} {
		for i := range left {
			left[i] = Row{9, -47, size, size}
			right[i] = Row{-47, 7, -size, size}
		}
		// One common key. Every pair contributes exactly three sizes.
		for _, m := range []int{count, count - 1} {
			want := new(big.Int).Mul(big.NewInt(int64(m)), big.NewInt(count))
			want.Mul(want, big.NewInt(3*size))
			if got := Solve(left[:m], right); got == nil || got.Cmp(want) != 0 {
				t.Fatalf("rows %d by %d got %v want %v", m, count, got, want)
			}
		}
	}
}
