package parser

import (
	"bytes"
	"encoding/json"
	"math/rand"
	"slices"
	"strings"
	"testing"
)

func marshalSchedule(t *testing.T, state []int64, matrices [][][]int64, ticks int64) []byte {
	t.Helper()
	raw, err := json.Marshal([]any{state, matrices, ticks})
	if err != nil {
		t.Fatal(err)
	}
	return raw
}

func acceptSchedule(t *testing.T, raw []byte, state []int64, matrices [][][]int64, ticks int64) {
	t.Helper()
	before := bytes.Clone(raw)
	x, blocks, count, ok := Read(raw)
	if !bytes.Equal(raw, before) {
		t.Fatal("changed the input")
	}
	if !ok || !slices.Equal(x, state) || count != ticks || len(blocks) != len(matrices) {
		t.Fatalf("wrong values or dimensions for %d bytes starting %q", len(raw), raw[:min(len(raw), 80)])
	}
	for i, block := range blocks {
		if len(block) != len(matrices[i]) {
			t.Fatalf("wrong row count in matrix %d", i)
		}
		for j, row := range block {
			if !slices.Equal(row, matrices[i][j]) {
				t.Fatalf("matrix %d row %d got %v, want %v", i, j, row, matrices[i][j])
			}
		}
	}
}

func rejectSchedule(t *testing.T, raw []byte) {
	t.Helper()
	before := bytes.Clone(raw)
	x, matrices, ticks, ok := Read(raw)
	if !bytes.Equal(raw, before) {
		t.Fatal("changed malformed input")
	}
	if ok || x != nil || matrices != nil || ticks != 0 {
		t.Fatalf("expected failure with empty results for %d bytes starting %q", len(raw), raw[:min(len(raw), 80)])
	}
}

func TestScheduleExamples(t *testing.T) {
	zeros := [][][]int64{{{0, 0}}}
	acceptSchedule(t, []byte("[[0],[[[0,0]]],0]"), []int64{0}, zeros, 0)
	acceptSchedule(t, []byte("[[-0],[[[-0,-0]]],-0]"), []int64{0}, zeros, 0)
	acceptSchedule(t, []byte(" \t[ [ -0 ] ,\r[ [ [ -0 , -0 ] ] ]\n, -0 ] \t"), []int64{0}, zeros, 0)
	acceptSchedule(t, []byte("[[3,1],[[[1,0,1],[0,1,-2]]],1000]"), []int64{3, 1}, [][][]int64{{{1, 0, 1}, {0, 1, -2}}}, 1000)
	acceptSchedule(t, []byte("[[-1000000,1000000],[[[1000000,-1000000,0],[-9,8,12]]],1000000000000000]"),
		[]int64{-1000000, 1000000}, [][][]int64{{{1000000, -1000000, 0}, {-9, 8, 12}}}, 1_000_000_000_000_000)
	for power := int64(1); power <= 1_000_000_000_000_000; power *= 10 {
		for _, ticks := range []int64{power - 1, power} {
			acceptSchedule(t, marshalSchedule(t, []int64{0}, zeros, ticks), []int64{0}, zeros, ticks)
		}
	}
}

func exampleSchedule(r *rand.Rand, d, m int) ([]int64, [][][]int64) {
	entry := func() int64 {
		switch r.Intn(6) {
		case 0:
			return 0
		case 1:
			return -1_000_000
		case 2:
			return 1_000_000
		case 3, 4:
			return int64(r.Intn(19) - 9)
		default:
			return int64(r.Intn(2_000_001) - 1_000_000)
		}
	}
	state := make([]int64, d)
	for i := range state {
		state[i] = entry()
	}
	matrices := make([][][]int64, m)
	for i := range matrices {
		block := make([][]int64, d)
		for j := range block {
			row := make([]int64, d+1)
			for k := range row {
				row[k] = entry()
			}
			block[j] = row
		}
		matrices[i] = block
	}
	return state, matrices
}

func TestScheduleGenerated(t *testing.T) {
	r := rand.New(rand.NewSource(31731))
	gaps := []string{"", " ", "\r", "\n", "\t", "\t\r\n "}
	for trial := 0; trial < 640; trial++ {
		state, matrices := exampleSchedule(r, 1+r.Intn(6), 1+r.Intn(6))
		ticks := r.Int63n(1_000_000_000_000_001)
		if trial%5 == 0 {
			ticks = int64(r.Intn(10))
		}
		raw := marshalSchedule(t, state, matrices, ticks)
		if trial%2 == 1 {
			// Only place whitespace between tokens, leaving each sign intact.
			spaced := []byte("\n")
			for _, b := range raw {
				switch b {
				case '[', ']', ',':
					spaced = append(spaced, gaps[r.Intn(len(gaps))]...)
					spaced = append(spaced, b)
					spaced = append(spaced, gaps[r.Intn(len(gaps))]...)
				default:
					spaced = append(spaced, b)
				}
			}
			raw = spaced
		}
		acceptSchedule(t, raw, state, matrices, ticks)
	}
}

func TestScheduleDimensions(t *testing.T) {
	r := rand.New(rand.NewSource(844))
	for d := 1; d <= 16; d++ {
		state, matrices := exampleSchedule(r, d, 17-d)
		acceptSchedule(t, marshalSchedule(t, state, matrices, 19), state, matrices, 19)
	}
	state, matrices := exampleSchedule(r, 16, 16)
	acceptSchedule(t, marshalSchedule(t, state, matrices, 0), state, matrices, 0)
	for _, dims := range [][2]int{{0, 1}, {1, 0}, {17, 1}, {1, 17}, {16, 17}, {17, 16}} {
		state, matrices := exampleSchedule(r, dims[0], dims[1])
		rejectSchedule(t, marshalSchedule(t, state, matrices, 1))
	}
	// Retain the same combined row count but move a row to the wrong matrix.
	state, matrices = exampleSchedule(r, 3, 2)
	matrices[1] = append(matrices[1], matrices[0][2])
	matrices[0] = matrices[0][:2]
	rejectSchedule(t, marshalSchedule(t, state, matrices, 1))
	state, matrices = exampleSchedule(r, 2, 3)
	matrices[1][1] = matrices[1][1][:2]
	rejectSchedule(t, marshalSchedule(t, state, matrices, 1))
	matrices[1][1] = append(matrices[1][1], 1, 2)
	rejectSchedule(t, marshalSchedule(t, state, matrices, 1))
}

func TestScheduleRejectsNumbers(t *testing.T) {
	for _, token := range []string{
		"", "00", "-00", "01", "-01", "+1", "- 0", "-", "--0", "0\t1", "1 2",
		".5", "0.", "1.0", "1e0", "-0E+0", "0x2", "1_0", "\"0\"", "null", "[]",
		"true", "false", "{}", "\xff", "０", "0\x00", "0\v", "\f0", "\u00a00",
		"9223372036854775807", "-9223372036854775808", "18446744073709551616",
		strings.Repeat("9", 100_000), "-" + strings.Repeat("0", 100_000),
	} {
		rejectSchedule(t, []byte("[["+token+"],[[[0,0]]],0]"))
		rejectSchedule(t, []byte("[[0],[[["+token+",0]]],0]"))
		rejectSchedule(t, []byte("[[0],[[[0,"+token+"]]],0]"))
		rejectSchedule(t, []byte("[[0],[[[0,0]]],"+token+"]"))
	}
	for _, token := range []string{"1000001", "-1000001", "10000000", "-10000000"} {
		rejectSchedule(t, []byte("[["+token+"],[[[0,0]]],0]"))
		rejectSchedule(t, []byte("[[0],[[[0,"+token+"]]],0]"))
	}
	for _, token := range []string{"-1", "1000000000000001", "10000000000000000"} {
		rejectSchedule(t, []byte("[[0],[[[0,0]]],"+token+"]"))
	}
}

func TestScheduleRejectsStructure(t *testing.T) {
	rejectSchedule(t, nil)
	for _, s := range []string{
		"", "[]", "[[]]", "[[],[],0]", "[[0],[],0]", "[[0],[[]],0]", "[[0],[[[]]],0]",
		"[[0],[[[0]]],0]", "[[0],[[[0,0,0]]],0]", "[[0],[[[0,0],[0,0]]],0]",
		"[[0],[[0,0]],0]", "[[0],[[[[0,0]]]],0]", "[[[0]],[[[0,0]]],0]",
		"[[0],[[[0,0]]],[0]]", "[[0],[[[0,0]]]]", "[[0],[[[0,0]]],0,0]",
		"[[0],[[[0,0]]],0,]", "[[0,],[[[0,0]]],0]", "[[0],[[[0,0,]]],0]",
		"[[0],[[[0,0],]],0]", "[[0],[[[0,0]],],0]", "[[0][[[0,0]]],0]",
		"[[0],[[[0 0]]],0]", "[[0],[[[0,0]]]0]", "[[0],[[[0,0]][[0,0]]],0]",
		"[[0],[[[0,0]],,[[0,0]]],0]", "[[0],[[[0,0]]],0]]", "[[0],[[[0,0]]],0]true",
		"[[0],[[[0,0]]],0] //end", "[[0],/*comment*/[[[0,0]]],0]", "\xef\xbb\xbf[[0],[[[0,0]]],0]",
		"[[0],[[[0,0]]],0]\x00", strings.Repeat("[", 60000) + strings.Repeat("]", 60000),
	} {
		rejectSchedule(t, []byte(s))
	}
	valid := []byte(" \n[[1,-2],[[[0,1,-1],[2,3,4]],[[1,2,3],[4,5,6]]],999999999999999]")
	for i := 0; i < len(valid); i++ {
		rejectSchedule(t, valid[:i:i])
	}
}

func TestScheduleByteLimit(t *testing.T) {
	const limit = 128 << 10
	raw := bytes.Repeat([]byte{' '}, limit+1)
	copy(raw, "[[0],[[[0,0]]],0]")
	for _, size := range []int{limit - 1, limit} {
		acceptSchedule(t, raw[:size:size], []int64{0}, [][][]int64{{{0, 0}}}, 0)
	}
	rejectSchedule(t, raw)
}

func TestScheduleGapBytes(t *testing.T) {
	for b := 0; b < 256; b++ {
		raw := []byte("[[0], [[[0,0]]],0]")
		raw[5] = byte(b)
		switch b {
		case ' ', '\n', '\r', '\t':
			acceptSchedule(t, raw, []int64{0}, [][][]int64{{{0, 0}}}, 0)
		default:
			rejectSchedule(t, raw)
		}
	}
}

func TestScheduleStorageIsolation(t *testing.T) {
	const text = "[[1],[[[2,3]],[[4,5]]],6]"
	raw := []byte(text)
	state, blocks, ticks, ok := Read(raw)
	if !ok || ticks != 6 || len(state) != 1 || len(blocks) != 2 {
		t.Fatal("missing state or matrices")
	}
	// Appending to a returned slice must leave its neighbors unchanged.
	state = append(state, -99)
	blocks[0][0] = append(blocks[0][0], -88)
	blocks[0] = append(blocks[0], []int64{-77, -66})
	if !slices.Equal(state, []int64{1, -99}) ||
		!slices.Equal(blocks[0][0], []int64{2, 3, -88}) ||
		!slices.Equal(blocks[1][0], []int64{4, 5}) {
		t.Fatal("an append overwrote a neighboring output")
	}
	state[0] = 0
	blocks[1][0][0] = 0
	if !bytes.Equal(raw, []byte(text)) {
		t.Fatal("writing the result changed the input")
	}
	acceptSchedule(t, raw, []int64{1}, [][][]int64{{{2, 3}}, {{4, 5}}}, 6)
}
