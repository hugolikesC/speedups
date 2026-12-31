package expert

import (
	"maps"
	"math/big"
	"testing"
)

type recordLayout struct {
	header, row, score int64
}

// Enumerate windows first, then the nonempty gaps strictly inside each one.
func smallRecords(n int64, layout recordLayout) int64 {
	var total int64
	for start := int64(0); start < n; start++ {
		for end := start + 2; end < n; end++ {
			for first := start + 1; first < end; first++ {
				for last := first; last < end; last++ {
					missing := last - first + 1
					visible := end - start + 1 - missing
					total += layout.header + missing*(layout.row+visible*layout.score)
				}
			}
		}
	}
	return total
}

// Group by window and gap lengths instead of counting marked frames.
// The summand has degree four in n, width and gap together. The two
// summations give a polynomial of degree at most six for n >= 3.
func lengthControl(n int64, layout recordLayout) *big.Int {
	var differences [7]int64
	for i := range differences {
		frames := int64(i + 3)
		for width := int64(3); width <= frames; width++ {
			windows := frames - width + 1
			for gap := int64(1); gap <= width-2; gap++ {
				places := width - gap - 1
				bytes := layout.header + gap*(layout.row+(width-gap)*layout.score)
				differences[i] += windows * places * bytes
			}
		}
	}
	result := new(big.Int)
	for order := range differences {
		coefficient := big.NewInt(differences[0])
		basis := new(big.Int).Binomial(n-3, int64(order))
		result.Add(result, new(big.Int).Mul(coefficient, basis))
		for j := 1; j < len(differences)-order; j++ {
			differences[j-1] = differences[j] - differences[j-1]
		}
	}
	return result
}

func expectRecords(t *testing.T, n int64, layout recordLayout, want *big.Int) {
	t.Helper()
	params := map[string]int64{
		"n": n, "header_bytes": layout.header,
		"row_bytes": layout.row, "score_bytes": layout.score,
	}
	before := maps.Clone(params)
	got := Solve(params)
	if !maps.Equal(before, params) {
		t.Fatal("input map changed")
	}
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("layout %v, frames %d, got %v want %v", layout, n, got, want)
	}
	other := Solve(params)
	got.SetInt64(-1)
	if other == nil || other.Cmp(want) != 0 || !maps.Equal(before, params) {
		t.Fatal("repeated call shared an answer or changed its input")
	}
}

func TestSmallRecords(t *testing.T) {
	// Four frames have five headers, six rows and fourteen scores.
	for n, bytes := range []int64{0, 0, 0, 34, 182, 584} {
		expectRecords(t, int64(n), recordLayout{24, 8, 1}, big.NewInt(bytes))
	}
	for _, layout := range []recordLayout{{24, 8, 1}, {32, 16, 4}, {48, 12, 2}, {64, 24, 8}} {
		for n := int64(0); n <= 16; n++ {
			expectRecords(t, n, layout, big.NewInt(smallRecords(n, layout)))
		}
	}
}

func TestLargeRecords(t *testing.T) {
	for _, n := range []int64{
		2699, 2700, 2701, 999_999_999, 1_000_000_000, 1_000_000_001,
		999_999_999_937, 999_999_999_999, 1_000_000_000_000,
	} {
		for _, layout := range []recordLayout{{64, 24, 8}, {48, 8, 4}, {24, 16, 1}} {
			expectRecords(t, n, layout, lengthControl(n, layout))
		}
	}
}
