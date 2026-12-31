package parser

import (
	"bytes"
	"encoding/json"
	"fmt"
	"slices"
	"strings"
	"testing"
)

func expect(t *testing.T, data []byte, names []string, want [][][4]int64) [][][4]int64 {
	t.Helper()
	before, labels := bytes.Clone(data), slices.Clone(names)
	got, ok := Read(data, names)
	if !bytes.Equal(data, before) || !slices.Equal(names, labels) {
		t.Fatal("input changed")
	}
	if !ok || len(got) != len(want) {
		t.Fatalf("expected valid input %.100q", data)
	}
	for i, rows := range got {
		if rows == nil || !slices.Equal(rows, want[i]) {
			t.Fatalf("incorrect rows at name %q for %.100q", names[i], data)
		}
	}
	return got
}

func reject(t *testing.T, data []byte, names []string) {
	t.Helper()
	before, labels := bytes.Clone(data), slices.Clone(names)
	got, ok := Read(data, names)
	if got != nil || ok {
		t.Fatalf("expected rejection of %.100q", data)
	}
	if !bytes.Equal(data, before) || !slices.Equal(names, labels) {
		t.Fatal("invalid input changed")
	}
}

func TestKnownTables(t *testing.T) {
	expect(t, []byte(`{"a":[]}`), []string{"a"}, [][][4]int64{{}})
	expect(t, []byte(`{"b":[],"a":[[1,2,-3,0]]}`), []string{"a", "b"},
		[][][4]int64{{{1, 2, -3, 0}}, {}})
	data := []byte(" \r\n{\t\"A\" : [ [ 1, 2 ,3 ,\n4 ] ] ,\"a0\": [],\n" +
		"\"\\u0041\\u005f0\": [ [ -0, -1000000 , 1000000, 0 ], [0,1,2,3] ] ," +
		"\"\\u0061\": [], \"\\u007A1\" : [ [ -0 , -0, -0, -0 ] ] }\t")
	expect(t, data, []string{"z1", "A_0", "a", "a0", "A"},
		[][][4]int64{{{0, 0, 0, 0}}, {{0, -1000000, 1000000, 0}, {0, 1, 2, 3}}, {}, {}, {{1, 2, 3, 4}}})
}

func TestEveryIdentifierEscape(t *testing.T) {
	for _, c := range "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_0123456789" {
		names := []string{"part" + string(c) + "9"}
		for _, pattern := range []string{`{"part\u%04x9":[]}`, `{"part\u%04X9":[]}`} {
			expect(t, []byte(fmt.Sprintf(pattern, c)), names, [][][4]int64{{}})
		}
	}
}

func TestSerializedObjects(t *testing.T) {
	all := []string{"z", "a0", "A", "a", "row_5"}
	for k := 0; k < 625; k++ {
		names := all[:1+k%len(all)]
		want := make([][][4]int64, len(names))
		fields := make(map[string][][4]int64)
		for j, name := range names {
			rows := make([][4]int64, (k+5*j)%13)
			for i := range rows {
				rows[i] = [4]int64{int64((k*12721+i*3137+j)%2000001) - 1000000,
					int64(i), -int64(j), int64(k - j)}
			}
			fields[name] = rows
			want[j] = rows
		}
		data, err := json.Marshal(fields)
		if err != nil {
			t.Fatal(err)
		}
		if k%2 == 0 {
			data = bytes.ReplaceAll(data, []byte(`"z"`), []byte(`"\u007a"`))
		}
		if k%3 == 0 {
			data = bytes.ReplaceAll(data, []byte{','}, []byte("\n ,\t"))
		}
		expect(t, data, names, want)
	}
}

func TestBoundedSlices(t *testing.T) {
	data := []byte(`{"b":[[4,3,2,1]],"c":[],"a":[[1,2,3,4]]}`)
	names := []string{"a", "b", "c"}
	want := [][][4]int64{{{1, 2, 3, 4}}, {{4, 3, 2, 1}}, {}}
	rows := expect(t, data, names, want)
	other := expect(t, data, names, want)
	rows[1] = append(rows[1], [4]int64{42})
	rows[2] = append(rows[2], [4]int64{33})
	if rows[0][0] != want[0][0] {
		t.Fatal("appending changed a neighboring table")
	}
	rows[0][0][0] = 99
	if other[0][0] != want[0][0] {
		t.Fatal("different calls share writable storage")
	}
	expect(t, data, names, want)
}

func TestStructure(t *testing.T) {
	names := []string{"a"}
	for _, s := range []string{
		"", "{}", "[]", "null", `{"a":[]}{}`, `{"a":[]}x`, `{"a":[]}}`,
		`{"a":[],}`, `{,"a":[]}`, `{"a"[]}`, `{"a"::[]}`, `{"a":[], "b":[]}`,
		`{"A":[]}`, `{"a ":[]}`, `{a:[]}`, `{"":[]}`, `{"a":null}`, `{"a":"[]"}`,
		`{"a":{}}`, `{"a":[1,2,3,4]}`, `{"a":[[]]}`, `{"a":[[1,2,3]]}`,
		`{"a":[[1,2,3,4,5]]}`, `{"a":[[[1,2,3,4]]]}`, `{"a":[[1,2,3,4],]}`,
		`{"a":[[1,2,3,4,]]}`, `{"a":[,[1,2,3,4]]}`, `{"a":[[1 2,3,4]]}`,
		`{"a":[[1;2,3,4]]}`, `{"a":[[1,2,3,4][5,6,7,8]]}`, `{"a":[[1,2,3,4],,[]]}`,
		`{"a":[[1,,2,3,4]]}`, `{"a":/*note*/[]}`, `{"a":[]}//comment`,
		`{"\u0041":[]}`, `{"\U0061":[]}`, `{"\u006":[]}`, `{"\u006G":[]}`,
		`{"\uD800":[]}`, `{"\u0061\u0000":[]}`, `{"\\u0061":[]}`, `{"a\"":[]}`,
		`{"\n":[]}`, `{"\/":[]}`, `{"\x61":[]}`, `{"\u0161":[]}`, `{"\u00g1":[]}`,
		"\xef\xbb\xbf{\"a\":[]}", "{\"a\":[]}\x00", "{\"\xff\":[]}",
	} {
		reject(t, []byte(s), names)
	}

	pair := []string{"a", "b"}
	for _, s := range []string{
		`{"a":[]}`, `{"a":[],"a":[]}`, `{"a":[],"\u0061":[]}`,
		`{"\u0061":[],"a":[]}`, `{"\u0061":[],"\u0061":[]}`,
		`{"a":[[1,2,3,4]],"\u0061":[]}`, `{"b":[],"B":[]}`,
		`{"a":[],,"b":[]}`, `{"a":[]"b":[]}`, `{"b":[],"a":[],}`,
	} {
		reject(t, []byte(s), pair)
	}
	reject(t, []byte(`{"\u005a":[],"\u005A":[]}`), []string{"Z", "z"})
	complete := []byte(`{"\u0061":[[1,-0,1000000,-1000000]],"b":[[0,1,2,3]]}`)
	for i := 0; i < len(complete); i++ {
		reject(t, complete[:i:i], pair)
	}
}

func TestNumbersAndSpaces(t *testing.T) {
	names := []string{"a"}
	for _, word := range []string{
		"", "-", "+0", "01", "00", "-01", "-00", "--2", "- 1", "-\t0", "0 1",
		"1.0", ".5", "1e0", "1E7", "0x1", "1_2", "true", "null", "NaN", `"1"`,
		"1000001", "-1000001", "10000000", "18446744073709551616", "-9223372036854775808",
		strings.Repeat("8", 200000), "-" + strings.Repeat("0", 200000),
	} {
		for pos := 0; pos < 4; pos++ {
			parts := []string{"1", "2", "3", "4"}
			parts[pos] = word
			reject(t, []byte(`{"a":[[`+strings.Join(parts, ",")+`]]}`), names)
		}
	}
	for _, bad := range []string{"\v", "\f", "\u00a0", "\x00", "\xff"} {
		reject(t, []byte(`{"a":`+bad+`[]}`), names)
		reject(t, []byte(`{"a":[[1,2,`+bad+`3,4]]}`), names)
		reject(t, []byte(`{"a":[[1,2,3,4`+bad+`]]}`), names)
	}
}

func TestTableLimits(t *testing.T) {
	names := []string{"e", "c", "d", "a", "b"}
	tables := make([][][4]int64, len(names))
	manifest := make(map[string][][4]int64)
	for i, k := range names {
		rows := make([][4]int64, 16384)
		for j := range rows {
			rows[j] = [4]int64{int64(i), int64(j), -1000000, 1000000}
		}
		tables[i] = rows
		manifest[k] = rows
	}
	encoded, err := json.Marshal(manifest)
	if err != nil {
		t.Fatal(err)
	}
	expect(t, encoded, names, tables)

	few := tables[0][:16383]
	short, err := json.Marshal(map[string][][4]int64{"a": few})
	if err != nil {
		t.Fatal(err)
	}
	expect(t, short, []string{"a"}, [][][4]int64{few})

	extra := append(tables[0], [4]int64{1})
	// Aggregate size fits two tables, but a single table is too large.
	overflow, err := json.Marshal(map[string][][4]int64{"a": extra, "b": {}})
	if err != nil {
		t.Fatal(err)
	}
	reject(t, overflow, []string{"a", "b"})
	overflow, err = json.Marshal(map[string][][4]int64{"a": extra})
	if err != nil {
		t.Fatal(err)
	}
	reject(t, overflow, []string{"a"})
	reject(t, []byte(`{"a":`+strings.Repeat("[", 100000)+"}"), []string{"a"})
}

func TestSizeLimit(t *testing.T) {
	const limit = 8 << 20
	raw := bytes.Repeat([]byte{' '}, limit+1)
	copy(raw[limit/2:], `{"a":[]}`)
	for _, size := range []int{limit - 1, limit} {
		expect(t, raw[:size:size], []string{"a"}, [][][4]int64{{}})
	}
	reject(t, raw, []string{"a"})
}

func TestShortestRows(t *testing.T) {
	names := []string{"d", "c", "a", "b", "e"}
	zero := [4]int64{}
	expect(t, []byte(`{"a":[[0,0,0,0]],"b":[],"c":[[0,0,0,0]],"d":[],"e":[]}`),
		names, [][][4]int64{{}, {zero}, {zero}, {}, {}})
	expect(t, []byte(`{"a":[[0,0,0,0]],"b":[[0,0,0,0]],"c":[[0,0,0,0]],"d":[[0,0,0,0]],"e":[[0,0,0,0],[0,0,0,0]]}`),
		names, [][][4]int64{{zero}, {zero}, {zero}, {zero}, {zero, zero}})
}
