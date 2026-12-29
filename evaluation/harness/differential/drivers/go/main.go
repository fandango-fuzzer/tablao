// Go implementations of the differential harness, behind the driver line protocol
// (harness/differential/core.py):
//
//	godiff <implementation> <file>...
//
// prints `<index> TAB ok TAB <json>` or `<index> TAB reject TAB <message>` per file, and
// `crash` when the decoder panicked (the panic is recovered per input). The JSON shapes are
// those of the C drivers (drivers/common.h, tree.h, tar_libarchive.c).
package main

import (
	"archive/tar"
	"bufio"
	"bytes"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"image"
	"image/color"
	"image/png"
	"io"
	"math"
	"math/big"
	"os"
	"sort"
	"strings"

	"github.com/ftrvxmtrx/tga"
	"github.com/fxamacker/cbor/v2"
	"golang.org/x/image/bmp"
)

type decoder func([]byte) (any, error)

var implementations = map[string]decoder{
	"image/png":      func(b []byte) (any, error) { return decodeImage(b, png.Decode) },
	"x/image/bmp":    func(b []byte) (any, error) { return decodeImage(b, bmp.Decode) },
	"tga":            func(b []byte) (any, error) { return decodeImage(b, tga.Decode) },
	"fxamacker/cbor": decodeCBOR,
	"archive/tar":    decodeTar,
	"encoding/json":  decodeJSON,
}

func main() {
	decode, ok := implementations[os.Args[1]]
	if !ok {
		fmt.Fprintln(os.Stderr, "unknown implementation", os.Args[1])
		os.Exit(2)
	}
	out := bufio.NewWriter(os.Stdout)
	for index, path := range os.Args[2:] {
		data, err := os.ReadFile(path)
		var line string
		if err != nil {
			line = fmt.Sprintf("%d\treject\tcannot read file", index)
		} else {
			line = run(index, decode, data)
		}
		out.WriteString(line + "\n")
		out.Flush()
	}
}

func run(index int, decode decoder, data []byte) (line string) {
	defer func() {
		if r := recover(); r != nil {
			line = fmt.Sprintf("%d\tcrash\tgo panic: %s", index, clean(fmt.Sprint(r)))
		}
	}()
	value, err := decode(data)
	if err != nil {
		return fmt.Sprintf("%d\treject\t%s", index, clean(err.Error()))
	}
	encoded, err := json.Marshal(value)
	if err != nil {
		return fmt.Sprintf("%d\tcrash\tjson: %s", index, clean(err.Error()))
	}
	return fmt.Sprintf("%d\tok\t%s", index, encoded)
}

func clean(text string) string {
	text = strings.NewReplacer("\t", " ", "\n", " ").Replace(text)
	if len(text) > 300 {
		text = text[:300]
	}
	return text
}

// Images: 16-bit non-premultiplied RGBA per pixel, so 8-bit sources come out as v*257.
// Non-premultiplied and grey colours are read directly: going through color.Color.RGBA()
// premultiplies, and undoing that loses precision at low alpha.
func nrgba64(c color.Color) color.NRGBA64 {
	switch v := c.(type) {
	case color.NRGBA:
		return color.NRGBA64{uint16(v.R) * 257, uint16(v.G) * 257, uint16(v.B) * 257, uint16(v.A) * 257}
	case color.NRGBA64:
		return v
	case color.Gray:
		g := uint16(v.Y) * 257
		return color.NRGBA64{g, g, g, 65535}
	case color.Gray16:
		return color.NRGBA64{v.Y, v.Y, v.Y, 65535}
	}
	return color.NRGBA64Model.Convert(c).(color.NRGBA64)
}

func decodeImage(data []byte, decode func(io.Reader) (image.Image, error)) (any, error) {
	reader := bytes.NewReader(data)
	picture, err := decode(reader)
	if err != nil {
		return nil, err
	}
	bounds := picture.Bounds()
	width, height := bounds.Dx(), bounds.Dy()
	if width*height > 1<<24 {
		return nil, errors.New("image too large")
	}
	samples := make([]byte, 0, width*height*8)
	for y := bounds.Min.Y; y < bounds.Max.Y; y++ {
		for x := bounds.Min.X; x < bounds.Max.X; x++ {
			c := nrgba64(picture.At(x, y))
			samples = binary.BigEndian.AppendUint16(samples, c.R)
			samples = binary.BigEndian.AppendUint16(samples, c.G)
			samples = binary.BigEndian.AppendUint16(samples, c.B)
			samples = binary.BigEndian.AppendUint16(samples, c.A)
		}
	}
	return map[string]any{"w": width, "h": height, "c": 4, "bits": 16,
		"data": hex.EncodeToString(samples)}, nil
}

// Typed trees.

func floatValue(f float64) map[string]any {
	return map[string]any{"float": fmt.Sprintf("%016x", math.Float64bits(f))}
}

func textValue(s string) map[string]any { return map[string]any{"text": hex.EncodeToString([]byte(s))} }

func cborTree(value any) (any, error) {
	switch v := value.(type) {
	case nil:
		return map[string]any{"null": true}, nil
	case bool:
		return map[string]any{"bool": v}, nil
	case uint64:
		return map[string]any{"int": fmt.Sprint(v)}, nil
	case int64:
		return map[string]any{"int": fmt.Sprint(v)}, nil
	case big.Int:
		return map[string]any{"int": v.String()}, nil
	case *big.Int:
		return map[string]any{"int": v.String()}, nil
	case float64:
		return floatValue(v), nil
	case float32:
		return floatValue(float64(v)), nil
	case []byte:
		return map[string]any{"bytes": hex.EncodeToString(v)}, nil
	case cbor.ByteString:
		return map[string]any{"bytes": hex.EncodeToString([]byte(v))}, nil
	case string:
		return textValue(v), nil
	case []any:
		items := make([]any, 0, len(v))
		for _, item := range v {
			tree, err := cborTree(item)
			if err != nil {
				return nil, err
			}
			items = append(items, tree)
		}
		return map[string]any{"array": items}, nil
	case map[any]any:
		pairs := make([]any, 0, len(v))
		for key, item := range v {
			k, err := cborTree(key)
			if err != nil {
				return nil, err
			}
			t, err := cborTree(item)
			if err != nil {
				return nil, err
			}
			pairs = append(pairs, []any{k, t})
		}
		// Go maps have no order; the harness compares maps without order anyway.
		sort.Slice(pairs, func(i, j int) bool {
			a, _ := json.Marshal(pairs[i])
			b, _ := json.Marshal(pairs[j])
			return string(a) < string(b)
		})
		return map[string]any{"map": pairs}, nil
	case cbor.Tag:
		inner, err := cborTree(v.Content)
		if err != nil {
			return nil, err
		}
		return map[string]any{"tag": fmt.Sprint(v.Number), "item": inner}, nil
	case cbor.SimpleValue:
		return map[string]any{"simple": int(v)}, nil
	}
	return nil, fmt.Errorf("driver: unhandled Go type %T", value)
}

var cborMode = func() cbor.DecMode {
	mode, err := cbor.DecOptions{
		DefaultMapType:    nil,
		MaxNestedLevels:   65535,
		MaxArrayElements:  2147483647,
		MaxMapPairs:       2147483647,
		IndefLength:       cbor.IndefLengthAllowed,
		IntDec:            cbor.IntDecConvertNone,
		BigIntDec:         cbor.BigIntDecodeValue,
		ExtraReturnErrors: cbor.ExtraDecErrorNone,
	}.DecMode()
	if err != nil {
		panic(err)
	}
	return mode
}()

// decodeCBOR decodes the item with the library, whose errors are the outcome, and then builds
// the typed tree from the item's bytes: fxamacker/cbor turns tags 0 and 1 into time.Time when
// decoding into an empty interface (before any registered tag type is consulted), which loses
// the tag's content, and decodes a byte-string map key as cbor.ByteString. cborItem walks the
// arrays, maps and tags itself and has the library decode every other item.
func decodeCBOR(data []byte) (any, error) {
	var value any
	rest, err := cborMode.UnmarshalFirst(data, &value)
	if err != nil {
		return nil, err
	}
	if len(rest) != 0 {
		return nil, errors.New("bytes after the item")
	}
	tree, _, err := cborItem(data)
	return tree, err
}

// cborHead reads the head of an array, map or tag: its argument, the bytes after the head,
// and whether the length is indefinite.
func cborHead(data []byte) (uint64, []byte, bool, error) {
	info := data[0] & 0x1f
	switch {
	case info < 24:
		return uint64(info), data[1:], false, nil
	case info <= 27:
		size := 1 << (info - 24)
		if len(data) < 1+size {
			return 0, nil, false, errors.New("driver: truncated head")
		}
		var argument uint64
		for _, b := range data[1 : 1+size] {
			argument = argument<<8 | uint64(b)
		}
		return argument, data[1+size:], false, nil
	case info == 31 && data[0]>>5 != 6:
		return 0, data[1:], true, nil
	}
	return 0, nil, false, errors.New("driver: invalid head")
}

// cborItem is the typed tree of the first item of data, and the bytes after it.
func cborItem(data []byte) (any, []byte, error) {
	if len(data) == 0 {
		return nil, nil, errors.New("driver: unexpected end")
	}
	major := data[0] >> 5
	if major != 4 && major != 5 && major != 6 {
		var value any
		rest, err := cborMode.UnmarshalFirst(data, &value)
		if err != nil {
			return nil, nil, err
		}
		tree, err := cborTree(value)
		return tree, rest, err
	}
	argument, rest, indefinite, err := cborHead(data)
	if err != nil {
		return nil, nil, err
	}
	if major == 6 {
		item, rest, err := cborItem(rest)
		if err != nil {
			return nil, nil, err
		}
		return map[string]any{"tag": fmt.Sprint(argument), "item": item}, rest, nil
	}
	count := argument
	if major == 5 {
		count *= 2
	}
	items := []any{}
	for i := uint64(0); indefinite || i < count; i++ {
		if indefinite && len(rest) > 0 && rest[0] == 0xff {
			rest = rest[1:]
			break
		}
		var item any
		item, rest, err = cborItem(rest)
		if err != nil {
			return nil, nil, err
		}
		items = append(items, item)
	}
	if major == 4 {
		return map[string]any{"array": items}, rest, nil
	}
	// As the library's map[any]any: a repeated key keeps its last value.
	position := map[string]int{}
	pairs := []any{}
	for i := 0; i+1 < len(items); i += 2 {
		key, _ := json.Marshal(items[i])
		if at, seen := position[string(key)]; seen {
			pairs[at] = []any{items[i], items[i+1]}
			continue
		}
		position[string(key)] = len(pairs)
		pairs = append(pairs, []any{items[i], items[i+1]})
	}
	sort.Slice(pairs, func(i, j int) bool {
		a, _ := json.Marshal(pairs[i])
		b, _ := json.Marshal(pairs[j])
		return string(a) < string(b)
	})
	return map[string]any{"map": pairs}, rest, nil
}

// JSON, through the token API so object members keep their order and duplicates.

func jsonValue(d *json.Decoder, depth int) (any, error) {
	if depth > 10000 {
		return nil, errors.New("nesting too deep")
	}
	token, err := d.Token()
	if err != nil {
		return nil, err
	}
	switch t := token.(type) {
	case json.Delim:
		if t == '[' {
			items := []any{}
			for d.More() {
				item, err := jsonValue(d, depth+1)
				if err != nil {
					return nil, err
				}
				items = append(items, item)
			}
			if _, err := d.Token(); err != nil {
				return nil, err
			}
			return map[string]any{"array": items}, nil
		}
		if t == '{' {
			members := []any{}
			for d.More() {
				key, err := d.Token()
				if err != nil {
					return nil, err
				}
				name, ok := key.(string)
				if !ok {
					return nil, errors.New("object key is not a string")
				}
				item, err := jsonValue(d, depth+1)
				if err != nil {
					return nil, err
				}
				members = append(members, []any{hex.EncodeToString([]byte(name)), item})
			}
			if _, err := d.Token(); err != nil {
				return nil, err
			}
			return map[string]any{"object": members}, nil
		}
		return nil, fmt.Errorf("unexpected delimiter %v", t)
	case json.Number:
		return map[string]any{"number": string(t)}, nil
	case string:
		return map[string]any{"string": hex.EncodeToString([]byte(t))}, nil
	case bool:
		return map[string]any{"bool": t}, nil
	case nil:
		return map[string]any{"null": true}, nil
	}
	return nil, fmt.Errorf("unexpected token %T", token)
}

func decodeJSON(data []byte) (any, error) {
	d := json.NewDecoder(bytes.NewReader(data))
	d.UseNumber()
	value, err := jsonValue(d, 0)
	if err != nil {
		return nil, err
	}
	if _, err := d.Token(); err != io.EOF {
		return nil, errors.New("bytes after the value")
	}
	return value, nil
}

// TAR.

func decodeTar(data []byte) (any, error) {
	reader := tar.NewReader(bytes.NewReader(data))
	entries := []any{}
	kinds := map[byte]string{tar.TypeReg: "file", tar.TypeRegA: "file", tar.TypeDir: "dir",
		tar.TypeSymlink: "symlink", tar.TypeLink: "hardlink", tar.TypeChar: "char",
		tar.TypeBlock: "block", tar.TypeFifo: "fifo", tar.TypeCont: "file"}
	for {
		header, err := reader.Next()
		if err == io.EOF {
			break
		}
		if err != nil {
			return nil, err
		}
		// Next returns a pax global header ('g') as a header of its own; its records
		// apply to the following members, it is not one (POSIX pax).
		if header.Typeflag == tar.TypeXGlobalHeader {
			continue
		}
		content, err := io.ReadAll(reader)
		if err != nil {
			return nil, err
		}
		kind, ok := kinds[header.Typeflag]
		if !ok {
			kind = "other"
		}
		entries = append(entries, map[string]any{"name": hex.EncodeToString([]byte(header.Name)),
			"type": kind, "size": header.Size, "link": hex.EncodeToString([]byte(header.Linkname)),
			"data": hex.EncodeToString(content)})
	}
	return map[string]any{"entries": entries}, nil
}
