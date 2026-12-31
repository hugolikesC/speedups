package parser

import (
	"bytes"
	"encoding/json"
	"slices"
	"strings"
	"testing"
)

// A nil expectation requests the exact failure contract.
func verifyRead(t *testing.T, data []byte, names []string, want [][][4]int64) {
	t.Helper()
	original := bytes.Clone(data)
	ids := slices.Clone(names)
	got, ok := Read(data, names)
	if !bytes.Equal(original, data) || !slices.Equal(ids, names) {
		t.Fatal("Read modified an argument")
	}
	if want == nil {
		if ok || got != nil {
			t.Fatalf("wanted nil and false for %d bytes starting %q", len(data), data[:min(len(data), 96)])
		}
		return
	}
	if !ok || len(got) != len(want) {
		t.Fatalf("expected %d tables for %d bytes starting %q", len(want), len(data), data[:min(len(data), 96)])
	}
	for i, rows := range want {
		if got[i] == nil || !slices.Equal(got[i], rows) {
			t.Fatalf("wrong rows for %q at position %d, input starts %q", names[i], i, data[:min(len(data), 96)])
		}
	}
}

// The standard encoder supplies independent JSON for known tables.
// Its sorted object keys can differ from the requested output order.
func serializeTables(t *testing.T, names []string, tables [][][4]int64, indent bool) []byte {
	t.Helper()
	object := make(map[string][][4]int64, len(names))
	for i, name := range names {
		object[name] = tables[i]
	}
	var data []byte
	var err error
	if indent {
		data, err = json.MarshalIndent(object, "", "\t")
	} else {
		data, err = json.Marshal(object)
	}
	if err != nil {
		t.Fatal(err)
	}
	return data
}

func TestGeneratedTables(t *testing.T) {
	base := []string{"a9", "a", "Z", "z_4", "A"}
	for k := 0; k < 720; k++ {
		names := base[:1+k%len(base)]
		tables := make([][][4]int64, len(names))
		for j := range names {
			rows := make([][4]int64, (k*7+j*3)%11)
			for r := range rows {
				for c := range rows[r] {
					value := (k*11273+j*9397+r*797+c*376127)%2000001 - 1000000
					if (k+j+r+c)%5 == 0 {
						value = 0
					}
					rows[r][c] = int64(value)
				}
			}
			tables[j] = rows
		}
		data := serializeTables(t, names, tables, k%3 == 1)
		if k%3 == 2 {
			data = bytes.ReplaceAll(data, []byte(`"a9"`), []byte(`"\u0061\u0039"`))
		}
		verifyRead(t, data, names, tables)
	}
}

func TestMixedFormatting(t *testing.T) {
	verifyRead(t, []byte(`{"a":[]}`), []string{"a"}, [][][4]int64{{}})
	verifyRead(t, []byte(`{"b":[],"a":[[1,2,-3,0]]}`), []string{"a", "b"}, [][][4]int64{{{1, 2, -3, 0}}, {}})
	verifyRead(t, []byte(`{"a":[[0,0,0,0],[0,0,0,0]],"b":[[0,0,0,0]]}`),
		[]string{"b", "a"}, [][][4]int64{{{0, 0, 0, 0}}, {{0, 0, 0, 0}, {0, 0, 0, 0}}})
	// A space in the last field of the second row forces a retry.
	data := []byte(" \t\r\n" + `{
        "\u005A\u005f9" : [[1,-2,3,4],[-0,-1000000,1000000,-7  ],
                         [ 4 , -0,5 , 6 ],[7,8,9,0]],
        "\u007a" : [ ],
        "Z" : [[-0,-0,-0,-0]],
        "z\u005F9" : [[-999999,999999,0,1]]
    }` + "\t\n\r ")
	verifyRead(t, data, []string{"z_9", "Z", "Z_9", "z"}, [][][4]int64{
		{{-999999, 999999, 0, 1}}, {{0, 0, 0, 0}},
		{{1, -2, 3, 4}, {0, -1000000, 1000000, -7}, {4, 0, 5, 6}, {7, 8, 9, 0}}, {},
	})
	veryLong := strings.Repeat("name_", 4096)
	verifyRead(t, []byte(`{"`+strings.Repeat(`nam\u0065_`, 4096)+`":[]}`),
		[]string{veryLong}, [][][4]int64{{}})
}

func TestRejectedSyntax(t *testing.T) {
	a := []string{"a"}
	verifyRead(t, nil, a, nil)
	for _, input := range []string{
		"", "  \n\t\r ", "null", "[]", "{}", `[{"a":[]}]`, `{"a":[]}{}`,
		`{"a":[]}x`, `{"a":[]} // tail`, `{"a":/* comment */[]}`,
		`{'a':[]}`, `{a:[]}`, `{"A":[]}`, `{"aa":[]}`, `{"":[]}`, `{" a":[]}`,
		`{"a":[],"b":[]}`, `{"a":[],"a":[]}`, `{"a":[],}`, `{,"a":[]}`,
		`{"a"[]}`, `{"a"::[]}`, `{"a":}`, `{"a":[]} ]`, `{"a":{} }`,
		`{"a":null}`, `{"a":"[]"}`, `{"a":[null]}`, `{"a":[[]]}`,
		`{"a":[0,0,0,0]}`, `{"a":[[[0,0,0,0]]]}`, `{"a":[[1]]}`,
		`{"a":[[1,2,3]]}`, `{"a":[[1,2,3,4,5]]}`, `{"a":[[1,2,3,4,]]}`,
		`{"a":[[,1,2,3,4]]}`, `{"a":[[1,,2,3,4]]}`, `{"a":[[1 2,3,4]]}`,
		`{"a":[[1,2;3,4]]}`, `{"a":[[1,2,3,4],]}`, `{"a":[,[1,2,3,4]]}`,
		`{"a":[[1,2,3,4][5,6,7,8]]}`, `{"a":[[1,2,3,4],,[5,6,7,8]]}`,
		`{"a":[[1,2,3,4],null]}`, `{"a":[[1,2,3,4]],[]}`, `{"a":[[1,2,3,4]}`,
		`{"\u0062":[]}`, `{"\u0041":[]}`, `{"\U0061":[]}`,
		`{"\u061":[]}`, `{"\u006g":[]}`, `{"\u0x61":[]}`, `{"\u0161":[]}`,
		`{"\u0061a":[]}`, `{"\\u0061":[]}`, `{"\a":[]}`, `{"\uD800":[]}`,
		`{"\ud800\udc00":[]}`, `{"a\"":[]}`, `{"\t":[]}`, `{"\/":[]}`,
		"\xef\xbb\xbf" + `{"a":[]}`, `{"a":[]}` + "\x00", "{\"a\x00\":[]}", "{\"\xff\":[]}",
		`{"a":` + strings.Repeat("[", 20000), `{"` + strings.Repeat("a", 1<<17) + `":[]}`,
	} {
		verifyRead(t, []byte(input), a, nil)
	}
	for _, input := range []string{
		`{"a":[]}`, `{"a":[],"a":[]}`, `{"a":[],"\u0061":[]}`,
		`{"\u0062":[[0,1,2,3]],"b":[]}`, `{"a":[],"B":[]}`,
		`{"b":[],"a":[],"c":[]}`, `{"a":[] "b":[]}`, `{"a":[],,"b":[]}`,
		`{"a":[],"b":[[1,2,3,4]],}`, `{"a":[[1,2,3,4]]}                    `,
	} {
		verifyRead(t, []byte(input), []string{"a", "b"}, nil)
	}
}

func TestEscapeBytes(t *testing.T) {
	// The escape for a contains decimal digits only. No single-byte
	// substitution can preserve the name except the original byte.
	data := []byte(`{"\u0061":[]}`)
	names := []string{"a"}
	for i := 2; i < 8; i++ {
		old := data[i]
		for b := 0; b < 256; b++ {
			data[i] = byte(b)
			var want [][][4]int64
			if data[i] == old {
				want = [][][4]int64{{}}
			}
			verifyRead(t, data, names, want)
		}
		data[i] = old
	}
}

func TestInvalidIntegers(t *testing.T) {
	for _, invalid := range []string{
		"1000001", "-1000001", "9999999", "10000000", "-10000000", "18446744073709551616",
		"00", "01", "-00", "-01", "+0", "+2", "-", "- 1", "-\n0", "--1", "1 2", "1.0", ".0", "1.",
		"0E0", "1e+2", "0x0", "1_0", "null", "true", "false", `"0"`, "0\x00", "\xff", "0/*x*/", "",
		strings.Repeat("9", 1<<17), "-" + strings.Repeat("1", 1<<17),
	} {
		for col := 0; col < 4; col++ {
			fields := []string{"1", "2", "3", "4"}
			fields[col] = invalid
			row := strings.Join(fields, ",")
			verifyRead(t, []byte(`{"a":[[`+row+`]]}`), []string{"a"}, nil)
			verifyRead(t, []byte(`{"a":[[ 7,8,9,0],[ `+row+` ]]}`), []string{"a"}, nil)
		}
	}
}

func TestTruncatedAndWhitespace(t *testing.T) {
	names := []string{"beta", "a"}
	data := []byte(`{"\u0061":[[-1000000,-0,2,3],[ 4,5,6,-7 ]],"be\u0074a":[[5,0,-1,1000000]]}`)
	verifyRead(t, data, names, [][][4]int64{{{5, 0, -1, 1000000}}, {{-1000000, 0, 2, 3}, {4, 5, 6, -7}}})
	for i := range data {
		verifyRead(t, data[:i:i], names, nil)
		verifyRead(t, append(data[:i:i], bytes.Repeat([]byte{' '}, 48)...), names, nil)
	}
	for i := 0; i < 256; i++ {
		b := byte(i)
		var want [][][4]int64
		if b == 9 || b == 10 || b == 13 || b == 32 {
			want = [][][4]int64{{{0, 0, 0, 0}}}
		}
		for _, input := range [][]byte{
			append(append([]byte(`{"a":[[0,0,0,0`), b), "]]}"...),
			append([]byte(`{"a":[[0,0,0,0]]}`), b),
		} {
			verifyRead(t, input, []string{"a"}, want)
		}
	}
}

func TestTableSizeLimits(t *testing.T) {
	const limit = 16384
	rows := make([][4]int64, limit+1)
	for i := range rows {
		rows[i] = [4]int64{int64(i), -int64(i), -1000000, 1000000}
	}
	names := []string{"cc", "a", "B2", "X", "d"}
	tables := [][][4]int64{rows[:limit], rows[:limit-1], rows[:limit], rows[:limit], {}}
	verifyRead(t, serializeTables(t, names, tables, false), names, tables)
	tables[1] = rows[:limit]
	tables[4] = rows[:limit]
	verifyRead(t, serializeTables(t, names, tables, false), names, tables)
	for _, i := range []int{2, 4} {
		tables[i] = rows
		verifyRead(t, serializeTables(t, names, tables, false), names, nil)
		tables[i] = rows[:limit]
	}
}

func TestInputSizeLimits(t *testing.T) {
	const limit = 8 << 20
	data := bytes.Repeat([]byte{' '}, limit+1)
	copy(data, `{"a":[]}`)
	names := []string{"a"}
	want := [][][4]int64{{}}
	verifyRead(t, data[:limit-1], names, want)
	verifyRead(t, data[:limit], names, want)
	verifyRead(t, data, names, nil)
}
