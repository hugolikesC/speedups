package parser

import (
	"bytes"
	"encoding/json"
	"math/rand"
	"slices"
	"strings"
	"testing"
)

func acceptedG(t *testing.T, data []byte, names []string, want [][][4]int64) {
	t.Helper()
	original, order := bytes.Clone(data), slices.Clone(names)
	got, ok := Read(data, names)
	if !bytes.Equal(original, data) || !slices.Equal(order, names) {
		t.Fatal("input changed")
	}
	if !ok || len(got) != len(want) {
		t.Fatalf("expected success for %d bytes starting %q", len(data), data[:min(96, len(data))])
	}
	for i, table := range got {
		if table == nil || len(table) != cap(table) || !slices.Equal(table, want[i]) {
			t.Fatalf("table %q got %d rows and capacity %d, wanted %d rows", names[i], len(table), cap(table), len(want[i]))
		}
	}
}

func rejectedG(t *testing.T, data []byte, names []string) {
	t.Helper()
	original, order := bytes.Clone(data), slices.Clone(names)
	got, ok := Read(data, names)
	if !bytes.Equal(original, data) || !slices.Equal(order, names) {
		t.Fatal("invalid input changed")
	}
	if ok || got != nil {
		t.Fatalf("expected rejection for %d bytes starting %q", len(data), data[:min(96, len(data))])
	}
}

func TestExamplesG(t *testing.T) {
	acceptedG(t, []byte(`{"b":[],"a":[[1,2,-3,0]]}`), []string{"a", "b"}, [][][4]int64{{{1, 2, -3, 0}}, {}})
	acceptedG(t, []byte(`{"a":[],"a1":[],"A":[]}`), []string{"A", "a", "a1"}, [][][4]int64{{}, {}, {}})
	acceptedG(t, []byte(`{"\u0041\u005f\u0032":[[-0,-0,0,-0]],"a":[[1000000,-1000000,-1,1]]}`),
		[]string{"a", "A_2"}, [][][4]int64{{{1000000, -1000000, -1, 1}}, {{0, 0, 0, 0}}})
	acceptedG(t, []byte(" \t{\r\n \"\\u0061b\" : [ [ 1 ,\t2, 3 , -4 ] \r, \n [5,-6,-0,8] ], \"\\u0061\" : [ ] }\n"),
		[]string{"a", "ab"}, [][][4]int64{{}, {{1, 2, 3, -4}, {5, -6, 0, 8}}})
	acceptedG(t, []byte(`{"f\u006Fo":[],"\u0066oo2":[[7,6,5,4]]}`),
		[]string{"foo2", "foo"}, [][][4]int64{{{7, 6, 5, 4}}, {}})
}

func TestRandomTablesG(t *testing.T) {
	r := rand.New(rand.NewSource(90371))
	for sample := 0; sample < 620; sample++ {
		names := []string{"a", "a1", "A", "a_B", "Columns"}
		r.Shuffle(len(names), func(i, j int) { names[i], names[j] = names[j], names[i] })
		names = names[:1+r.Intn(5)]
		fields := make(map[string][][4]int64)
		want := make([][][4]int64, len(names))
		for i, name := range names {
			rows := make([][4]int64, r.Intn(15))
			for j := range rows {
				for k := range rows[j] {
					rows[j][k] = int64(r.Intn(2_000_001) - 1_000_000)
				}
			}
			fields[name] = rows
			want[i] = rows
		}
		data, err := json.Marshal(fields)
		if err != nil {
			t.Fatal(err)
		}
		if sample%2 == 0 {
			data = bytes.ReplaceAll(data, []byte(`"a"`), []byte(`"\u0061"`))
			data = bytes.ReplaceAll(data, []byte(`"a_B"`), []byte(`"a\u005FB"`))
		}
		if sample%3 == 0 {
			var b bytes.Buffer
			if err = json.Indent(&b, data, "", "\t"); err != nil {
				t.Fatal(err)
			}
			data = b.Bytes()
		}
		acceptedG(t, data, names, want)
	}
}

func TestRejectionsG(t *testing.T) {
	one := []string{"a"}
	for _, text := range []string{
		"", " ", "\x00", "null", "[]", "{}", "{", "}", `{"":[]}`, `{"A":[]}`, `{"aa":[]}`,
		`{a:[]}`, `{'a':[]}`, `{"a"[]}`, `{"a"::[]}`, `{"a":null}`, `{"a":{}}`, `{"a":0}`,
		`{"a":"[]"}`, `{"a":[]}0`, `{"a":[]}{}`, `{"a":[],}`, `{"a":[],"b":[]}`,
		`{"a":[],"a":[]}`, `{"a":/*comment*/[]}`, `{"a":[]} // tail`, `{"a":[,]}`,
		`{"a":[[]]}`, `{"a":[0,1,2,3]}`, `{"a":[[1,2,3]]}`, `{"a":[[0,1,2,3,4]]}`,
		`{"a":[[0,1,2,3,]]}`, `{"a":[[0,1,2,3],]}`, `{"a":[[0,1,2,3][4,5,6,7]]}`,
		`{"a":[[0,1,2,3],,[4,5,6,7]]}`, `{"a":[[0,1,2,3],4]}`, `{"a":[[[0,1,2,3]]]}`,
		`{"a":[[0 1,2,3,4]]}`, `{"a":[[0,1,,3,4]]}`, `{"a":[[0,1,2,3]]]}`,
		`{"a":[[0,1,2,3]}`, `{"a":[[0,1,2,3]]`, `{"a":[[0,1,2,3]] } ]`,
		`{"\u0062":[]}`, `{"\u0061x":[]}`, `{"\u061":[]}`, `{"\u006x":[]}`, `{"\x61":[]}`,
		`{"\uD800":[]}`, `{"\uD800\uDC00":[]}`, `{"\u0161":[]}`, `{"\\u0061":[]}`,
		`{"\a":[]}`, `{"a\t":[]}`, `{"\u0000a":[]}`, `{"a\u0000":[]}`,
		"{\"a\":[]}\x00", "\xef\xbb\xbf{\"a\":[]}", "{\"\xff\":[]}", "{\"a\n\":[]}",
	} {
		rejectedG(t, []byte(text), one)
	}
	for _, text := range []string{
		`{"a":[]}`, `{"b":[]}`, `{"b":[],"a":[],}`, `{"a":[],"A":[]}`,
		`{"a":[],"\u0061":[]}`, `{"\u0061":[],"a":[]}`, `{"\u0062":[],"\u0062":[]}`,
		`{"a":[] "b":[]}`, `{"a":[],,"b":[]}`, `{"a":[],"b":[],"c":[]}`,
	} {
		rejectedG(t, []byte(text), []string{"a", "b"})
	}
	for _, bad := range []string{
		"", "00", "01", "-00", "-01", "+1", "- 1", "-\t0", "--1", "-", "1e2", "0E0", "1.0", ".1", "null",
		"true", "false", "1_000", "0x4", "1 0", "[]", "{}", "NaN", "Infinity", `"0"`, "１００", "-1000001", "1000001",
		"10000000", "-10000000", "18446744073709551616", "-9223372036854775809",
		strings.Repeat("9", 65536), "-" + strings.Repeat("0", 65536),
	} {
		for j := 0; j < 4; j++ {
			fields := []string{"100", "-200", "30", "0"}
			fields[j] = bad
			rejectedG(t, []byte(`{"a":[[`+strings.Join(fields, ",")+`]]}`), one)
		}
	}
	for c := byte(0); c < ' '; c++ {
		if c != ' ' && c != '\n' && c != '\r' && c != '\t' {
			rejectedG(t, []byte(`{"a":[[1,`+string([]byte{c})+`2,3,4]]}`), one)
		}
	}
	doc := []byte(`{"\u0061":[[-1,2,-3,4],[5,6,7,8]],"b":[]}`)
	for i := 0; i < len(doc); i++ {
		rejectedG(t, doc[:i], []string{"b", "a"})
	}
}

func TestCountsG(t *testing.T) {
	const limit = 16384
	names := []string{"e", "c", "a", "b", "d"}
	want := make([][][4]int64, len(names))
	fields := make(map[string][][4]int64)
	for j, name := range names {
		rows := make([][4]int64, limit)
		for i := range rows {
			rows[i] = [4]int64{int64(i), -1000000, 1000000, -int64(j)}
		}
		fields[name] = rows
		want[j] = rows
	}
	data, err := json.Marshal(fields)
	if err != nil {
		t.Fatal(err)
	}
	acceptedG(t, data, names, want)
	over := `{"a":[` + strings.Repeat("[0,0,0,0],", limit) + `[0,0,0,0]]}`
	rejectedG(t, []byte(over), []string{"a"})
}

func TestByteLengthG(t *testing.T) {
	const limit = 8 << 20
	data := bytes.Repeat([]byte{' '}, limit+1)
	copy(data, `{"a":[[-0,`)
	last := "1,-2,3]]}"
	copy(data[limit-len(last):], last)
	one := []string{"a"}
	want := [][][4]int64{{{0, 1, -2, 3}}}
	acceptedG(t, data[:limit], one, want)
	rejectedG(t, data, one)
	copy(data[limit-len(last)-1:], last)
	acceptedG(t, data[:limit-1], one, want)
}
