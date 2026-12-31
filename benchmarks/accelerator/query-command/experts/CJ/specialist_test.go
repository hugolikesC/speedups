package expert

import (
	"math/big"
	"math/rand"
	"testing"
)

// Evaluate each folder and page pair independently in full precision.
func pairSum(folders, pages []Row) *big.Int {
	total := new(big.Int)
	one, four, twelve := big.NewInt(1), big.NewInt(4), big.NewInt(12)
	var delta, cost, incoming big.Int
	for _, folder := range folders {
		for _, page := range pages {
			delta.SetInt64(folder[1])
			delta.Sub(&delta, one)
			cost.SetInt64(page[2])
			cost.Add(&cost, incoming.SetInt64(page[3]))
			cost.Mul(&cost, four)
			cost.Add(&cost, twelve)
			delta.Mul(&delta, &cost)
			total.Add(total, &delta)
		}
	}
	return total
}

func TestPairSums(t *testing.T) {
	rng := rand.New(rand.NewSource(3907))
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
		left := rows(1 + rng.Intn(8))
		right := rows(1 + rng.Intn(7))
		switch trial % 12 {
		case 0:
			left = nil
		case 1:
			right = right[:0]
		case 2:
			for i := range left {
				left[i][0] = -17
			}
			for i := range right {
				right[i][0] = -17
			}
		case 3:
			for i := range left {
				left[i][0] = int64(-1 - i)
			}
			for i := range right {
				right[i][0] = int64(len(right) - i)
			}
		case 4:
			right = left
		case 5:
			right = append([]Row(nil), left...)
		case 6:
			left = append(left, left[0])
			right = append(right, right[0], right[0])
		case 7:
			left[0] = Row{-1000000, -1000000, 1000000, 1000000}
			right[0] = Row{1000000, 1000000, -1000000, -1000000}
		case 8:
			left = []Row{{11, -100}, {-2, 102}}
		case 9:
			right = []Row{{-1, 42, -1000000, 999997}}
		case 10:
			left = left[:1]
			right = append(right, Row{7, -99, 1000000, 1000000})
		case 11:
			left = append(left, Row{-3, 1000000, 0, 0})
			right = right[:1]
		}
		savedLeft := append([]Row(nil), left...)
		savedRight := append([]Row(nil), right...)
		want := pairSum(left, right)
		got := Solve(left, right)
		if got == nil || got.Cmp(want) != 0 {
			t.Fatalf("case %d got %v want %v", trial, got, want)
		}
		for i := range left {
			if left[i] != savedLeft[i] {
				t.Fatalf("case %d modified folder %d", trial, i)
			}
		}
		for i := range right {
			if right[i] != savedRight[i] {
				t.Fatalf("case %d modified page %d", trial, i)
			}
		}
	}
}

func TestSignedExample(t *testing.T) {
	left := []Row{{0, 4}, {0, 0}}
	right := []Row{{31, 7, -2, 3}, {27, -1, 5, -11}}
	// Two excess copies of a signed index of 16 - 12 bytes.
	if got := Solve(left, right); got == nil || got.Cmp(big.NewInt(8)) != 0 {
		t.Fatalf("got %v want 8", got)
	}
	a, b := Solve(nil, right), Solve(left, nil)
	if a == nil || b == nil || a.Sign() != 0 || b.Sign() != 0 || a == b {
		t.Fatal("empty tables require independent zero results")
	}
}

func TestWideProduct(t *testing.T) {
	// Each of 2^22 pairs contributes -1,000,001 times 8,000,012.
	folders := make([]Row, 2048)
	pages := make([]Row, 2048)
	for i := range folders {
		folders[i][1] = -1000000
		pages[i][2], pages[i][3] = 1000000, 1000000
	}
	want := new(big.Int).Lsh(big.NewInt(-8_000_020_000_012), 22)
	got := Solve(folders, pages)
	if want.IsInt64() || got == nil || got.Cmp(want) != 0 {
		t.Fatalf("wide result got %v want %v", got, want)
	}

	// With 2^11 rows per side, a per-pair magnitude of 2^41
	// reaches the signed boundary in both directions.
	for _, sign := range []int64{-1, 1} {
		for i := range folders {
			folders[i][1] = 1 + sign*524288
			pages[i][2], pages[i][3] = 524288, 524285
		}
		want.Lsh(big.NewInt(sign), 63)
		got = Solve(folders, pages)
		if got == nil || got.Cmp(want) != 0 {
			t.Fatalf("signed boundary got %v want %v", got, want)
		}
	}
}

func TestShortcutCutoffs(t *testing.T) {
	// 128 identical rows place both factors at the two guard limits.
	// Moving one field in each table crosses them independently.
	for _, sign := range []int64{-1, 1} {
		folders := make([]Row, 128)
		pages := make([]Row, 128)
		for i := range folders {
			folders[i][1] = 1 + sign*524288
			pages[i][2], pages[i][3] = sign*524288, sign*524288-3
		}
		for dc := int64(-1); dc <= 1; dc++ {
			folders[0][1] = 1 + sign*(524288+dc)
			for dw := int64(-1); dw <= 1; dw++ {
				pages[0][2] = sign * (524288 + dw)
				// Both factors have the same sign.
				want := big.NewInt((1<<26 + dc) * (1<<29 + 4*dw))
				got := Solve(folders, pages)
				if got == nil || got.Cmp(want) != 0 {
					t.Fatalf("sign %d copy step %d word step %d got %v want %v", sign, dc, dw, got, want)
				}
			}
		}
	}
}
