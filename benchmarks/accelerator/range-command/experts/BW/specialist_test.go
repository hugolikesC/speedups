package expert

import (
	"maps"
	"math/big"
	"testing"
)

// Count stitches directly only in small panels.
func byStitch(n, offset, drift, gap int64) int64 {
	if n > 32 {
		panic("large literal panel")
	}
	var total int64
	for row := int64(0); row < n; row++ {
		for column := -row; column <= row; column++ {
			delta := offset + row*drift + column*gap
			total += delta * delta
		}
	}
	return total
}

// Build Newton coefficients from five tiny panels without using the
// specialist's coefficients. One row is cubic so the total is quartic.
func byDifferences(n, offset, drift, gap int64) *big.Int {
	var layer [5]int64
	for j := range layer {
		layer[j] = byStitch(int64(j), offset, drift, gap)
	}
	var total, binomial, coefficient, term big.Int
	for k := 1; k < len(layer); k++ {
		for j := 0; j < len(layer)-k; j++ {
			layer[j] = layer[j+1] - layer[j]
		}
		binomial.Binomial(n, int64(k))
		coefficient.SetInt64(layer[0])
		term.Mul(&binomial, &coefficient)
		total.Add(&total, &term)
	}
	return &total
}

func expectScore(t *testing.T, n, offset, drift, gap int64, expected *big.Int) {
	t.Helper()
	params := map[string]int64{"n": n, "offset": offset, "drift": drift, "gap": gap}
	saved := maps.Clone(params)
	got := Solve(params)
	if !maps.Equal(saved, params) {
		t.Fatalf("modified parameters for %v", saved)
	}
	if got == nil || got.Cmp(expected) != 0 {
		t.Fatalf("parameters %v gave %v, want %v", saved, got, expected)
	}
	again := Solve(params)
	if again == nil || got == again || !maps.Equal(saved, params) {
		t.Fatalf("result storage or input changed for %v", saved)
	}
	got.Add(got, big.NewInt(1))
	if again.Cmp(expected) != 0 {
		t.Fatalf("results are not independent for %v", saved)
	}
}

func TestPanelTips(t *testing.T) {
	// The first mismatch is 25. The next row contains 18, 23 and 28.
	for n, score := range []int64{0, 625, 2262, 4717, 7944} {
		expectScore(t, int64(n), 25, -2, 5, big.NewInt(score))
	}
}

func TestSmallPanels(t *testing.T) {
	for n := int64(0); n <= 16; n++ {
		for _, offset := range []int64{-1200, -25, 0, 25, 1200} {
			for _, drift := range []int64{-24, -2, 0, 2, 24} {
				for _, gap := range []int64{-120, 0, 120} {
					score := byStitch(n, offset, drift, gap)
					expectScore(t, n, offset, drift, gap, big.NewInt(score))
				}
			}
		}
	}
}

func TestPanelWidthsAndLongRuns(t *testing.T) {
	for _, n := range []int64{
		4095, 4096, 4097, 65535, 65536, 65537,
		16777215, 16777216, 16777217,
		999999999937, 999999999999, 1000000000000,
	} {
		for _, values := range [][3]int64{
			{1200, -24, 120}, {-1200, -24, -120}, {0, 24, 0},
			{0, 0, 120}, {-25, 0, 0}, {0, 0, 0}, {725, 14, -35},
		} {
			offset, drift, gap := values[0], values[1], values[2]
			expected := byDifferences(n, offset, drift, gap)
			expectScore(t, n, offset, drift, gap, expected)
		}
	}
}
