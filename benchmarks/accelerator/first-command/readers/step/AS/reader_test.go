package parser

import (
	"bytes"
	"encoding/json"
	"math/rand"
	"slices"
	"strings"
	"testing"
)

func valid(t *testing.T, data []byte, wantState []int64, wantSchedule [][][]int64, wantTicks int64) {
	t.Helper()
	before := bytes.Clone(data)
	state, schedule, ticks, ok := Read(data)
	if !bytes.Equal(data, before) {
		t.Fatal("modified valid input")
	}
	if !ok || ticks != wantTicks || !slices.Equal(state, wantState) || len(schedule) != len(wantSchedule) {
		t.Fatalf("unexpected result for %d bytes beginning %q", len(data), data[:min(80, len(data))])
	}
	for i, a := range schedule {
		if len(a) != len(wantSchedule[i]) {
			t.Fatalf("matrix %d has %d rows", i, len(a))
		}
		for j, row := range a {
			if !slices.Equal(row, wantSchedule[i][j]) {
				t.Fatalf("matrix %d row %d got %v want %v", i, j, row, wantSchedule[i][j])
			}
		}
	}
}

func invalid(t *testing.T, data []byte) {
	t.Helper()
	before := bytes.Clone(data)
	state, schedule, ticks, ok := Read(data)
	if !bytes.Equal(data, before) {
		t.Fatal("modified malformed input")
	}
	if ok || state != nil || schedule != nil || ticks != 0 {
		t.Fatalf("expected complete rejection of %d bytes beginning %q", len(data), data[:min(80, len(data))])
	}
}

func encode(t *testing.T, state []int64, schedule [][][]int64, ticks int64, indented bool) []byte {
	t.Helper()
	fields := [3]any{state, schedule, ticks}
	var err error
	var data []byte
	if indented {
		data, err = json.MarshalIndent(fields, "", "\t")
	} else {
		data, err = json.Marshal(fields)
	}
	if err != nil {
		t.Fatal(err)
	}
	return data
}

func matrices(d, m int) [][][]int64 {
	out := make([][][]int64, m)
	for i := range out {
		out[i] = make([][]int64, d)
		for j := range out[i] {
			out[i][j] = make([]int64, d+1)
		}
	}
	return out
}

func TestKnown(t *testing.T) {
	valid(t, []byte("[[0],[[[0,0]]],0]"), []int64{0}, [][][]int64{{{0, 0}}}, 0)
	valid(t, []byte("[[-0],[[[-0,-0]]],-0]"), []int64{0}, [][][]int64{{{0, 0}}}, 0)
	valid(t, []byte("[[3,1],[[[1,0,1],[0,1,-2]]],1000]"),
		[]int64{3, 1}, [][][]int64{{{1, 0, 1}, {0, 1, -2}}}, 1000)
	valid(t, []byte(" \t[ \r[ -1000000 , 1000000 ] ,\n[ [ [1,-0,\t1000000] , [-1000000 , -1, 0 ] ] ], 1000000000000000 ]\r\n"),
		[]int64{-1000000, 1000000}, [][][]int64{{{1, 0, 1000000}, {-1000000, -1, 0}}}, 1_000_000_000_000_000)
	valid(t, []byte("[[7],[[[3,9]],[[4,2]]],1]"), []int64{7}, [][][]int64{{{3, 9}}, {{4, 2}}}, 1)
}

func TestGenerated(t *testing.T) {
	rng := rand.New(rand.NewSource(954))
	number := func() int64 {
		if rng.Intn(3) == 0 {
			return rng.Int63n(2_000_001) - 1_000_000
		}
		return int64(rng.Intn(7) - 3)
	}
	for trial := 0; trial < 672; trial++ {
		d, m := 1+rng.Intn(6), 1+rng.Intn(4)
		state := make([]int64, d)
		for i := range state {
			state[i] = number()
		}
		schedule := matrices(d, m)
		for _, matrix := range schedule {
			for _, row := range matrix {
				for i := range row {
					row[i] = number()
				}
			}
		}
		ticks := rng.Int63n(1_000_000_000_000_001)
		if trial%2 == 0 {
			ticks = int64(trial % 10)
		}
		valid(t, encode(t, state, schedule, ticks, trial%5 == 0), state, schedule, ticks)
	}
}

func TestShapes(t *testing.T) {
	for _, d := range []int{0, 1, 2, 3, 15, 16, 17} {
		for _, m := range []int{0, 1, 2, 15, 16, 17} {
			state := make([]int64, d)
			schedule := matrices(d, m)
			if d < 1 || d > 16 || m < 1 || m > 16 {
				invalid(t, encode(t, state, schedule, 0, false))
				continue
			}
			// Minimal byte lengths hit both sides of the matrix count shortcut.
			valid(t, encode(t, state, schedule, 0, false), state, schedule, 0)
			for k, matrix := range schedule {
				for i, row := range matrix {
					for j := range row {
						if (i+j+k)%2 == 0 {
							row[j] = 1_000_000
						} else {
							row[j] = -1_000_000
						}
					}
				}
			}
			valid(t, encode(t, state, schedule, 999_999_999_999_999, false), state, schedule, 999_999_999_999_999)
		}
	}
	state := make([]int64, 16)
	for _, offset := range []int{-1, 1} {
		a := matrices(16, 16)
		a[15][15] = make([]int64, 17+offset)
		invalid(t, encode(t, state, a, 1, false))
	}
	// The total number of opens is right, but the matrix shapes differ.
	a := matrices(16, 16)
	a[1] = append(a[1], a[0][15])
	a[0] = a[0][:15]
	invalid(t, encode(t, state, a, 8, true))
}

func TestBadTokens(t *testing.T) {
	for _, v := range []string{
		"", "-", "+", "--1", "-+1", "- 1", "-\t0", "+0", "+1", "00", "01", "-00", "-01",
		"0.", "0.0", ".1", "1e2", "0E+3", "1E-3", "0x01", "1_0", "1 0", "true", "null", "{}", "[0]",
		"\"0\"", "0/*x*/", "0\v", "\f1", "\u00a00", "\x001", "１", "−1",
		"10000000000000000", "9223372036854775808", "-9223372036854775809",
		strings.Repeat("9", 100000), "-" + strings.Repeat("0", 90000),
	} {
		invalid(t, []byte("[["+v+"],[[[0,0]]],0]"))
		invalid(t, []byte("[[0],[[["+v+",0]]],0]"))
		invalid(t, []byte("[[0],[[[0,"+v+"]]],0]"))
		invalid(t, []byte("[[0],[[[0,0]]],"+v+"]"))
	}
	for _, v := range []string{"-1000001", "1000001"} {
		invalid(t, []byte("[["+v+"],[[[0,0]]],1]"))
		invalid(t, []byte("[[0],[[[0,"+v+"]]],1]"))
	}
	invalid(t, []byte("[[0],[[[0,0]]],-1]"))
	invalid(t, []byte("[[0],[[[0,0]]],1000000000000001]"))
}

func TestBadStructure(t *testing.T) {
	invalid(t, nil)
	for _, s := range []string{
		"[]", "null", "[[],[],0]", "[[0],[],1234567890]", "[[0],null,1000000]",
		"[0,[[[0,0]]],1000]", "[[[0]],[[[0,0]]],0]", "[[0],[[0,0]],1000]",
		"[[0],[[[[0,0]]]],1]", "[[0],[[[0]]],1000]", "[[0],[[[0,1,2]]],3]",
		"[[0],[[[0,1],[2,3]]],4]", "[[0],[[[0,1]]],[]]", "[[0],[[[0,1]]],0,1]",
		"[[0,],[[[1,2]]],1]", "[[0],[[[1,2,]]],1]", "[[0],[[[1,2],]],1]",
		"[[0],[[[1,2]],],1]", "[[0],[[[1,2]]],1,]", "[[0] [[[1,2]]],1]",
		"[[0],[[[1 2]]],12]", "[[0],[[[1,2]]] 12]", "[[0],[[[1,2]][[3,4]]],1]",
		"[[0],[[[1,,2]]],1]", "[[0],[[[1,2]]],1]0", "[[0],[[[1,2]]],1][]",
		"[[0],[[[1,2]]],1]\x00", "[[0],[[[1,2]]],1]//comment", "\xef\xbb\xbf[[0],[[[1,2]]],1]",
	} {
		invalid(t, []byte(s))
	}
	data := []byte("[[-400,2],[[[1,2,3],[-1,0,9]],[[4,5,6],[7,8,9]]],123456]")
	for i := 0; i < len(data); i++ {
		invalid(t, data[:i])
	}
	invalid(t, bytes.Repeat([]byte{'['}, 128<<10))
}

func TestWhitespace(t *testing.T) {
	data := []byte("[[0],?[[[0,0]]],0]")
	for i := 0; i < 256; i++ {
		data[5] = byte(i)
		switch byte(i) {
		case ' ', '\n', '\r', '\t':
			valid(t, data, []int64{0}, [][][]int64{{{0, 0}}}, 0)
		default:
			invalid(t, data)
		}
	}
}

func TestSizeLimit(t *testing.T) {
	const limit = 128 << 10
	data := bytes.Repeat([]byte{' '}, limit+1)
	copy(data, "[[0],[[[1,2]]],5]")
	for _, k := range []int{limit - 1, limit} {
		valid(t, data[:k], []int64{0}, [][][]int64{{{1, 2}}}, 5)
	}
	invalid(t, data)
}

func TestStorageIsolation(t *testing.T) {
	for _, shape := range [][2]int{{1, 1}, {1, 2}, {2, 1}, {2, 3}, {16, 16}} {
		d, m := shape[0], shape[1]
		b := encode(t, make([]int64, d), matrices(d, m), 0, false)
		state, schedule, _, ok := Read(b)
		if !ok || len(state) != cap(state) || len(schedule) != cap(schedule) {
			t.Fatal("unexpected outer storage")
		}
		state[0] = 22
		for _, matrix := range schedule {
			if len(matrix) != cap(matrix) {
				t.Fatal("a matrix can append into its neighbour")
			}
			for _, row := range matrix {
				if len(row) != cap(row) || row[0] != 0 {
					t.Fatal("a row shares writable elements")
				}
				row[0] = 77
			}
		}
		valid(t, b, make([]int64, d), matrices(d, m), 0)
	}
}
