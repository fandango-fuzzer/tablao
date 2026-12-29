// XML for godiff: encoding/xml of the standard library. It registers itself in
// `implementations` of main.go.
package main

import (
	"bytes"
	"encoding/hex"
	"encoding/xml"
	"errors"
	"fmt"
	"io"
	"strings"
	"unicode/utf8"
)

func init() {
	implementations["encoding/xml"] = decodeXML
}

// XML: encoding/xml's Decoder in its default Strict mode, through Token, which applies the
// namespace declarations (Name.Space is the namespace URI; Go leaves an undeclared prefix in
// Name.Space instead of reporting it). Go decodes UTF-8 only and asks the application for a
// CharsetReader for any other declared encoding; the adapter supplies one for ISO-8859-1 and
// US-ASCII (below), and none for the rest. Go does not read DTDs: a
// DOCTYPE is a Directive token, which is skipped, and an entity it declares is an undefined
// entity. The XML declaration is a ProcInst with target "xml"; the one before any other
// markup is the declaration and is left out (Go hands a byte-order mark out as character data
// before it). Output: the shape of drivers/xml.h.
//
// The CharsetReader supplies the two single-byte encodings Expat knows besides UTF-8 and
// UTF-16: ISO-8859-1 (bytes are code points) and US-ASCII (bytes above 0x7F are an error).
func charsetReader(charset string, input io.Reader) (io.Reader, error) {
	label := strings.ToLower(charset)
	switch label {
	case "iso-8859-1", "iso8859-1", "latin1", "l1", "iso_8859-1", "us-ascii", "ascii":
		raw, err := io.ReadAll(input)
		if err != nil {
			return nil, err
		}
		decoded := make([]byte, 0, len(raw)*2)
		for _, b := range raw {
			if b > 0x7f && (label == "us-ascii" || label == "ascii") {
				return nil, fmt.Errorf("byte 0x%02x in a US-ASCII document", b)
			}
			decoded = utf8.AppendRune(decoded, rune(b))
		}
		return bytes.NewReader(decoded), nil
	}
	return nil, fmt.Errorf("no reader for charset %q", charset)
}

type xmlNode = map[string]any

func hexString(s string) string { return hex.EncodeToString([]byte(s)) }

func decodeXML(data []byte) (any, error) {
	decoder := xml.NewDecoder(bytes.NewReader(data))
	decoder.CharsetReader = charsetReader
	document := []any{}
	stack := []xmlNode{}
	add := func(node any) {
		if len(stack) == 0 {
			document = append(document, node)
			return
		}
		top := stack[len(stack)-1]
		top["c"] = append(top["c"].([]any), node)
	}
	prolog := true // no markup other than character data yet
	for {
		token, err := decoder.Token()
		if errors.Is(err, io.EOF) {
			break
		}
		if err != nil {
			return nil, err
		}
		switch t := token.(type) {
		case xml.StartElement:
			attributes := []any{}
			for _, a := range t.Attr {
				if a.Name.Space == "xmlns" || (a.Name.Space == "" && a.Name.Local == "xmlns") {
					continue // a namespace declaration, not an attribute
				}
				attributes = append(attributes, []any{hexString(a.Name.Space),
					hexString(a.Name.Local), hexString(a.Value)})
			}
			node := xmlNode{"e": []any{hexString(t.Name.Space), hexString(t.Name.Local)},
				"a": attributes, "c": []any{}}
			add(node)
			stack = append(stack, node)
		case xml.EndElement:
			if len(stack) == 0 {
				return nil, errors.New("driver: end tag without a start tag")
			}
			stack = stack[:len(stack)-1]
		case xml.CharData:
			if len(t) > 0 {
				add(xmlNode{"t": hex.EncodeToString(t)})
			}
		case xml.Comment:
			add(xmlNode{"m": hex.EncodeToString(t)})
		case xml.ProcInst:
			if prolog && t.Target == "xml" {
				prolog = false
				continue
			}
			add(xmlNode{"p": []any{hexString(t.Target), hex.EncodeToString(t.Inst)}})
		case xml.Directive:
		}
		if _, text := token.(xml.CharData); !text {
			prolog = false
		}
	}
	if len(stack) != 0 {
		return nil, errors.New("driver: unclosed element at the end")
	}
	return map[string]any{"doc": document}, nil
}
