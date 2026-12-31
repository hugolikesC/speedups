package parser

import (
	"bytes"
	"encoding/json"
	"fmt"
	"math/rand"
	"slices"
	"strings"
	"testing"
)

func checkTables(t *testing.T, data []byte, names []string, want [][][4]int64) {
	t.Helper()
	saved, order := bytes.Clone(data), slices.Clone(names)
	got, ok := Read(data, names)
	if !bytes.Equal(saved, data) || !slices.Equal(order, names) {
		t.Fatal("Read changed an input")
	}
	if want == nil {
		if ok || got != nil {
			t.Fatalf("expected nil and false on %d bytes starting %q", len(data), data[:min(80, len(data))])
		}
		return
	}
	if !ok || len(got) != len(want) {
		t.Fatalf("expected %d tables for %d bytes starting %q", len(want), len(data), data[:min(80, len(data))])
	}
	for i := range want {
		if got[i] == nil || !slices.Equal(got[i], want[i]) {
			t.Fatalf("wrong table for %q on %d bytes", names[i], len(data))
		}
	}
}

func TestTableExamples(t *testing.T) {
	checkTables(t, []byte(`{"a":[]}`), []string{"a"}, [][][4]int64{{}})
	checkTables(t, []byte(`{"b":[],"a":[[1,2,-3,0]]}`), []string{"a", "b"},
		[][][4]int64{{{1, 2, -3, 0}}, {}})
	data := " \n{\t\"a\\u005F0\" \r:\t[ [-0, 0, -1000000,1000000 ] ],\n" +
		" \"\\u0041\": [  ], \"\\u0061\": [[1, -2, 3,-4],[0,-0, 0, 0]] } \r\n"
	checkTables(t, []byte(data), []string{"A", "a", "a_0"},
		[][][4]int64{{}, {{1, -2, 3, -4}, {}}, {{0, 0, -1000000, 1000000}}})
	for _, c := range "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789" {
		names := []string{"x" + string(c)}
		checkTables(t, []byte(fmt.Sprintf(`{"x\u%04x":[]}`, c)), names, [][][4]int64{{}})
		checkTables(t, []byte(fmt.Sprintf(`{"\u0078\u%04X":[]}`, c)), names, [][][4]int64{{}})
	}
}

func TestGeneratedTables(t *testing.T) {
	rng := rand.New(rand.NewSource(7183))
	for i := 0; i < 720; i++ {
		names := []string{"a", "A1", "A", "a_0", "zZ9"}[:1+i%5]
		rng.Shuffle(len(names), func(j, k int) { names[j], names[k] = names[k], names[j] })
		want := make([][][4]int64, len(names))
		object := make(map[string][][4]int64, len(names))
		for j, name := range names {
			rows := make([][4]int64, rng.Intn(7))
			for k := range rows {
				for field := range rows[k] {
					rows[k][field] = int64(rng.Intn(2000001) - 1000000)
				}
			}
			object[name] = rows
			want[j] = rows
		}
		data, err := json.Marshal(object)
		if err != nil {
			t.Fatal(err)
		}
		if i%3 == 1 {
			data = bytes.ReplaceAll(data, []byte(`"a"`), []byte(`"\u0061"`))
			data = bytes.ReplaceAll(data, []byte(`"A1"`), []byte(`"\u0041\u0031"`))
		}
		if i%4 == 2 {
			data = bytes.ReplaceAll(data, []byte(","), []byte("\t, \r\n"))
			data = bytes.ReplaceAll(data, []byte(":"), []byte(" :\t"))
			data = bytes.ReplaceAll(data, []byte("["), []byte("[\n"))
		}
		checkTables(t, data, names, want)
	}
}

func TestBadObjects(t *testing.T) {
	names := []string{"a"}
	for _, text := range []string{
		"", `{}`, `[]`, `null`, `{"b":[]}`, `{"A":[]}`, `{"":[]}`,
		`{a:[]}`, `{'a':[]}`, `{"a"[]}`, `{"a"::[]}`, `{"a":[],}`,
		`{"a":[],"b":[]}`, `{"a":[]}true`, `{"a":[]}{}`, `{"a":[]}//comment`,
		`{/*note*/"a":[]}`, `{"a":/*note*/[]}`, `{"a":null}`, `{"a":{}}`, `{"a":"[]"}`,
		`{"a":[1,2,3,4]}`, `{"a":[[]]}`, `{"a":[[[1,2,3,4]]]}`, `{"a":[[1,2,3]]}`,
		`{"a":[[1,2,3,4,5]]}`, `{"a":[[1,2,3,4,]]}`, `{"a":[[1,2,3,4],]}`,
		`{"a":[,[1,2,3,4]]}`, `{"a":[[1,2,3,4][5,6,7,8]]}`, `{"a":[[1,2,3,4],,[5,6,7,8]]}`,
		`{"a":[[1 2,3,4]]}`, `{"a":[[1,,2,3,4]]}`, `{"a":[[1,2,3,4],null]}`,
		`{"\x61":[]}`, `{"\U0061":[]}`, `{"\u061":[]}`, `{"\u0g61":[]}`, `{"\u00G1":[]}`,
		`{"\u006g":[]}`, `{"\u0161":[]}`, `{"\\u0061":[]}`, `{"\uD800":[]}`, `{"a\"":[]}`,
		`{"\141":[]}`, `{"a\u0000":[]}`, "\uFEFF{\"a\":[]}", "{\"a\":[]}\x00",
		"{\v\"a\":[]}", "{\"a\":\f[]}", "{\"\xff\":[]}", "{\"a\n\":[]}",
	} {
		checkTables(t, []byte(text), names, nil)
	}
	for _, text := range []string{
		`{"a":[]}`, `{"a":[],"a":[]}`, `{"a":[],"\u0061":[]}`, `{"\u0061":[],"a":[]}`,
		`{"a":[[1,2,3,4]],"a":[]}`, `{"b":[],"c":[]}`, `{"a":[] "b":[]}`,
		`{"a":[],,"b":[]}`, `{"a":[],"b":[],}`, `{"a":[],"b":[],"a":[]}`,
	} {
		checkTables(t, []byte(text), []string{"a", "b"}, nil)
	}

	full := []byte(`{"other":[[1,2,3,4],[-1000000,2,-3,4]],"\u0061":[]}`)
	for i := 0; i < len(full); i++ {
		checkTables(t, full[:i:i], []string{"a", "other"}, nil)
	}
}

func TestBadNumbers(t *testing.T) {
	for _, bad := range []string{
		"", "-", "+1", "00", "-00", "01", "-01", "1 0", "- 1", "--1", "1.", "1.0",
		"1e2", "0E+0", "0x1", "1_0", "1000001", "-1000001", "10000000", "-10000000",
		"9223372036854775808", "-18446744073709551616", `"42"`, "null", "true", "[]",
		"\x001", "1\v", "\xff", "1/*x*/", strings.Repeat("9", 65536),
	} {
		for field := 0; field < 4; field++ {
			values := []string{"1", "2", "3", "4"}
			values[field] = bad
			data := `{"a":[[` + strings.Join(values, ",") + `]]}`
			checkTables(t, []byte(data), []string{"a"}, nil)
		}
	}
}

func TestTableRowLimits(t *testing.T) {
	for _, n := range []int{16383, 16384, 16385} {
		table := "[" + strings.Repeat("[0,0,0,0],", n-1) + "[-1000000,-0,0,1000000]]"
		data := []byte(`{"b":` + table + `,"a":[],"c":` + table + `}`)
		var want [][][4]int64
		if n <= 16384 {
			rows := make([][4]int64, n)
			rows[n-1] = [4]int64{-1000000, 0, 0, 1000000}
			want = [][][4]int64{{}, rows, rows}
		}
		checkTables(t, data, []string{"a", "c", "b"}, want)
	}
}

func TestTableByteLimit(t *testing.T) {
	const size = 8 << 20
	data := bytes.Repeat([]byte{' '}, size+1)
	copy(data, `{"a":[]}`)
	checkTables(t, data[:size-1], []string{"a"}, [][][4]int64{{}})
	checkTables(t, data[:size], []string{"a"}, [][][4]int64{{}})
	checkTables(t, data, []string{"a"}, nil)
}
