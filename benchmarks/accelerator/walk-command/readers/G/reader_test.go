package parser

import (
	"bytes"
	"encoding/json"
	"math/rand"
	"slices"
	"strings"
	"testing"
)

func acceptG(t *testing.T, data []byte, next []int, costs []int64, queries [][2]int64) {
	t.Helper()
	original := bytes.Clone(data)
	got, charges, requests, ok := Read(data)
	if !bytes.Equal(data, original) {
		t.Fatal("valid input changed")
	}
	if !ok || got == nil || charges == nil || requests == nil || !slices.Equal(got, next) ||
		!slices.Equal(charges, costs) || !slices.Equal(requests, queries) {
		t.Fatalf("mismatch for %d bytes beginning %q", len(data), data[:min(len(data), 100)])
	}
}

func rejectG(t *testing.T, data []byte) {
	t.Helper()
	original := bytes.Clone(data)
	next, costs, queries, ok := Read(data)
	if !bytes.Equal(data, original) {
		t.Fatal("invalid input changed")
	}
	if ok || next != nil || costs != nil || queries != nil {
		t.Fatalf("failed rejection for %d bytes beginning %q", len(data), data[:min(len(data), 100)])
	}
}

func serializeG(t *testing.T, next []int, costs []int64, pairs [][2]int64) []byte {
	t.Helper()
	input, err := json.Marshal([3]any{next, costs, pairs})
	if err != nil {
		t.Fatal(err)
	}
	return input
}

func TestKnownG(t *testing.T) {
	acceptG(t, []byte("[[0],[0],[]]"), []int{0}, []int64{0}, [][2]int64{})
	acceptG(t, []byte("[[0],[0],[[0,0]]]"), []int{0}, []int64{0}, [][2]int64{{0, 0}})
	acceptG(t, []byte("[[1,0],[10,-2],[[0,8],[1,0]]]"), []int{1, 0}, []int64{10, -2}, [][2]int64{{0, 8}, {1, 0}})
	acceptG(t, []byte(" \r\n[ [\t-0 ,2, 1 ],\r[-0,-1000000, 1000000 ] , [ [-0 , -0 ], [2,1000000000000000], [ -0 , -0 ] ] ]\t\n"),
		[]int{0, 2, 1}, []int64{0, -1000000, 1000000}, [][2]int64{{0, 0}, {2, 1000000000000000}, {0, 0}})
}

func TestGeneratedG(t *testing.T) {
	r := rand.New(rand.NewSource(32879))
	for sample := 0; sample < 640; sample++ {
		n := 1 + r.Intn(92)
		m := r.Intn(105)
		next := make([]int, n)
		costs := make([]int64, n)
		q := make([][2]int64, m)
		for i := range next {
			next[i] = r.Intn(n)
			costs[i] = int64(r.Intn(2_000_001) - 1_000_000)
		}
		for i := range q {
			q[i] = [2]int64{int64(r.Intn(n)), r.Int63n(1_000_000_000_000_001)}
		}
		data := serializeG(t, next, costs, q)
		if sample%3 == 0 {
			var indented bytes.Buffer
			if err := json.Indent(&indented, data, "", "\t"); err != nil {
				t.Fatal(err)
			}
			data = indented.Bytes()
		}
		acceptG(t, data, next, costs, q)
	}
}

func TestMalformedG(t *testing.T) {
	bad := []string{
		"", " ", "[]", "null", "{}", "[[],[],[]]", "[0,[0],[]]", "[[0],0,[]]",
		"[[0],[0],0]", "[[0],[],[]]", "[[0],[0]]", "[[0],[0],[],[]]", "[[0],[0],[],]",
		"[[0,],[0],[]]", "[[,0],[0],[]]", "[[0,,0],[0,0],[]]", "[[0],[0,],[]]",
		"[[0],[0],[,]]", "[[0],[0],[[0,0],]]", "[[0],[0],[[0,0,]]]", "[[0],[0],[[0,]]]",
		"[[0],[0],[[,0]]]", "[[0],[0],[[]]]", "[[0],[0],[[0]]]", "[[0],[0],[[0,0,0]]]",
		"[[0],[0],[0,0]]", "[[0],[0],[[[0,0]]]]", "[[[0]],[0],[]]", "[[0],[[0]],[]]",
		"[[0] [0],[]]", "[[0],[0] []]", "[[0],[0],[[0 0]]]", "[[0],[0],[[0,0][0,0]]]",
		"[[0],[0],[[0,0],0]]", "[[0,0],[1],[]]", "[[0],[1,0],[]]", "[[2,0],[0,0],[]]",
		"[[1],[0],[]]", "[[-1],[0],[]]", "[[0],[1000001],[]]", "[[0],[-1000001],[]]",
		"[[0],[0],[[1,0]]]", "[[0],[0],[[-1,0]]]", "[[0],[0],[[0,-1]]]",
		"[[0],[0],[[0,1000000000000001]]]", "[[0],[0],[[0,10000000000000000]]]",
		"[[0],[0],[]]0", "[[0],[0],[]][]", "[[0],[0],[]]\x00", "[[0],[0],[]] // end",
		"/*start*/[[0],[0],[]]", "[[0],/*cost*/[0],[]]", "[[0],[0],[]]\u00a0", "\ufeff[[0],[0],[]]",
		"[[0],[0],[[0,0]]}", "{[0],[0],[]}", "[[0];[0];[]]", "[[0],[0],[[0,0]]]]",
	}
	for _, doc := range bad {
		rejectG(t, []byte(doc))
	}
	for _, num := range []string{
		"00", "01", "-00", "-01", "+0", "+1", "--0", "- 0", "-\t0", "-", "0.0", "1.", "0E+0", "0e0",
		".0", "0x0", "false", "true", "null", "NaN", "Infinity", "[]", "{}", "\"0\"", "0 0", "０",
		"9223372036854775808", "18446744073709551616", "-18446744073709551616",
		strings.Repeat("9", 65536), "-" + strings.Repeat("0", 65536),
	} {
		rejectG(t, []byte("[["+num+"],[0],[]]"))
		rejectG(t, []byte("[[0],["+num+"],[]]"))
		rejectG(t, []byte("[[0],[0],[["+num+",0]]]"))
		rejectG(t, []byte("[[0],[0],[[0,"+num+"]]]"))
	}
	for c := byte(0); c < ' '; c++ {
		if c != '\t' && c != '\n' && c != '\r' {
			rejectG(t, []byte("[[0],"+string([]byte{c})+"[0],[]]"))
		}
	}
	whole := []byte("[ [1, -0], [-1000000,2], [ [0,1000000000000000], [1,-0] ] ]")
	for i := 0; i < len(whole); i++ {
		rejectG(t, whole[:i])
	}
}

func TestCountsG(t *testing.T) {
	const limit = 200_000
	next := make([]int, limit)
	cost := make([]int64, limit)
	q := make([][2]int64, limit)
	for i := range next {
		next[i] = limit - 1 - i
		cost[i] = int64(i*10 - 1_000_000)
		q[i] = [2]int64{int64(i), 1_000_000_000_000_000 - int64(i)}
	}
	acceptG(t, serializeG(t, next, cost, q), next, cost, q)
	over := strings.Repeat("0,", limit) + "0"
	rejectG(t, []byte("[["+over+"],["+over+"],[]]"))
	rejectG(t, []byte("[[0],[0],["+strings.Repeat("[0,0],", limit)+"[0,0]]]"))
	rejectG(t, []byte("[[200000,"+strings.Repeat("0,", limit-2)+"0],["+strings.Repeat("0,", limit-1)+"0],[]]"))
}

func TestByteLimitG(t *testing.T) {
	const limit = 16 << 20
	doc := bytes.Repeat([]byte{' '}, limit+1)
	copy(doc, "[[0],[0],[]]")
	acceptG(t, doc[:limit-1], []int{0}, []int64{0}, [][2]int64{})
	acceptG(t, doc[:limit], []int{0}, []int64{0}, [][2]int64{})
	rejectG(t, doc)
	doc[limit-1] = 0
	rejectG(t, doc[:limit])
}
