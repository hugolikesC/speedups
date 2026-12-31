package parser

import (
	"bytes"
	"encoding/json"
	"math/rand"
	"slices"
	"strconv"
	"strings"
	"testing"
)

func checkRead(t *testing.T, data []byte, next []int, cost []int64, queries [][2]int64) {
	t.Helper()
	saved := bytes.Clone(data)
	a, b, c, ok := Read(data[:len(data):len(data)])
	if !bytes.Equal(saved, data) {
		t.Fatal("valid input changed")
	}
	if !ok || a == nil || b == nil || c == nil || !slices.Equal(a, next) ||
		!slices.Equal(b, cost) || !slices.Equal(c, queries) {
		t.Fatalf("unexpected result for %d bytes starting %q, success %v and lengths %d %d %d",
			len(data), data[:min(len(data), 100)], ok, len(a), len(b), len(c))
	}
}

func rejectRead(t *testing.T, data []byte) {
	t.Helper()
	saved := bytes.Clone(data)
	a, b, c, ok := Read(data[:len(data):len(data)])
	if !bytes.Equal(saved, data) {
		t.Fatal("invalid input changed")
	}
	if ok || a != nil || b != nil || c != nil {
		t.Fatalf("expected full rejection of %d bytes starting %q", len(data), data[:min(len(data), 100)])
	}
}

func TestKnownJobs(t *testing.T) {
	checkRead(t, []byte("[[0],[0],[]]"), []int{0}, []int64{0}, [][2]int64{})
	checkRead(t, []byte("[[1,0],[10,-2],[[0,8],[1,0]]]"),
		[]int{1, 0}, []int64{10, -2}, [][2]int64{{0, 8}, {1, 0}})
	checkRead(t, []byte(" \t[\r [ -0 ]\n,\t[\r-0\n], [ [ -0 , -0 ] ] ]\r\n"),
		[]int{0}, []int64{0}, [][2]int64{{0, 0}})
	checkRead(t, []byte("[[2,-0,1],[-1000000,0,1000000],[[1,1000000000000000],[2,999999999999999],[-0,9],[1,-0],[2,999999999999999]]]"),
		[]int{2, 0, 1}, []int64{-1000000, 0, 1000000},
		[][2]int64{{1, 1000000000000000}, {2, 999999999999999}, {0, 9}, {1, 0}, {2, 999999999999999}})
}

// Build the answers first. The standard encoder supplies the input without
// any dependency on the implementation's numeric or delimiter logic.
func TestGeneratedJobs(t *testing.T) {
	r := rand.New(rand.NewSource(6303))
	for job := 0; job < 1024; job++ {
		n := 1 + r.Intn(35)
		next, cost := make([]int, n), make([]int64, n)
		for i := range next {
			next[i] = r.Intn(n)
			cost[i] = int64(r.Intn(2_000_001) - 1_000_000)
		}
		q := make([][2]int64, job%29)
		for i := range q {
			horizon := int64(1)
			for j := 0; j < (job+i)%16; j++ {
				horizon *= 10
			}
			q[i] = [2]int64{int64(r.Intn(n)), r.Int63n(horizon + 1)}
		}
		data, err := json.Marshal([3]any{next, cost, q})
		if err != nil {
			t.Fatal(err)
		}
		if job%2 != 0 {
			var out bytes.Buffer
			out.WriteString("\t\r\n")
			if err := json.Indent(&out, data, "", " \t"); err != nil {
				t.Fatal(err)
			}
			out.WriteString("\r ")
			data = out.Bytes()
		}
		checkRead(t, data, next, cost, q)
	}
}

func TestBrokenStructure(t *testing.T) {
	rejectRead(t, nil)
	for _, text := range []string{
		"", " ", "[]", "[[]]", "[[],[],[]]", "[[0],[0]]", "[[0],[0],[] ,[]]",
		"[0,[0],[]]", "[[0],0,[]]", "[[0],[0],0]", "[[0],[0],null]",
		"[[0],[],[]]", "[[0,1],[1],[]]", "[[0],[1,2],[]]", "[[0],[0],[[]]]",
		"[[[0]],[0],[]]", "[[0],[[0]],[]]", "[[0],[0],[[[0,0]]]]", "[[0],[0],[0,0]]",
		"[[0],[0],[[0]]]", "[[0],[0],[[0,0,0]]]", "[[0],[0],[[0,0],0]]",
		"[[0,],[0],[]]", "[[0],[0,],[]]", "[[0],[0],[[0,0],]]", "[[0],[0],[[0,0,]]]",
		"[[0],[0],[],]", "[[0,,0],[0,0],[]]", "[[0],[0],[[0,,0]]]", "[[0],[0],[[,0]]]",
		"[[0],[0],[[0,]]]", "[[0][0],[]]", "[[0],[0][]]", "[[0],[0],[[0 0]]]",
		"[[0],[0],[[0,1][0,2]]]", "[[0];[0],[]]", "[[0],[0],[]]]", "[[0],[0],[]]{}",
		"[[0],[0],[]]\x00", "\xef\xbb\xbf[[0],[0],[]]", "[[0],[0],[]]//x", "[[0],/*x*/[0],[]]",
		"[[0],\v[0],[]]", "[[0],[0],\f[]]", "\u00a0[[0],[0],[]]", "[[0],[0],[]]\xff",
		"[[0],[0],[[0,1]],[]]", "[[0],[0],[[0,1]],null]", "[[0],[0],[[0,1]]][[0],[0],[]]",
	} {
		rejectRead(t, []byte(text))
	}
	for _, full := range []string{
		"[[0],[0],[]]",
		"\t[ [1, -0], [-1000000, 1000000], [ [0, -0], [1,1000000000000000] ] ]",
		"[[0],[1],[[0,123456789],[0,999999999999999],[0,0]]]",
	} {
		raw := []byte(full)
		for cut := range raw {
			rejectRead(t, raw[:cut:cut])
		}
	}
}

func oneField(field int, value string) []byte {
	v := [4]string{"0", "0", "0", "0"}
	v[field] = value
	return []byte("[[" + v[0] + "],[" + v[1] + "],[[" + v[2] + "," + v[3] + "]]]")
}

func TestBrokenNumbers(t *testing.T) {
	huge := strings.Repeat("9", 65_537)
	for field := 0; field < 4; field++ {
		for _, invalid := range []string{
			"", " ", "-", "--0", "- 0", "-\r0", "+0", "+1", "00", "01", "-00", "-01",
			"0 0", "1.0", "0.", ".1", "1e0", "0E+1", "0x0", "1_0", "null", "true", "NaN", "Inf",
			"\"0\"", "０", "−0", "[0]", "9223372036854775808", "18446744073709551616",
			"-18446744073709551616", huge, "-" + huge, "0" + huge,
		} {
			rejectRead(t, oneField(field, invalid))
		}
	}
	for _, field := range []int{0, 2} {
		for _, value := range []string{"-1", "1", "200000", "1000000"} {
			rejectRead(t, oneField(field, value))
		}
	}
	for _, value := range []string{"-1000001", "1000001", "10000000", "-10000000"} {
		rejectRead(t, oneField(1, value))
	}
	for _, value := range []string{"-1", "1000000000000001", "9999999999999999", "10000000000000000"} {
		rejectRead(t, oneField(3, value))
	}
}

// Move the end of the supplied buffer across the threshold for two word
// loads. Every length has a different split between the high and low groups.
func TestTickWidths(t *testing.T) {
	const sample = "731945206841275"
	for digits := 1; digits <= len(sample); digits++ {
		spelling := sample[:digits]
		want, err := strconv.ParseInt(spelling, 10, 64)
		if err != nil {
			t.Fatal(err)
		}
		for padding := 0; padding <= 16; padding++ {
			data := append(oneField(3, spelling), strings.Repeat(" ", padding)...)
			checkRead(t, data, []int{0}, []int64{0}, [][2]int64{{0, want}})
		}
	}
}

// A single substituted byte cannot introduce another complete query.
// Ask the standard JSON validator and a plain signed decimal conversion
// whether the resulting field still denotes a permitted integer.
func TestEveryTickByte(t *testing.T) {
	for _, seed := range []string{"1000000000000000", "924158703612485"} {
		field := []byte(seed)
		for pos, original := range field {
			for octet := 0; octet < 256; octet++ {
				field[pos] = byte(octet)
				spelling := string(field)
				data := oneField(3, spelling)
				want, err := strconv.ParseInt(strings.Trim(spelling, " \t\r\n"), 10, 64)
				if err == nil && json.Valid(field) && want >= 0 && want <= 1_000_000_000_000_000 {
					checkRead(t, data, []int{0}, []int64{0}, [][2]int64{{0, want}})
				} else {
					rejectRead(t, data)
				}
			}
			field[pos] = original
		}
	}
}

// Keep the maximum-size batch compact while exercising the last valid
// successor, start, and tick value, and both signs of the cost limit.
func batchText(n, m int) []byte {
	b := make([]byte, 0, 4*n+6*m+96)
	b = append(b, "[["...)
	b = strconv.AppendInt(b, int64(n-1), 10)
	for i := 1; i < n; i++ {
		b = append(b, ",0"...)
	}
	b = append(b, "],[-1000000"...)
	for i := 1; i < n-1; i++ {
		b = append(b, ",0"...)
	}
	if n > 1 {
		b = append(b, ",1000000"...)
	}
	b = append(b, "],["...)
	if m > 0 {
		for i := 1; i < m; i++ {
			b = append(b, "[0,0],"...)
		}
		b = append(b, '[')
		b = strconv.AppendInt(b, int64(n-1), 10)
		b = append(b, ",1000000000000000]"...)
	}
	return append(b, "]]"...)
}

func TestBatchLimits(t *testing.T) {
	for _, n := range []int{199_999, 200_000} {
		next, cost, queries := make([]int, n), make([]int64, n), make([][2]int64, n)
		next[0] = n - 1
		cost[0], cost[n-1] = -1_000_000, 1_000_000
		queries[n-1] = [2]int64{int64(n - 1), 1_000_000_000_000_000}
		checkRead(t, batchText(n, n), next, cost, queries)
	}
	rejectRead(t, batchText(200_001, 0))
	rejectRead(t, batchText(1, 200_001))
	bad := batchText(200_000, 1)
	copy(bad[2:], "200000")
	rejectRead(t, bad)
	copy(bad[2:], "199999")
	start := bytes.LastIndexByte(bad, '[') + 1
	copy(bad[start:], "200000")
	rejectRead(t, bad)
}

func TestByteLimit(t *testing.T) {
	const limit = 16 << 20
	const body = "[[0],[0],[]]"
	raw := bytes.Repeat([]byte{' '}, limit+1)
	copy(raw, body)
	for _, size := range []int{limit - 1, limit} {
		a, b, q, ok := Read(raw[:size:size])
		if !ok || !slices.Equal(a, []int{0}) || !slices.Equal(b, []int64{0}) || q == nil || len(q) != 0 {
			t.Fatalf("rejected valid input of %d bytes", size)
		}
	}
	if a, b, q, ok := Read(raw); ok || a != nil || b != nil || q != nil {
		t.Fatal("accepted or returned partial data for oversized input")
	}
	if string(raw[:len(body)]) != body || bytes.Count(raw[len(body):], []byte{' '}) != len(raw)-len(body) {
		t.Fatal("input at byte limit changed")
	}
}

func TestIndependentResults(t *testing.T) {
	// Offset the first byte and reuse the same input for two reads.
	job := []byte("x[[1,0],[-3,4],[[1,123456789012345],[0,1]]]")[1:]
	a, b, c, ok := Read(job)
	x, y, z, again := Read(job)
	if !ok || !again || len(a) != 2 || len(b) != 2 || len(c) != 2 {
		t.Fatal("expected two complete reads")
	}
	clear(job)
	a[0], b[0], c[0][1] = 0, 0, 0
	if !slices.Equal(x, []int{1, 0}) || !slices.Equal(y, []int64{-3, 4}) ||
		!slices.Equal(z, [][2]int64{{1, 123456789012345}, {0, 1}}) {
		t.Fatal("outputs shared storage with another read or the original input")
	}
}
