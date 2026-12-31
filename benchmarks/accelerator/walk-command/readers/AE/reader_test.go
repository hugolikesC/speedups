package parser

import (
	"bytes"
	"encoding/json"
	"slices"
	"strconv"
	"strings"
	"testing"
)

func accept(t *testing.T, data []byte, wantNext []int, wantCosts []int64, wantQueries [][2]int64) {
	t.Helper()
	original := bytes.Clone(data)
	next, costs, queries, ok := Read(data)
	if !ok || next == nil || costs == nil || queries == nil ||
		!slices.Equal(next, wantNext) || !slices.Equal(costs, wantCosts) || !slices.Equal(queries, wantQueries) {
		t.Fatalf("unexpected decoding of %.100q", original)
	}
	if !bytes.Equal(data, original) {
		t.Fatal("valid input changed")
	}
}

func reject(t *testing.T, data []byte) {
	t.Helper()
	original := bytes.Clone(data)
	next, costs, queries, ok := Read(data)
	if ok || next != nil || costs != nil || queries != nil {
		t.Fatalf("expected failure without partial results for %.100q", original)
	}
	if !bytes.Equal(data, original) {
		t.Fatal("invalid input changed")
	}
}

func TestKnownInputs(t *testing.T) {
	accept(t, []byte("[[0],[0],[]]"), []int{0}, []int64{0}, [][2]int64{})
	accept(t, []byte("[[-0],[-0],[[-0,-0]]]"), []int{0}, []int64{0}, [][2]int64{{0, 0}})
	accept(t, []byte("[[1,0],[10,-2],[[0,8],[1,0]]]"),
		[]int{1, 0}, []int64{10, -2}, [][2]int64{{0, 8}, {1, 0}})
	spaced := " \r\n[\t[ -0 , 2 , 1 ]\r, [ -1000000, -0, 1000000 ]\n,\t" +
		"[ [ -0 , 1000000000000000 ] , [ 2, 0 ] ,\n[ 2 , -0 ] ] ]\r\n"
	accept(t, []byte(spaced), []int{0, 2, 1}, []int64{-1000000, 0, 1000000},
		[][2]int64{{0, 1000000000000000}, {2, 0}, {2, 0}})
}

func TestSerializedWorkflows(t *testing.T) {
	for k := 0; k < 640; k++ {
		n, m := 1+(17*k)%37, (11*k)%31
		next := make([]int, n)
		costs := make([]int64, n)
		qs := make([][2]int64, m)
		for i := range next {
			next[i] = (k + 13*i*i + 3*i) % n
			costs[i] = int64((k*7019+i*100003)%2000001) - 1000000
		}
		for i := range qs {
			ticks := (int64(k)*1734160203711 + int64(i)*7912337) % 1000000000000001
			if i%4 == 0 {
				ticks = int64(i)
			}
			qs[i] = [2]int64{int64((k + 7*i) % n), ticks}
		}
		encoded, err := json.Marshal([]any{next, costs, qs})
		if err != nil {
			t.Fatal(err)
		}
		if k%3 == 0 {
			encoded = bytes.ReplaceAll(encoded, []byte{','}, []byte("\r ,\t\n"))
		}
		accept(t, encoded, next, costs, qs)
	}
}

func TestMalformedStructure(t *testing.T) {
	for _, text := range []string{
		"", "[]", "{}", "[[0],[0]]", "[[],[],[]]", "[[0],[],[]]",
		"[[0],[0,0],[]]", "[[0,1],[0],[]]", "[[0],[0],[],[]]",
		"[[0],[0],null]", "[[0],[0],{}]", "[[0],[0],[0,0]]",
		"[0,[0],[]]", "[[[0]],[0],[]]", "[[0],[[0]],[]]",
		"[[0],[0],[[]]]", "[[0],[0],[[0]]]", "[[0],[0],[[0,0,1]]]",
		"[[0],[0],[[[0,0]]]]", "[[0],[0],[[0,[0]]]]", "[[0],[0],[[0,0],[]]]",
		"[[0,],[0],[]]", "[[0],[0,],[]]", "[[0],[0],[],]",
		"[[0],[0],[[0,0],]]", "[[0],[0],[[0,0],[0,0],]]",
		"[[0],[0],[[0,0,]]]", "[[0],[0],[[0,0][0,1]]]",
		"[[0],[0],[,[0,0]]]", "[[0],[0],[[0,0],,[0,1]]]",
		"[[0],[0],[[0 0]]]", "[[0][0],[]]", "[[0],[0][]]",
		"[[0;0],[0,0],[]]", "[[0],[0],[[0:0]]]", "[[0],[0],[]]]",
		"[[1],[0],[]]", "[[-1],[0],[]]", "[[0,2],[0,0],[]]",
		"[[0],[1000001],[]]", "[[0],[-1000001],[]]",
		"[[0],[0],[[-1,0]]]", "[[0],[0],[[1,0]]]", "[[0],[0],[[0,-1]]]",
		"[[0],[0],[[0,1000000000000001]]]", "[[0],[0],[[0,0],[1,0]]]",
		"[[0],[0],[]] 0", "[[0],[0],[]][[0],[0],[]]", "[[0],/*cost*/[0],[]]",
		"//header\n[[0],[0],[]]", "[[0],[0],[]]//suffix", "\xef\xbb\xbf[[0],[0],[]]",
	} {
		reject(t, []byte(text))
	}
	valid := []byte("[[0,1],[-1000000,1000000],[[-0,1000000000000000],[1,0]]]")
	for end := 0; end < len(valid); end++ {
		reject(t, valid[:end:end])
	}
}

func TestBadNumbersAndWhitespace(t *testing.T) {
	for _, token := range []string{
		"", "-", "+0", "- 0", "-\t1", "--0", "00", "01", "-00", "-01",
		"0 0", "0.", "0.0", ".0", "0e0", "0E+2", "-1e1", "0x0", "0_0",
		"null", "false", "\"0\"", "NaN", "Infinity", "\xff", "٠",
		"18446744073709551616", "-9223372036854775808",
		strings.Repeat("9", 250000), "-" + strings.Repeat("0", 250000),
	} {
		reject(t, []byte("[["+token+",0],[0,0],[]]"))
		reject(t, []byte("[[0],["+token+"],[]]"))
		reject(t, []byte("[[0],[0],[["+token+",0]]]"))
		reject(t, []byte("[[0],[0],[[0,0],[0,"+token+"]]]"))
	}
	for _, bad := range []string{"\v", "\f", "\x00", "\u00a0", "\u2028", "\xff"} {
		reject(t, []byte(bad+"[[0],[0],[]]"))
		reject(t, []byte("[[0],["+bad+"0],[]]"))
		reject(t, []byte("[[0],[0"+bad+"],[]]"))
		reject(t, []byte("[[0],[0],[]]"+bad))
	}
	reject(t, []byte("[[0],[0],[[0,0],"+strings.Repeat("[", 300000)+"]]"))
	reject(t, []byte("[["+strings.Repeat(",", 300000)+"],[0],[]]"))
}

func largeInput(n, m int) []byte {
	var data bytes.Buffer
	data.Grow(4*n + 6*m + 64)
	last := strconv.Itoa(n - 1)
	data.WriteString("[[")
	data.WriteString(strings.Repeat("0,", n-1))
	data.WriteString(last)
	data.WriteString("],[")
	data.WriteString(strings.Repeat("0,", n-1))
	data.WriteString("-1000000],[")
	if m > 0 {
		data.WriteString(strings.Repeat("[0,0],", m-1))
		data.WriteString("[" + last + ",1000000000000000]")
	}
	data.WriteString("]]")
	return data.Bytes()
}

func TestArraySizes(t *testing.T) {
	for _, n := range []int{199999, 200000} {
		data := largeInput(n, n)
		before := bytes.Clone(data)
		next, cost, qs, ok := Read(data)
		if !ok || len(next) != n || len(cost) != n || len(qs) != n || !bytes.Equal(data, before) {
			t.Fatalf("failed batch with %d entries", n)
		}
		for i := 0; i < n-1; i++ {
			if next[i] != 0 || cost[i] != 0 || qs[i] != [2]int64{} {
				t.Fatalf("bad entry %d", i)
			}
		}
		if next[n-1] != n-1 || cost[n-1] != -1000000 || qs[n-1] != [2]int64{int64(n - 1), 1000000000000000} {
			t.Fatal("wrong final entry")
		}
	}
	reject(t, largeInput(200001, 0))
	reject(t, largeInput(1, 200001))
}

func TestDocumentSizes(t *testing.T) {
	const limit = 16 << 20
	data := bytes.Repeat([]byte{' '}, limit+1)
	copy(data[limit/2:], "[[0],[0],[]]")
	for _, n := range []int{limit - 1, limit} {
		accept(t, data[:n:n], []int{0}, []int64{0}, [][2]int64{})
	}
	reject(t, data)
}

func TestOnlyJSONWhitespace(t *testing.T) {
	for v := 0; v < 256; v++ {
		data := []byte("[[0] ,[0],[]]")
		data[4] = byte(v)
		switch byte(v) {
		case ' ', '\n', '\t', '\r':
			accept(t, data, []int{0}, []int64{0}, [][2]int64{})
		default:
			reject(t, data)
		}
	}
}

func TestResultsRemainIndependent(t *testing.T) {
	data := []byte("[[0,0],[0,0],[[0,0],[0,0]]]")
	next, costs, qs, ok := Read(data)
	if !ok || len(next) != 2 || len(costs) != 2 || len(qs) != 2 {
		t.Fatal("minimal two-entry arrays failed")
	}
	a, b, c, ok := Read(data)
	if !ok || len(a) != 2 || len(b) != 2 || len(c) != 2 {
		t.Fatal("second read failed")
	}
	a[0], b[0], c[0][0] = 1, -42, 1
	if next[0] != 0 || costs[0] != 0 || qs[0][0] != 0 {
		t.Fatal("results shared writable storage across calls")
	}
	if string(data) != "[[0,0],[0,0],[[0,0],[0,0]]]" {
		t.Fatal("output mutation changed input")
	}
}
