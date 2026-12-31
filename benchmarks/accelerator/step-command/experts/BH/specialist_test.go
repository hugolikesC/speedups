package expert

import (
	"math/big"
	"slices"
	"testing"
)

// Reconstruct three valid shapes. The closing clip at phase zero belongs
// to the short tour which started in the preceding phase.
func bhTour(which int) ([]int64, [][][]int64) {
	var state []int64
	var clips [4][2]int64
	switch which {
	case 0:
		state = []int64{8, 13, 18, 8 * 3600, 13 * 3600, 18 * 3600, 12000, 12000}
		clips = [4][2]int64{{145, 91}, {100, 178}, {180, 125}, {74, 202}}
	case 1:
		state = []int64{12, 17, 24, 12 * 21600, 17 * 21600, 24 * 21600, 72000, 72000}
		clips = [4][2]int64{{165, 111}, {120, 198}, {200, 145}, {94, 222}}
	default:
		state = []int64{11, 14, 23, 11 * 7685, 14 * 14823, 23 * 21460, 45813, 29346}
		clips = [4][2]int64{{158, 94}, {101, 182}, {186, 144}, {90, 211}}
	}
	schedule := make([][][]int64, 4)
	for phase, clip := range clips {
		step := make([][]int64, 8)
		for row, old := range [...]int{2, 0, 1, 5, 3, 4, 6, 7} {
			step[row] = make([]int64, 9)
			step[row][old] = 1
		}
		step[4][0], step[6][0] = clip[0], clip[0]
		step[5][1], step[7][1] = clip[1], clip[1]
		schedule[phase] = step
	}
	return state, schedule
}

// Evaluate every coefficient literally, reading the old vector throughout.
func bhLiteral(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	current := make([]*big.Int, len(state))
	for i, v := range state {
		current[i] = big.NewInt(v)
	}
	for i := int64(0); i < ticks; i++ {
		next := make([]*big.Int, len(state))
		for slot, row := range schedule[i%int64(len(schedule))] {
			next[slot] = big.NewInt(row[len(state)])
			for col, old := range current {
				var term big.Int
				term.Mul(old, big.NewInt(row[col]))
				next[slot].Add(next[slot], &term)
			}
		}
		current = next
	}
	return current
}

// Count visits separately for each clip instead of replaying a tail.
// At time phase + 4*k, rack r is at station (r + phase + k) mod 3.
func bhByClip(state []int64, schedule [][][]int64, ticks int64) []*big.Int {
	out := make([]*big.Int, 8)
	for i := range out {
		source := i
		if i < 6 {
			source = i/3*3 + (i%3+3-int(ticks%3))%3
		}
		out[i] = big.NewInt(state[source])
	}
	for phase, step := range schedule {
		visits := (ticks + 3 - int64(phase)) / 4
		for gallery := 0; gallery < 2; gallery++ {
			seconds := step[6+gallery][gallery]
			for rack := 0; rack < 3; rack++ {
				first := (gallery - rack - phase + 6) % 3
				hits := (visits + 2 - int64(first)) / 3
				increment := new(big.Int).Mul(big.NewInt(hits), big.NewInt(seconds*state[rack]))
				usage := 3 + (rack+int(ticks%3))%3
				out[usage].Add(out[usage], increment)
				out[6+gallery].Add(out[6+gallery], increment)
			}
		}
	}
	return out
}

func bhCompare(t *testing.T, ticks int64, got, want []*big.Int) {
	t.Helper()
	if len(got) != 8 {
		t.Fatalf("ticks %d, wrong number of fields %d", ticks, len(got))
	}
	for i, x := range got {
		if x == nil || x.Cmp(want[i]) != 0 {
			t.Fatalf("ticks %d, slot %d, got %v, want %v", ticks, i, x, want[i])
		}
	}
}

func TestBHTourShort(t *testing.T) {
	for which := 0; which < 3; which++ {
		state, schedule := bhTour(which)
		for ticks := int64(0); ticks <= 49; ticks++ {
			want := bhLiteral(state, schedule, ticks)
			bhCompare(t, ticks, Advance(state, schedule, ticks), want)
			bhCompare(t, ticks, bhByClip(state, schedule, ticks), want)
		}
	}
}

func TestBHTourLong(t *testing.T) {
	const last int64 = 1000000000000000
	for which := 0; which < 3; which++ {
		state, schedule := bhTour(which)
		for ticks := last - 11; ticks <= last; ticks++ {
			want := bhByClip(state, schedule, ticks)
			bhCompare(t, ticks, Advance(state, schedule, ticks), want)
		}
	}
}

func TestBHTourOwnership(t *testing.T) {
	state, schedule := bhTour(2)
	original, steps := bhTour(2)
	want := bhLiteral(original, steps, 41)
	first := Advance(state, schedule, 41)
	second := Advance(state, schedule, 41)
	bhCompare(t, 41, first, want)
	first[0].Lsh(first[0], 130)
	for i := 1; i < len(first); i++ {
		if first[i].Cmp(want[i]) != 0 {
			t.Fatalf("field %d changed when the first value grew", i)
		}
		first[i].Neg(first[i])
	}
	bhCompare(t, 41, second, want)
	if !slices.Equal(state, original) {
		t.Fatal("state changed")
	}
	for i, step := range steps {
		for j, row := range step {
			if !slices.Equal(schedule[i][j], row) {
				t.Fatalf("schedule changed at step %d row %d", i, j)
			}
		}
	}
}
