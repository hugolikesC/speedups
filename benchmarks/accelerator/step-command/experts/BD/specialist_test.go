package expert

import (
	"math/big"
	"slices"
	"testing"
)

// Hand-built manifests use the two-slot delay between front and reverse.
func testManifest(period int, uniform bool) ([]int64, [][][]int64) {
	type job struct {
		sheets, proofs int64
		front, back    [4]int64
	}
	stock := []job{
		{1500, 5, [4]int64{13, 7, 9, 5}, [4]int64{4, 3, 6, 5}},
		{100, 1, [4]int64{8, 6, 5, 3}, [4]int64{2, 2, 1, 9}},
		{250, 2, [4]int64{3, 4, 2, 12}, [4]int64{1, 1, 1, 6}},
		{800, 4, [4]int64{4, 11, 8, 6}, [4]int64{2, 5, 3, 6}},
		{400, 3, [4]int64{7, 8, 11, 7}, [4]int64{3, 2, 3, 7}},
	}
	jobs := make([]job, period)
	for i := range jobs {
		jobs[i] = stock[i%len(stock)]
		if uniform {
			jobs[i] = stock[0]
		}
	}
	state := []int64{
		jobs[0].sheets + jobs[0].proofs + 12, jobs[period-1].sheets + 9,
		jobs[period-2].sheets + 3, 12345, 123450, 98760, 135795, 148140,
	}
	schedule := make([][][]int64, period)
	for phase, current := range jobs {
		incoming := jobs[(phase+1)%period]
		back := jobs[(phase+period-2)%period].back
		rows := [][]int64{
			{0, 0, 0, 0, 0, 0, 0, 0, incoming.sheets + incoming.proofs},
			{1, 0, 0, 0, 0, 0, 0, 0, -current.proofs},
			{0, 1, 0, 0, 0, 0, 0, 0, 0},
			{0, 0, 1, 1, 0, 0, 0, 0, 0},
		}
		for c, front := range current.front {
			row := []int64{front, 0, back[c], 0, 0, 0, 0, 0, int64(10*(c+1) + phase)}
			row[4+c] = 1
			rows = append(rows, row)
		}
		schedule[phase] = rows
	}
	return state, schedule
}

func checkPrintState(t *testing.T, initial []int64, schedule [][][]int64, ticks int64, want []*big.Int) {
	t.Helper()
	before := slices.Clone(initial)
	var rows [][]int64
	for _, step := range schedule {
		for _, row := range step {
			rows = append(rows, slices.Clone(row))
		}
	}
	got := Advance(initial, schedule, ticks)
	if !slices.Equal(before, initial) {
		t.Fatal("input state changed")
	}
	for phase, step := range schedule {
		for i, row := range step {
			if !slices.Equal(rows[phase*8+i], row) {
				t.Fatalf("changed phase %d row %d", phase, i)
			}
		}
	}
	if len(got) != len(want) {
		t.Fatalf("got %d fields, want %d", len(got), len(want))
	}
	for i, v := range got {
		if v == nil || v.Cmp(want[i]) != 0 {
			t.Fatalf("period %d ticks %d field %d got %v want %v", len(schedule), ticks, i, v, want[i])
		}
	}
}

func TestShortPrintRuns(t *testing.T) {
	for period := 4; period <= 9; period++ {
		state, schedule := testManifest(period, false)
		current := slices.Clone(state)
		for ticks := 0; ticks <= 4*period+3; ticks++ {
			want := make([]*big.Int, len(current))
			for i, v := range current {
				want[i] = big.NewInt(v)
			}
			checkPrintState(t, state, schedule, int64(ticks), want)

			// Literal simultaneous updates. At most 40 small production slots.
			next := make([]int64, len(state))
			for i, row := range schedule[ticks%period] {
				next[i] = row[len(current)]
				for j, old := range current {
					next[i] += row[j] * old
				}
			}
			current = next
		}
	}
}

func TestLongPrintRuns(t *testing.T) {
	state, schedule := testManifest(7, true)
	// Cyan uses 25578 microlitres per slot on average. Choose the complete
	// cycles on either side of its signed 64-bit limit, then a partial cycle.
	const limit int64 = 1<<63 - 1
	cycles := (limit - state[4] - 12*13 - 24*4) / (7 * 25578)
	for _, ticks := range []int64{7 * cycles, 7 * (cycles + 1), 1_000_000_000_000_000} {
		// The three initial surpluses contribute 12 extra front prints
		// and 3 + 9 + 12 extra reverse prints.
		want := []*big.Int{
			big.NewInt(1505), big.NewInt(1500), big.NewInt(1500),
			big.NewInt(state[3] + 1500*ticks + 24),
		}
		front, back := [4]int64{13, 7, 9, 5}, [4]int64{4, 3, 6, 5}
		r := ticks % 7
		for c, f := range front {
			// Priming adds 0 through 6 to each colour's base each cycle.
			// A partial cycle differs from its mean by r(r-7)/2.
			mean := 1505*f + 1500*back[c] + int64(10*(c+1)) + 3
			base := state[4+c] + 12*f + 24*back[c] + r*(r-7)/2
			scaled := new(big.Int).Mul(big.NewInt(ticks), big.NewInt(mean))
			want = append(want, new(big.Int).Add(scaled, big.NewInt(base)))
		}
		if want[4].IsInt64() != (ticks == 7*cycles) {
			t.Fatal("incorrect cyan boundary in test fixture")
		}
		checkPrintState(t, state, schedule, ticks, want)
	}
}
