package parser

import (
	"bytes"
	"encoding/json"
	"math/rand"
	"slices"
	"strings"
	"testing"
)

func wantRead(t *testing.T, in []byte, state []int64, schedule [][][]int64, ticks int64) {
	t.Helper()
	saved := bytes.Clone(in)
	got, matrices, n, ok := Read(in)
	if !bytes.Equal(saved, in) {
		t.Fatal("modified valid input")
	}
	if !ok || !slices.Equal(got, state) || n != ticks || len(matrices) != len(schedule) {
		t.Fatalf("wrong result for %d bytes, %d values and %d matrices", len(in), len(state), len(schedule))
	}
	for i, matrix := range schedule {
		if len(matrices[i]) != len(matrix) {
			t.Fatalf("wrong row count for matrix %d", i)
		}
		for j, row := range matrix {
			if !slices.Equal(row, matrices[i][j]) {
				t.Fatalf("wrong values in matrix %d row %d", i, j)
			}
		}
	}
}

func wantReject(t *testing.T, in []byte) {
	t.Helper()
	saved := bytes.Clone(in)
	state, schedule, ticks, ok := Read(in)
	if !bytes.Equal(saved, in) {
		t.Fatal("modified invalid input")
	}
	if ok || state != nil || schedule != nil || ticks != 0 {
		t.Fatalf("invalid input did not fail cleanly, prefix %q", in[:min(len(in), 60)])
	}
}

func encodeCase(t *testing.T, state []int64, matrices [][][]int64, ticks int64, pretty bool) []byte {
	t.Helper()
	values := []any{state, matrices, ticks}
	var out []byte
	var err error
	if pretty {
		out, err = json.MarshalIndent(values, "", "\t ")
	} else {
		out, err = json.Marshal(values)
	}
	if err != nil {
		t.Fatal(err)
	}
	return out
}

func sample(r *rand.Rand, d, count int) ([]int64, [][][]int64) {
	special := [...]int64{0, 1, 9, -1, 10, -1000000, 1000000, 0}
	fill := func(n int) []int64 {
		values := make([]int64, n)
		for i := range values {
			if r.Intn(3) == 0 {
				values[i] = r.Int63n(2000001) - 1000000
			} else {
				values[i] = special[r.Intn(len(special))]
			}
		}
		return values
	}
	matrices := make([][][]int64, count)
	for m := range matrices {
		matrices[m] = make([][]int64, d)
		for j := range matrices[m] {
			matrices[m][j] = fill(d + 1)
		}
	}
	return fill(d), matrices
}

func TestKnown(t *testing.T) {
	in := []byte("[[3,1],[[[1,0,1],[0,1,-2]]],1000]")
	wantRead(t, in, []int64{3, 1}, [][][]int64{{{1, 0, 1}, {0, 1, -2}}}, 1000)
	for stop := 0; stop < len(in); stop++ {
		wantReject(t, in[:stop:stop])
	}
	wantRead(t, []byte("[[0],[[[0,0]]],0]"), []int64{0}, [][][]int64{{{0, 0}}}, 0)
	spaced := []byte(" \t\r\n[ [ -0 ] , [ [ [ -1000000 , 1000000 ] ] , [ [ -0 , 9 ] ] ] , -0 ]\n")
	wantRead(t, spaced, []int64{0}, [][][]int64{{{-1000000, 1000000}}, {{0, 9}}}, 0)
	wantRead(t, []byte("[[1000000],[[[-1000000,-0]]],1000000000000000]"),
		[]int64{1000000}, [][][]int64{{{-1000000, 0}}}, 1000000000000000)
}

func TestGenerated(t *testing.T) {
	r := rand.New(rand.NewSource(5523))
	for i := 0; i < 640; i++ {
		state, plan := sample(r, 1+i%6, 1+(i/6)%4)
		ticks := r.Int63n(1000000000000001)
		if i%7 == 0 {
			ticks = int64(i % 10)
		}
		in := encodeCase(t, state, plan, ticks, i%5 == 0)
		wantRead(t, in, state, plan, ticks)
	}
}

func TestSingleByteClasses(t *testing.T) {
	digit := []byte("[[0],[[[1,0]]],0]")
	prefix := []byte(" [[0],[[[1,0]]],0]")
	plan := [][][]int64{{{1, 0}}}
	for i := 0; i < 256; i++ {
		digit[2] = byte(i)
		if '0' <= i && i <= '9' {
			wantRead(t, digit, []int64{int64(i - '0')}, plan, 0)
		} else {
			wantReject(t, digit)
		}
		prefix[0] = byte(i)
		switch byte(i) {
		case ' ', '\r', '\n', '\t':
			wantRead(t, prefix, []int64{0}, plan, 0)
		default:
			wantReject(t, prefix)
		}
	}
}

func TestSizeLimits(t *testing.T) {
	r := rand.New(rand.NewSource(342))
	for _, dims := range [][2]int{{1, 16}, {16, 1}, {16, 16}} {
		state, plan := sample(r, dims[0], dims[1])
		in := encodeCase(t, state, plan, 7, false)
		wantRead(t, in, state, plan, 7)
		padded := append(in, bytes.Repeat([]byte{' '}, 128*1024-len(in))...)
		wantRead(t, padded, state, plan, 7)
		wantReject(t, append(padded, '\n'))
	}
	for _, dims := range [][2]int{{0, 1}, {1, 0}, {1, 17}, {17, 1}} {
		state, plan := sample(r, dims[0], dims[1])
		wantReject(t, encodeCase(t, state, plan, 0, false))
	}
	// Preserve the total number of open brackets but move a row
	// between two matrices. A bracket count alone cannot validate this.
	state, plan := sample(r, 3, 2)
	plan[1] = append(plan[1], plan[0][2])
	plan[0] = plan[0][:2]
	wantReject(t, encodeCase(t, state, plan, 1, true))
	state, plan = sample(r, 16, 1)
	plan[0][2] = plan[0][2][:16]
	wantReject(t, encodeCase(t, state, plan, 1, false))
	plan[0][2] = append(plan[0][2], 5, 6)
	wantReject(t, encodeCase(t, state, plan, 1, false))
}

func TestBadNumbers(t *testing.T) {
	for _, bad := range []string{
		"", " ", "00", "01", "-01", "-00", "-0000001", "+1", "+0", "-",
		"--9", "- 0", "-\n1", "1 2", "0\t0", "0.", ".5", "-.5", "1.0",
		"0e1", "1E+1", "1e-1", "0x10", "1_000", "null", "false", "true",
		"NaN", "Infinity", "\"4\"", "[]", "{}", "0/*x*/", "\v0", "0\f",
		"\x000", "0\xff", "１", strings.Repeat("9", 40000),
		"1000000000000000" + strings.Repeat("0", 50000), strings.Repeat("0", 7000),
	} {
		wantReject(t, []byte("[["+bad+"],[[[1,0]]],1]"))
		wantReject(t, []byte("[[0],[[[1,"+bad+"]]],1]"))
		wantReject(t, []byte("[[0],[[[1,0]]],"+bad+"]"))
	}
	for _, bad := range []string{"1000001", "-1000001", "9999999", "-9999999"} {
		wantReject(t, []byte("[["+bad+"],[[[1,0]]],1]"))
		wantReject(t, []byte("[[0],[[["+bad+",0]]],1]"))
	}
	for _, bad := range []string{"-1", "-1000000000000000", "1000000000000001",
		"9999999999999999", "10000000000000000", "18446744073709551616"} {
		wantReject(t, []byte("[[0],[[[1,0]]],"+bad+"]"))
	}
}

func TestBadStructure(t *testing.T) {
	wantReject(t, nil)
	for _, bad := range []string{
		"null", "{}", "[]", "[0,[[[1,2]]],0]", "[[0],null,0]", "[[0],[],0]",
		"[[,0],[[[1,2]]],0]", "[[0,],[[[1,2]]],0]", "[[0] [[[1,2]]],0]",
		"[[0],[[1,2]],0]", "[[0],[[[[1,2]]]],0]", "[[0],[[[1,2],]],0]",
		"[[0],[[[1,,2]]],0]", "[[0],[[[1,2,]]],0]", "[[0],[[[1,2]],],0]",
		"[[0],[[[1,2]][[3,4]]],0]", "[[0],[[[1,2]],[[3,4]]],0,1]",
		"[[0],[[[1,2]]]0]", "[[0],[[[1,2]]],0,]", "[[0],[[[1,2]]],0]0",
		"[[0],[[[1,2]]],0]//x", "[[0],[[[1,2]]],0]\v", "\ufeff[[0],[[[1,2]]],0]",
		"[[1,2],[[[1,2],[3,4,5,6]]],0]", "[[1],[[[1:2]]],0]",
		"[[0],/*comment*/[[[1,2]]],0]", "[[0],[[[1,2]]],0] []",
		"[[0]," + strings.Repeat("[", 100000),
	} {
		wantReject(t, []byte(bad))
	}
}

func TestIndependentStorage(t *testing.T) {
	in := []byte("[[3,4],[[[1,2,3],[4,5,6]],[[7,8,9],[0,1,2]]],5]")
	state, plan, _, ok := Read(in)
	if !ok {
		t.Fatal("valid input rejected")
	}
	longerState := append(state, 99)
	longerRow := append(plan[0][0], 98)
	longerMatrix := append(plan[0], []int64{97})
	if longerState[2] != 99 || longerRow[3] != 98 || longerMatrix[2][0] != 97 ||
		plan[0][0][0] != 1 || plan[0][1][0] != 4 || plan[1][0][0] != 7 {
		t.Fatal("appending one result changed another")
	}
	state[0] = 20
	plan[1][1][0] = 21
	wantRead(t, in, []int64{3, 4}, [][][]int64{{{1, 2, 3}, {4, 5, 6}}, {{7, 8, 9}, {0, 1, 2}}}, 5)
}
