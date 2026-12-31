package expert

import (
	"maps"
	"math/big"
	"testing"
)

// Only thresholds through twelve are enumerated. Every intermediate is
// below 1000 cents per pattern and there are fewer than 4000 patterns.
func literalCards(n int64, prices map[string]int64) *big.Int {
	var cents int64
	for drinks := int64(0); drinks < n; drinks++ {
		for specials := int64(0); specials <= drinks; specials++ {
			for pastries := int64(0); pastries <= 2*specials; pastries++ {
				cents += (drinks-specials)*prices["regular"] +
					specials*prices["premium"] + pastries*prices["bakery"]
			}
		}
	}
	return big.NewInt(cents)
}

// A linear expression summed over three affine unit-step ranges gives a
// polynomial of degree at most four. Its first five values determine it.
func fromSmallCards(prices map[string]int64) *big.Int {
	var row [5]*big.Int
	for i := range row {
		row[i] = literalCards(int64(i), prices)
	}
	total := new(big.Int)
	for k := range row {
		choose := new(big.Int).Binomial(prices["n"], int64(k))
		total.Add(total, choose.Mul(choose, row[0]))
		for j := 0; j+1 < len(row)-k; j++ {
			row[j] = new(big.Int).Sub(row[j+1], row[j])
		}
	}
	return total
}

func checkCardTotal(t *testing.T, params map[string]int64, want *big.Int) {
	t.Helper()
	original := maps.Clone(params)
	got := Solve(params)
	if !maps.Equal(params, original) {
		t.Fatalf("modified parameters %v into %v", original, params)
	}
	if got == nil || got.Cmp(want) != 0 {
		t.Fatalf("parameters %v got %v want %v", original, got, want)
	}
}

func TestCardTotals(t *testing.T) {
	for _, regular := range []int64{5, 6, 8, 10} {
		for extra := int64(2); extra <= 5; extra++ {
			for bakery := int64(1); bakery <= 4; bakery++ {
				params := map[string]int64{
					"regular": regular,
					"premium": regular + extra,
					"bakery":  bakery,
				}
				for n := int64(0); n <= 12; n++ {
					params["n"] = n
					checkCardTotal(t, params, literalCards(n, params))
				}
				for _, limit := range []int64{1 << 15, 1 << 28} {
					for n := limit - 1; n <= limit+1; n++ {
						params["n"] = n
						checkCardTotal(t, params, fromSmallCards(params))
					}
				}
				// Exercise both parities and all three possible positions
				// of the multiple of three near the maximum threshold.
				for n := int64(1_000_000_000_000); n > 1_000_000_000_000-6; n-- {
					params["n"] = n
					checkCardTotal(t, params, fromSmallCards(params))
				}
			}
		}
	}
}

func TestCardHandTotalsAndFreshResults(t *testing.T) {
	// With one drink the four nonempty patterns pay 5, 7, 8 and 9.
	// Two drinks add 10, 39 and 80 for zero, one or two specialties.
	params := map[string]int64{"regular": 5, "premium": 7, "bakery": 1}
	for i, cents := range []int64{0, 0, 29, 158} {
		params["n"] = int64(i)
		checkCardTotal(t, params, big.NewInt(cents))
	}
	for _, n := range []int64{0, 3, 1_000_000, 1_000_000_000_000} {
		params["n"] = n
		want := fromSmallCards(params)
		first, second := Solve(params), Solve(params)
		if first == nil || second == nil || first == second {
			t.Fatal("expected distinct integer results")
		}
		first.SetInt64(999)
		if second.Cmp(want) != 0 {
			t.Fatal("changing one answer affected another")
		}
	}
}
