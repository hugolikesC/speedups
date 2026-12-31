package parser

import (
	"bytes"
	"encoding/json"
	"slices"
	"strings"
	"testing"
)

// A nil expectation denotes rejection. Every check includes immutability,
// including failures that occur after a valid first table.
func expectD(t *testing.T, data []byte, names []string, want [][][4]int64) {
	t.Helper()
	before := bytes.Clone(data)
	original := slices.Clone(names)
	got, ok := Read(data, names)
	if !bytes.Equal(before, data) || !slices.Equal(original, names) {
		t.Fatal("changed the input or expected names")
	}
	if want == nil {
		if ok || got != nil {
			t.Fatalf("accepted or returned partial data for %.100q", data)
		}
		return
	}
	if !ok || len(got) != len(want) {
		t.Fatalf("missing tables for %.100q", data)
	}
	for i, expected := range want {
		if got[i] == nil || !slices.Equal(got[i], expected) {
			t.Fatalf("incorrect table %d for %.100q", i, data)
		}
	}
}

func TestDGenerated(t *testing.T) {
	identifiers := []string{"zone_7", "A", "a1", "a", "z"}
	for trial := 0; trial < 640; trial++ {
		names := identifiers[:1+trial%5]
		tables := make(map[string][][4]int64, len(names))
		expected := make([][][4]int64, len(names))
		for slot, name := range names {
			rows := make([][4]int64, (trial+3*slot)%9)
			for j := range rows {
				for col := range rows[j] {
					code := int64(47*trial + 37*slot + 7*j + col)
					value := (code*104729)%2000001 - 1000000
					switch code % 9 {
					case 0:
						value = 0
					case 1:
						value = -1000000
					case 2:
						value = 1000000
					}
					if trial%4 == 0 {
						value = code % 10
					}
					rows[j][col] = value
				}
			}
			expected[slot] = rows
			tables[name] = rows
		}
		var data []byte
		var err error
		if trial%3 == 0 {
			data, err = json.MarshalIndent(tables, "", "\t")
		} else {
			data, err = json.Marshal(tables)
		}
		if err != nil {
			t.Fatal(err)
		}
		if trial%7 == 0 {
			data = bytes.ReplaceAll(data, []byte("\"zone_7\""), []byte("\"\\u007Aone\\u005f7\""))
		}
		expectD(t, data, names, expected)
	}
}

func TestDSpellings(t *testing.T) {
	data := []byte(" \n\r\t{ \"\\u0061\" : [ ], \"A\" : [ [ -0 , 1000000 , -1000000 , 0 ] ,\r\n" +
		" [ -0 , -0 , -0 , -0 ] ] , \"a\\u0031\" : [[-7,8,-9,10]] }\t ")
	expectD(t, data, []string{"a1", "a", "A"}, [][][4]int64{
		{{-7, 8, -9, 10}}, {}, {{0, 1000000, -1000000, 0}, {0, 0, 0, 0}},
	})
	expectD(t, []byte("{\"\\u006a\\u005F\\u0030\":[[-0,-0,-0,-0]]}"),
		[]string{"j_0"}, [][][4]int64{{{0, 0, 0, 0}}})
	expectD(t, []byte("{\"a\":[[7,8,9,0],[1,2,3,4]]}"),
		[]string{"a"}, [][][4]int64{{{7, 8, 9, 0}, {1, 2, 3, 4}}})
}

func TestDTruncated(t *testing.T) {
	names := []string{"x", "y"}
	data := []byte("{\"y\":[[12,34,-56,78]],\"\\u0078\":[[-0,1,2,3],[-1000000,0,4,5]]}")
	expectD(t, data, names, [][][4]int64{
		{{0, 1, 2, 3}, {-1000000, 0, 4, 5}},
		{{12, 34, -56, 78}},
	})
	for size := 0; size < len(data); size++ {
		expectD(t, data[:size:size], names, nil)
	}
}

func TestDStructure(t *testing.T) {
	names := []string{"a"}
	for _, input := range []string{
		"", " ", "\r\t\n", "[1]", "{}", "null", "false", "1", "\"a\"",
		"{a:[]}", "{'a':[]}", "{\"\":[]}", "{\"A\":[]}", "{\"aa\":[]}",
		"{\"b\":[]}", "{\"a\"[]}", "{\"a\"::[]}", "{\"a\":}", "{\"a\":null}",
		"{\"a\":false}", "{\"a\":{}}", "{\"a\":0}", "{\"a\":\"[]\"}", "{\"a\":[]",
		"{\"a\":[],}", "{,\"a\":[]}", "{\"a\":[],\"b\":[]}", "{\"a\":[]}}",
		"{\"a\":[]}{}", "{\"a\":[]}x", "{\"a\":[]}\x00", "{\"a\":[]} // text",
		"{\"a\":/*test*/[]}", "\xef\xbb\xbf{\"a\":[]}", "{\v\"a\":[]}",
		"{\"a\":\f[]}", "{\"a\":\u00a0[]}", "{\"a\n\":[]}", "{\"\xff\":[]}",
		"{\"\\U0061\":[]}", "{\"\\u061\":[]}", "{\"\\u006g\":[]}", "{\"\\u0G61\":[]}",
		"{\"\\ud800\":[]}", "{\"\\u00e1\":[]}", "{\"\\a\":[]}", "{\"\\n\":[]}",
		"{\"\\\\u0061\":[]}", "{\"\\u0061x\":[]}", "{\"\\u0061\":[],\"a\":[]}",
		"{\"a\":[0,1,2,3]}", "{\"a\":[null]}", "{\"a\":[{}]}", "{\"a\":[[]]}",
		"{\"a\":[[[1,2,3,4]]]}", "{\"a\":[[1,2,3]]}", "{\"a\":[[1,2,3,4,5]]}",
		"{\"a\":[[1,2,3,4,]]}", "{\"a\":[[1,2,3,4],]}", "{\"a\":[,[1,2,3,4]]}",
		"{\"a\":[[1;2,3,4]]}", "{\"a\":[[1,2 3,4]]}", "{\"a\":[[1,2,,3,4]]}",
		"{\"a\":[[1,2,3,4][1,2,3,4]]}", "{\"a\":[[1,2,3,4],,[0,0,0,0]]}",
		"{\"a\":[[1,2,3,4]}", "{\"a\":[[1,2,3,4]]]}", "{\"a\":[[1,2,3,4],null]}",
		"{\"a\":[[1,2,3,4]] \"x\":[]}", "{\"a\":[[1,2,3,4]]}\v",
	} {
		expectD(t, []byte(input), names, nil)
	}
	for _, input := range []string{
		"{\"a\":[]}", "{\"a\":[],\"a\":[]}", "{\"a\":[],\"\\u0061\":[]}",
		"{\"\\u0061\":[],\"a\":[]}", "{\"a\":[[0,0,0,0]],\"A\":[]}",
		"{\"a\":[] \"b\":[]}", "{\"a\":[],,\"b\":[]}", "{\"b\":[],\"a\":[],}",
		"{\"a\":[[1,2,3,4]],\"b\":[[1,2,3,]]}", "{\"a\":[],\"b\":[],\"c\":[]}",
	} {
		expectD(t, []byte(input), []string{"a", "b"}, nil)
	}
}

func TestDNumbers(t *testing.T) {
	for _, number := range []string{
		"", " ", "-", "+", "+1", "-+2", "--1", "- 0", "-\t9", "1 0",
		"0 1", "01", "-01", "00", "-00", "1.", ".1", "-0.0", "0e0", "1E-1",
		"2e+2", "NaN", "-Infinity", "0xFF", "1_0", "true", "false", "null",
		"\"0\"", "\"-0\"", "[]", "{}", "!", ":", "\xff", "9\f", "0\v",
		"1000001", "-1000001", "9999999", "18446744073709551616",
		"-18446744073709551617", "9223372036854775808",
	} {
		for col := 0; col < 4; col++ {
			fields := []string{"1", "2", "3", "4"}
			fields[col] = number
			wire := "{\"a\":[[" + strings.Join(fields, ",") + "]]}"
			expectD(t, []byte(wire), []string{"a"}, nil)
		}
	}
	for _, digit := range []string{"0", "1", "9"} {
		huge := strings.Repeat(digit, 1<<18)
		expectD(t, []byte("{\"a\":[["+huge+",0,0,0]]}"), []string{"a"}, nil)
		expectD(t, []byte("{\"a\":[[1,2,3,-"+huge+"]]}"), []string{"a"}, nil)
	}
}

func TestDRowLimits(t *testing.T) {
	for _, count := range []int{16383, 16384, 16385} {
		rows := make([][4]int64, count)
		for j := range rows {
			rows[j] = [4]int64{int64(j), int64(-j), 1000000, -1000000}
		}
		data, err := json.Marshal(map[string][][4]int64{"a": rows})
		if err != nil {
			t.Fatal(err)
		}
		if count == 16385 {
			expectD(t, data, []string{"a"}, nil)
		} else {
			expectD(t, data, []string{"a"}, [][][4]int64{rows})
		}
	}
	// The row limit applies separately to every table.
	names := []string{"e", "a", "d", "b", "c"}
	expected := make([][][4]int64, len(names))
	tables := make(map[string][][4]int64)
	for slot, name := range names {
		rows := make([][4]int64, 16384)
		for j := range rows {
			rows[j] = [4]int64{int64(slot), int64(j % 10), 3, 4}
		}
		tables[name] = rows
		expected[slot] = rows
	}
	data, err := json.Marshal(tables)
	if err != nil {
		t.Fatal(err)
	}
	expectD(t, data, names, expected)
	expectD(t, []byte("{\"a\":["+strings.Repeat("[", 1<<17)), []string{"a"}, nil)
}

func TestDByteLimits(t *testing.T) {
	const limit = 8 << 20
	data := bytes.Repeat([]byte{' '}, limit+1)
	copy(data, "{\"a\":[[0,1,2,3]]}")
	want := [][][4]int64{{{0, 1, 2, 3}}}
	names := []string{"a"}
	expectD(t, data[:limit-1], names, want)
	expectD(t, data[:limit], names, want)
	expectD(t, data, names, nil)
}

func TestDByteClasses(t *testing.T) {
	names := []string{"a"}
	field := []byte("{\"a\":[[0,1,2,3]]}")
	gap := []byte("{\"a\": []}")
	key := []byte("{\"\\u006A\":[]}")
	for n := 0; n < 256; n++ {
		c := byte(n)
		field[7] = c
		if c >= '0' && c <= '9' {
			expectD(t, field, names, [][][4]int64{{{int64(c - '0'), 1, 2, 3}}})
		} else {
			expectD(t, field, names, nil)
		}
		gap[5] = c
		switch c {
		case ' ', '\t', '\n', '\r':
			expectD(t, gap, names, [][][4]int64{{}})
		default:
			expectD(t, gap, names, nil)
		}
		key[7] = c
		if c == 'a' || c == 'A' {
			expectD(t, key, []string{"j"}, [][][4]int64{{}})
		} else {
			expectD(t, key, []string{"j"}, nil)
		}
	}
}

func TestDLongKey(t *testing.T) {
	name := "Y" + strings.Repeat("_9", 4096) + "x"
	wire := "{\"Y" + strings.Repeat("\\u005F\\u0039", 4096) + "x\":[]}"
	expectD(t, []byte(wire), []string{name}, [][][4]int64{{}})
	expectD(t, []byte(wire), []string{name + "y"}, nil)
}
