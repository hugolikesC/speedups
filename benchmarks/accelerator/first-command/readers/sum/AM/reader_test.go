package parser

import (
	"bytes"
	"encoding/json"
	"math/rand"
	"slices"
	"strings"
	"testing"
)

func checkedRead(t *testing.T, data []byte, names []string) ([][][4]int64, bool) {
	t.Helper()
	original := bytes.Clone(data)
	keys := slices.Clone(names)
	tables, ok := Read(data, names)
	if !bytes.Equal(data, original) || !slices.Equal(names, keys) {
		t.Fatal("input changed")
	}
	return tables, ok
}

func accepted(t *testing.T, data []byte, names []string, expected [][][4]int64) {
	t.Helper()
	got, ok := checkedRead(t, data, names)
	if !ok || len(got) != len(expected) {
		t.Fatalf("rejected or incomplete input of %d bytes for %v", len(data), names)
	}
	for i, rows := range got {
		if rows == nil || !slices.Equal(rows, expected[i]) {
			t.Fatalf("wrong table at slot %d for %v", i, names)
		}
	}
}

func rejected(t *testing.T, data []byte, names []string) {
	t.Helper()
	got, ok := checkedRead(t, data, names)
	if ok || got != nil {
		t.Fatalf("invalid result for %q with %d bytes", data[:min(90, len(data))], len(data))
	}
}

func TestMixedEscapesAndOrder(t *testing.T) {
	names := []string{"a", "A", "z_9", "ab"}
	data := []byte(" \r\n\t" + `{
        "a\u0062" : [],
        "\u007A\u005f\u0039" : [ [ -0, -0 , -0 ,-0 ] , [123, -12, 5, 0] ],
        "\u0041" : [[-1000000,1000000,999999,-999999]],
        "\u0061" : [ ]
    }` + "\r\t\n ")
	expected := [][][4]int64{
		{},
		{{-1000000, 1000000, 999999, -999999}},
		{{0, 0, 0, 0}, {123, -12, 5, 0}},
		{},
	}
	accepted(t, data, names, expected)
	accepted(t, []byte(`{"a":[[0,1,2,3]]}`), []string{"a"}, [][][4]int64{{{0, 1, 2, 3}}})
}

func TestEscapeAlphabet(t *testing.T) {
	const name = "ABCDEFGHIJKLMNOPQRSTUVWXYZ_abcdefghijklmnopqrstuvwxyz0123456789"
	const hex = "0123456789ABCDEF"
	var key strings.Builder
	for i := 0; i < len(name); i++ {
		key.WriteString(`\u00`)
		key.WriteByte(hex[name[i]>>4])
		key.WriteByte(hex[name[i]&15])
	}
	for _, spelling := range []string{key.String(), strings.ToLower(key.String())} {
		data := []byte(`{"` + spelling + `":[]}`)
		accepted(t, data, []string{name}, [][][4]int64{{}})
	}
}

func TestWhitespaceAlphabet(t *testing.T) {
	data := []byte(`{"a":[[1,2,3,4]] }`)
	for c := 0; c < 256; c++ {
		data[len(data)-2] = byte(c)
		switch c {
		case ' ', '\n', '\r', '\t':
			accepted(t, data, []string{"a"}, [][][4]int64{{{1, 2, 3, 4}}})
		default:
			rejected(t, data, []string{"a"})
		}
	}
}

func TestGenerated(t *testing.T) {
	random := rand.New(rand.NewSource(6767))
	pool := []string{"zone2", "x", "X", "x1", "Z_d"}
	for trial := 0; trial < 640; trial++ {
		random.Shuffle(len(pool), func(i, j int) { pool[i], pool[j] = pool[j], pool[i] })
		names := pool[:1+trial%5]
		expected := make([][][4]int64, len(names))
		fields := make(map[string][][4]int64)
		for i, name := range names {
			rows := make([][4]int64, random.Intn(9))
			for k := range rows {
				for j := range rows[k] {
					switch random.Intn(9) {
					case 0:
						rows[k][j] = -1000000
					case 1:
						rows[k][j] = 1000000
					case 2, 3:
						rows[k][j] = 0
					case 4:
						rows[k][j] = int64(random.Intn(19) - 9)
					default:
						rows[k][j] = int64(random.Intn(2000001) - 1000000)
					}
				}
			}
			fields[name], expected[i] = rows, rows
		}

		var data []byte
		var err error
		if trial%4 == 0 {
			data, err = json.MarshalIndent(fields, "", "\t")
		} else {
			data, err = json.Marshal(fields)
		}
		if err != nil {
			t.Fatal(err)
		}
		if trial%2 == 1 {
			data = bytes.ReplaceAll(data, []byte(`[0,`), []byte(`[-0,`))
			data = bytes.ReplaceAll(data, []byte(`,0]`), []byte(`,-0]`))
		}
		if trial%3 == 0 {
			data = bytes.ReplaceAll(data, []byte(`"zone2"`), []byte(`"\u007a\u006Fne\u0032"`))
		}
		accepted(t, data, names, expected)
	}
}

func TestTruncated(t *testing.T) {
	names := []string{"a", "bee"}
	data := []byte(`{"b\u0065e":[[12345,0,-1000000,1],[0,1,2,-0]],"\u0061":[[0,0,0,-3]]}`)
	accepted(t, data, names, [][][4]int64{{{0, 0, 0, -3}}, {{12345, 0, -1000000, 1}, {0, 1, 2, 0}}})
	for cut := 0; cut < len(data); cut++ {
		rejected(t, data[:cut:cut], names)
	}
}

func TestInvalidObjectsAndRows(t *testing.T) {
	names := []string{"a"}
	for _, bad := range []string{
		``, ` `, `null`, `[]`, `{}`, `{{"a":[]}}`, `{"a"}`, `{"a":}`,
		`{"A":[]}`, `{"aa":[]}`, `{"":[]}`, `{"a ":[]}`, `{"a":[],"a":[]}`,
		`{"a":[],"b":[]}`, `{a:[]}`, `{'a':[]}`, `{"a" []}`, `{"a"::[]}`,
		`{"a":null}`, `{"a":"[]"}`, `{"a":{}}`, `{"a":false}`, `{"a":1}`,
		`{"a":[],}`, `{,"a":[]}`, `{"a":[]}x`, `{"a":[]}{}`, `{"a":[]/*x*/}`,
		`{"a":[,]}`, `{"a":[[]]}`, `{"a":[1,2,3,4]}`, `{"a":[[[1,2,3,4]]]}`,
		`{"a":[[1,2,3]]}`, `{"a":[[1,2,3,4,5]]}`, `{"a":[[1,2,3,4,]]}`,
		`{"a":[[1,2,3,4],]}`, `{"a":[[1,2,3,4][5,6,7,8]]}`,
		`{"a":[[1,2,3,4],,[5,6,7,8]]}`, `{"a":[[1,2,,4]]}`, `{"a":[[1 2,3,4]]}`,
		`{"a":[[1,2,3;4]]}`, `{"a":[[1,2,3,4]}`, `{"a":[[1,2,3,4]]]}`,
		`{"\u006A":[]}`, `{"\U0061":[]}`, `{"\u061":[]}`, `{"\u006G":[]}`,
		`{"\u00610":[]}`, `{"\uD800":[]}`, `{"\uDC00":[]}`, `{"\a":[]}`,
		`{"\\u0061":[]}`, `{"\u0061\n":[]}`, `{"\u0061\u0000":[]}`,
		"\ufeff{\"a\":[]}", "{\"a\" :\u00a0[]}", "{\v\"a\":[]}", "{\"a\":\f[]}",
		"{\"a\":[]}\x00", "{\"\xff\":[]}", "{\"a\": [ [0,1,\n2,\v3] ] }",
	} {
		rejected(t, []byte(bad), names)
	}

	for _, bad := range []string{
		`{"a":[]}`, `{"a":[],"a":[]}`, `{"a":[],"\u0061":[]}`,
		`{"\u0062":[],"b":[]}`, `{"a":[],"c":[]}`, `{"a":[] "b":[]}`,
		`{"a":[[1,2,3,4]] "b":[]}`, `{"a":[],,"b":[]}`, `{"a":[],"b":[],}`,
	} {
		rejected(t, []byte(bad), []string{"a", "b"})
	}
}

func TestMalformedNumbers(t *testing.T) {
	for _, token := range []string{
		"", "-", "+", "+0", "+1", "- 1", "--1", "-+1", "-\n0", "1 2", "000", "00",
		"-00", "-01", "0123", "0000010", "01.0", ".3", "1.", "1.0", "-0.0", "1e0",
		"1E-2", "0e1", "1_000", "0x10", "null", "NaN", "true", "false", "Inf", `"1"`,
		"[]", "{}", "[1]", "1000001", "-1000001", "9999999", "10000000", "-10000000",
		"18446744073709551616", "-18446744073709551617", "9223372036854775808", "１２",
	} {
		for j := 0; j < 4; j++ {
			fields := []string{"-12", "0", "999999", "-1000000"}
			fields[j] = token
			rejected(t, []byte(`{"a":[[`+strings.Join(fields, ",")+`]]}`), []string{"a"})
		}
	}
	for _, prefix := range []string{"0", "-0", "1000000", "-999999"} {
		data := []byte(`{"a":[[1,2,3,` + prefix + strings.Repeat("0", 1<<20) + `]]}`)
		rejected(t, data, []string{"a"})
	}
}

func TestTableLimits(t *testing.T) {
	const limit = 16384
	const text = `[1000000,-1000000,-0,142857]`
	names := []string{"a"}
	expected := make([][4]int64, limit)
	for i := range expected {
		expected[i] = [4]int64{1000000, -1000000, 0, 142857}
	}
	for _, n := range []int{limit - 1, limit, limit + 1} {
		data := []byte(`{"a":[` + strings.Repeat(text+",", n-1) + text + `]}`)
		if n > limit {
			rejected(t, data, names)
		} else {
			accepted(t, data, names, [][][4]int64{expected[:n]})
		}
	}
	// The row bound applies separately to each table.
	batch := "[" + strings.Repeat(text+",", limit-1) + text + "]"
	data := []byte(`{"b":` + batch + `,"a":` + batch + `,"c":[],"e":` + batch + `,"d":` + batch + `}`)
	accepted(t, data, []string{"a", "b", "c", "d", "e"}, [][][4]int64{expected, expected, {}, expected, expected})
	rejected(t, []byte(`{"a":`+strings.Repeat("[", 1<<18)+`}`), names)
}

func TestByteLimits(t *testing.T) {
	const limit = 8 << 20
	data := bytes.Repeat([]byte{' '}, limit+1)
	copy(data, `{"a":[]}`)
	names := []string{"a"}
	accepted(t, data[:limit-1], names, [][][4]int64{{}})
	accepted(t, data[:limit], names, [][][4]int64{{}})
	rejected(t, data, names)
}
