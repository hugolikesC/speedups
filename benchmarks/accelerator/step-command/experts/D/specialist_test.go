package expert

import (
	"math/big"
	"slices"
	"testing"
)

// Each day supplies letters, letter pages, packets and packet contents.
func mailSchedule(days [5][4]int64) [][][]int64 {
	schedule := make([][][]int64, len(days))
	for d, a := range days {
		var pickup int64
		if d == 1 || d == 4 {
			pickup = 1
		}
		keep := 1 - pickup
		schedule[d] = [][]int64{
			{0, 0, 0, 0, 0, 0, a[0]},
			{0, 0, 0, 0, 0, 0, a[1]},
			{0, 0, keep, 0, 0, 0, a[2]},
			{0, 0, 0, keep, 0, 0, a[3]},
			{1, 0, pickup, 0, 1, 0, 0},
			{0, 1, pickup, pickup, 0, 1, 0},
		}
	}
	return schedule
}

func literalMail(cur [6]int64, schedule [][][]int64, ticks int64) [6]int64 {
	for tick := range ticks {
		var next [6]int64
		for i, row := range schedule[tick%5] {
			next[i] = row[6]
			for j, value := range cur {
				next[i] += row[j] * value
			}
		}
		cur = next
	}
	return cur
}

func checkMail(t *testing.T, ticks int64, got []*big.Int, want [6]int64) {
	t.Helper()
	if len(got) != len(want) {
		t.Fatalf("after %d days got %d fields, want six", ticks, len(got))
	}
	for i, x := range got {
		if x == nil || x.Cmp(big.NewInt(want[i])) != 0 {
			t.Fatalf("after %d days field %d was %v, want %d", ticks, i, x, want[i])
		}
	}
}

func TestMailLiteral(t *testing.T) {
	cases := []struct {
		start [6]int64
		days  [5][4]int64
	}{
		{
			[6]int64{85, 94, 13, 34, 424, 927},
			[5][4]int64{{90, 99, 14, 42}, {58, 61, 18, 57}, {63, 64, 11, 51}, {49, 63, 19, 41}, {60, 75, 10, 25}},
		},
		{
			[6]int64{56, 56, 8, 16, 250, 500},
			[5][4]int64{{95, 110, 23, 77}, {70, 85, 23, 77}, {73, 88, 23, 77}, {77, 92, 23, 77}, {87, 102, 23, 77}},
		},
	}
	for _, c := range cases {
		original := mailSchedule(c.days)
		for ticks := range int64(52) {
			state, schedule := c.start, mailSchedule(c.days)
			want := literalMail(c.start, original, ticks)
			got := Advance(state[:], schedule, ticks)
			checkMail(t, ticks, got, want)
			if state != c.start {
				t.Fatalf("state changed after %d days", ticks)
			}
			for d, day := range original {
				if len(schedule[d]) != len(day) {
					t.Fatalf("day %d changed length", d)
				}
				for i, row := range day {
					if !slices.Equal(schedule[d][i], row) {
						t.Fatalf("day %d row %d changed", d, i)
					}
				}
			}
		}
	}
}

func TestMailLastWeek(t *testing.T) {
	state := []int64{70, 73, 10, 21, 250, 500}
	schedule := mailSchedule([5][4]int64{
		{64, 64, 8, 16}, {39, 39, 8, 16}, {42, 42, 8, 16}, {46, 46, 8, 16}, {56, 56, 8, 16},
	})

	// Count actual pickups. The opening Monday sends 70 pieces and 73 pages,
	// Tuesday sends 82 and 119. Later weeks start with 56/56 and 80/112.
	// Wednesday through Friday always send 39/39, 42/42 and 70/118.
	const weeks = 200_000_000_000_000
	const priorSent = 250 + 303 + (weeks-2)*287
	const priorPages = 500 + 391 + (weeks-2)*367
	for day, want := range [6][6]int64{
		{56, 56, 8, 16, 0, 0},
		{64, 64, 16, 32, 56, 56},
		{39, 39, 8, 16, 136, 168},
		{42, 42, 16, 32, 175, 207},
		{46, 46, 24, 48, 217, 249},
		{56, 56, 8, 16, 287, 367},
	} {
		ticks := (weeks-1)*5 + int64(day)
		want[4] += priorSent
		want[5] += priorPages
		got := Advance(state, schedule, ticks)
		checkMail(t, ticks, got, want)
		// An equal letter count and page count still need independent storage.
		got[0].SetInt64(-1)
		want[0] = -1
		checkMail(t, ticks, got, want)
	}
}
