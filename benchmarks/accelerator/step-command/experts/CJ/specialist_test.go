package expert

import (
	"math/big"
	"slices"
	"testing"
)

// checkpoint is a one-based beat. All awards use the allowed multiples of 25.
func phrase(length, checkpoint int, miss bool, awards ...int64) [][][]int64 {
	steps := make([][][]int64, length)
	for i := range steps {
		points := awards[i%len(awards)]
		switch {
		case miss && i == length-2:
			steps[i] = [][]int64{{1, 0, 0, 0}, {0, 0, 0, 0}, {0, 0, 0, 0}}
		case i+1 == checkpoint:
			steps[i] = [][]int64{{1, 1, 1, points + 1}, {0, 1, 0, 1}, {0, 0, 0, 0}}
		default:
			steps[i] = [][]int64{{1, 0, 0, points}, {0, 1, 0, 1}, {0, 1, 1, 1}}
		}
	}
	return steps
}

// Each row reads only the previous vector. The short cases run at most
// 101 beats, so the score and all partial sums stay below 25000.
func literal(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	x := [3]int64{state[0], state[1], state[2]}
	for i := int64(0); i < ticks; i++ {
		var y [3]int64
		for r, row := range schedule[i%int64(len(schedule))] {
			y[r] = row[3]
			for j, value := range x {
				y[r] += row[j] * value
			}
		}
		x = y
	}
	return []*big.Int{big.NewInt(x[0]), big.NewInt(x[1]), big.NewInt(x[2])}
}

func requireScore(t *testing.T, state []int64, schedule [][][]int64, ticks int64, want []*big.Int) {
	t.Helper()
	start := slices.Clone(state)
	original := make([][][]int64, len(schedule))
	for i, step := range schedule {
		original[i] = make([][]int64, len(step))
		for j, row := range step {
			original[i][j] = slices.Clone(row)
		}
	}

	got := Advance(state, schedule, ticks)
	if !slices.Equal(start, state) || len(got) != 3 {
		t.Fatalf("input changed or wrong result size at %d beats", ticks)
	}
	for i, step := range schedule {
		if len(step) != len(original[i]) {
			t.Fatal("step size changed")
		}
		for j, row := range step {
			if !slices.Equal(row, original[i][j]) {
				t.Fatalf("changed step %d row %d", i, j)
			}
		}
	}
	for i, v := range got {
		if v == nil || v.Cmp(want[i]) != 0 {
			t.Fatalf("state %v schedule %v beats %d field %d got %v want %v",
				state, schedule, ticks, i, v, want[i])
		}
	}
	// The two reset counters can both be zero and still need separate values.
	got[1].SetInt64(-1)
	if got[0].Cmp(want[0]) != 0 || got[2].Cmp(want[2]) != 0 {
		t.Fatal("returned counters share a mutable integer")
	}
}

func TestEveryPhraseShape(t *testing.T) {
	// Banked streaks 1, 3 and 8 with 1, 2 and 4 more hits respectively.
	starts := [][]int64{{2001, 2, 2}, {2106, 5, 9}, {8411, 12, 42}}
	for length := 6; length <= 9; length++ {
		for checkpoint := 2; checkpoint <= 3; checkpoint++ {
			for _, miss := range []bool{false, true} {
				steps := phrase(length, checkpoint, miss, 25, 100, 75, 50, 100)
				for _, start := range starts {
					for ticks := int64(0); ticks <= 101; ticks++ {
						requireScore(t, start, steps, ticks, literal(start, steps, ticks))
					}
				}
			}
		}
	}
}

func TestUnbrokenStreak(t *testing.T) {
	start := []int64{2106, 5, 9}
	steps := phrase(8, 3, false, 50)
	// Use conservation of posted plus pending points. At a complete
	// phrase boundary the final five bonuses have lengths n+1 to n+5.
	// The initial 2106 + 9 includes the first five lengths already.
	for _, n := range []int64{8, 3_000_000_000, 3_000_000_008, 4_294_967_296, 1_000_000_000_000_000} {
		total := new(big.Int).Binomial(n+6, 2)
		total.Add(total, big.NewInt(2100+50*n))
		pending := big.NewInt(5*n + 15)
		posted := new(big.Int).Sub(total, pending)
		requireScore(t, start, steps, n, []*big.Int{posted, big.NewInt(n + 5), pending})

		// Five beats earlier the checkpoint banked all bonuses.
		all := new(big.Int).Binomial(n+1, 2)
		all.Add(all, big.NewInt(2100+50*(n-5)))
		requireScore(t, start, steps, n-5, []*big.Int{all, big.NewInt(n), big.NewInt(0)})
	}
}

func TestLongMissBoundary(t *testing.T) {
	start := []int64{2106, 5, 9}
	steps := phrase(8, 2, true, 25)
	const n int64 = 1_000_000_000_000_000
	// Each complete phrase scores seven base hits and a bonus of six.
	// The first bonus of 9+6+7 adds sixteen more. Beat seven erases the
	// pending lengths 4, 5, 6 and 7 without withdrawing posted points.
	const posted = 2106 + 16 + (n/8)*181
	for _, c := range []struct {
		ticks, score, streak, pending int64
	}{
		{n - 6, posted - 125, 3, 0},
		{n - 2, posted - 25, 7, 22},
		{n - 1, posted - 25, 0, 0},
		{n, posted, 1, 1},
	} {
		requireScore(t, start, steps, c.ticks, []*big.Int{
			big.NewInt(c.score), big.NewInt(c.streak), big.NewInt(c.pending),
		})
	}
}
