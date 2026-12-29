//! Rust XML implementations of the differential harness, behind the driver line protocol of
//! harness/differential/core.py:
//!
//!     rsxml <implementation> <file>...
//!
//! prints `<index> TAB ok TAB <json>` or `<index> TAB reject TAB <message>` per file, and
//! `crash` when the library panicked (caught per input with catch_unwind). The shape is that
//! of drivers/xml.h.
use serde_json::{json, Value};
use std::io::Write;

type Decoded = Result<Value, String>;

fn text(s: &str) -> Value {
    Value::String(hex::encode(s.as_bytes()))
}

// XML ----------------------------------------------------------------------------------------

/// A document under construction: the stack holds the open elements' child lists.
struct Builder {
    stack: Vec<(Value, Vec<Value>)>,
    document: Vec<Value>,
}

impl Builder {
    fn new() -> Self {
        Builder { stack: Vec::new(), document: Vec::new() }
    }
    fn add(&mut self, node: Value) {
        match self.stack.last_mut() {
            Some((_, children)) => children.push(node),
            None => self.document.push(node),
        }
    }
    fn start(&mut self, uri: &str, local: &str, attributes: Vec<Value>) {
        self.stack.push((json!({"e": [text(uri), text(local)], "a": attributes}), Vec::new()));
    }
    fn end(&mut self) -> Result<(), String> {
        let (mut element, children) = self.stack.pop().ok_or("driver: end without start")?;
        element["c"] = Value::Array(children);
        self.add(element);
        Ok(())
    }
    fn text(&mut self, s: &str) {
        if !s.is_empty() {
            self.add(json!({"t": text(s)}));
        }
    }
    fn finish(self) -> Decoded {
        if !self.stack.is_empty() {
            return Err("driver: unclosed element at the end".into());
        }
        Ok(json!({"doc": self.document}))
    }
}

/// quick-xml's NsReader, configured with every well-formedness check it offers
/// (`enable_all_checks`: end names, comments; dangling `&` and unmatched end tags are errors
/// by default) and no trimming. The input is read through quick-xml's DecodingReader, which
/// detects the encoding from a byte-order mark or the declaration's byte pattern, and the
/// declared encoding is applied when the XML declaration arrives (`set_encoding`), as the
/// crate documents, unless a UTF-16 byte-order mark or byte pattern was detected; an encoding
/// it does not know is an error. Text, comments and attribute values go through quick-xml's
/// XML 1.0 getters (`xml10_content`, `normalized_value`), which normalize line ends and
/// attribute whitespace; references arrive as GeneralRef events and are resolved with quick-xml's
/// functions for character references and the five predefined entities (any other entity is
/// an error: quick-xml does not read DTDs). An unknown prefix is an error, as the crate's
/// NamespaceError conversion makes it.
fn quick_xml(data: &[u8]) -> Decoded {
    use quick_xml::events::Event;
    use quick_xml::name::ResolveResult;
    use quick_xml::XmlVersion;
    let mut reader = quick_xml::NsReader::from_reader(quick_xml::encoding::DecodingReader::new(data));
    let config = reader.config_mut();
    config.trim_text(false);
    config.enable_all_checks(true);
    config.expand_empty_elements = true;
    let mut builder = Builder::new();
    let mut buffer = Vec::new();
    let mut first = true;
    let namespace = |result: ResolveResult| -> Result<String, String> {
        match result {
            ResolveResult::Unbound => Ok(String::new()),
            ResolveResult::Bound(ns) => Ok(ns.as_ref().to_string()),
            ResolveResult::Unknown(prefix) => Err(format!("unknown namespace prefix {prefix:?}")),
        }
    };
    loop {
        let event = reader.read_event_into(&mut buffer).map_err(|e| e.to_string())?;
        let was_first = first;
        first = false;
        match event {
            Event::Start(start) => {
                let (uri, local) = reader.resolver().resolve_element(start.name());
                let uri = namespace(uri)?;
                let local = local.as_ref().to_string();
                let mut attributes = Vec::new();
                for attribute in start.attributes() {
                    let attribute = attribute.map_err(|e| e.to_string())?;
                    let key = attribute.key;
                    if key.as_namespace_binding().is_some() {
                        continue; // a namespace declaration
                    }
                    let (attribute_uri, attribute_local) =
                        reader.resolver().resolve_attribute(key);
                    let value = attribute
                        .normalized_value(XmlVersion::Implicit1_0)
                        .map_err(|e| e.to_string())?;
                    attributes.push(json!([text(&namespace(attribute_uri)?),
                                           text(attribute_local.as_ref()), text(&value)]));
                }
                builder.start(&uri, &local, attributes);
            }
            Event::End(_) => builder.end()?,
            Event::Empty(_) => unreachable!("expand_empty_elements is set"),
            Event::Text(t) => builder.text(&t.xml10_content()),
            Event::CData(c) => builder.text(&c.xml10_content()),
            Event::GeneralRef(r) => {
                if let Some(c) = r.resolve_char_ref().map_err(|e| e.to_string())? {
                    builder.text(&c.to_string());
                } else {
                    let name = r.xml10_content();
                    let value = quick_xml::escape::resolve_predefined_entity(&name)
                        .ok_or_else(|| format!("unknown entity &{name};"))?;
                    builder.text(value);
                }
            }
            Event::Comment(c) => builder.add(json!({"m": text(&c.xml10_content())})),
            Event::PI(pi) => {
                builder.add(json!({"p": [text(pi.target()), text(pi.content())]}))
            }
            Event::Decl(declaration) if was_first => {
                if let Some(encoding) = declaration.encoding() {
                    let label = encoding.map_err(|e| e.to_string())?.into_owned();
                    let encoder = declaration
                        .encoder()
                        .ok_or_else(|| format!("unsupported encoding {label:?}"))?;
                    // The declared encoding refines the detected one within the
                    // ASCII-compatible encodings (a UTF-16 byte-order mark or byte pattern
                    // stands), the only case set_encoding supports.
                    let decoding = reader.get_mut();
                    if decoding.encoding().is_ascii_compatible() && encoder.is_ascii_compatible() {
                        decoding.set_encoding(encoder);
                    }
                }
            }
            Event::Decl(_) => return Err("driver: XML declaration after the start".into()),
            Event::DocType(_) => {}
            Event::Eof => break,
        }
        buffer.clear();
    }
    builder.finish()
}

fn roxml_node(node: roxmltree::Node, builder: &mut Builder) -> Result<(), String> {
    use roxmltree::NodeType;
    match node.node_type() {
        NodeType::Element => {
            let name = node.tag_name();
            let attributes = node
                .attributes()
                .map(|a| json!([text(a.namespace().unwrap_or("")), text(a.name()),
                                text(a.value())]))
                .collect();
            builder.start(name.namespace().unwrap_or(""), name.name(), attributes);
            for child in node.children() {
                roxml_node(child, builder)?;
            }
            builder.end()?;
        }
        NodeType::Text => builder.text(node.text().unwrap_or("")),
        NodeType::Comment => builder.add(json!({"m": text(node.text().unwrap_or(""))})),
        NodeType::PI => {
            let pi = node.pi().ok_or("driver: PI node without a PI")?;
            builder.add(json!({"p": [text(pi.target), text(pi.value.unwrap_or(""))]}));
        }
        NodeType::Root => {}
    }
    Ok(())
}

/// roxmltree, with DTDs allowed (it then expands the entities an internal subset declares;
/// external entities are never resolved: no entity resolver). roxmltree parses Rust strings,
/// so the input must be UTF-8; it reads but ignores the encoding declaration.
fn roxmltree(data: &[u8]) -> Decoded {
    let input = xml_text(data)?;
    let options = roxmltree::ParsingOptions { allow_dtd: true, ..Default::default() };
    let document = roxmltree::Document::parse_with_options(&input, options)
        .map_err(|e| e.to_string())?;
    // roxmltree reports the comments and processing instructions of the internal subset as
    // children of the document; the other drivers leave the DTD out.
    let doctype = doctype_span(&input);
    let mut builder = Builder::new();
    for child in document.root().children() {
        let in_dtd = doctype.as_ref().is_some_and(|span| span.contains(&child.range().start));
        if in_dtd && (child.is_comment() || child.is_pi()) {
            continue;
        }
        roxml_node(child, &mut builder)?;
    }
    builder.finish()
}

/// The text of an XML document. roxmltree reads decoded text (`&str`) and ignores the declared
/// encoding, so the driver decodes the bytes as an XML processor does (XML 1.0 4.3.3 and
/// Appendix F): by a byte-order mark or the UTF-16 pattern of `<?`, else by the encoding the
/// declaration names. UTF-8, UTF-16, ISO-8859-1 and US-ASCII are read; any other is an error.
fn xml_text(data: &[u8]) -> Result<String, String> {
    fn utf8(bytes: &[u8]) -> Result<String, String> {
        String::from_utf8(bytes.to_vec()).map_err(|e| format!("input is not UTF-8: {e}"))
    }
    fn utf16(bytes: &[u8], little: bool) -> Result<String, String> {
        if bytes.len() % 2 != 0 {
            return Err("odd number of bytes in UTF-16 input".into());
        }
        let units: Vec<u16> = bytes
            .chunks(2)
            .map(|c| if little { u16::from_le_bytes([c[0], c[1]]) } else { u16::from_be_bytes([c[0], c[1]]) })
            .collect();
        String::from_utf16(&units).map_err(|e| format!("input is not UTF-16: {e}"))
    }
    if let Some(rest) = data.strip_prefix(b"\xef\xbb\xbf") {
        return utf8(rest);
    }
    if let Some(rest) = data.strip_prefix(b"\xff\xfe") {
        return utf16(rest, true);
    }
    if let Some(rest) = data.strip_prefix(b"\xfe\xff") {
        return utf16(rest, false);
    }
    if data.starts_with(b"<\0?\0") {
        return utf16(data, true);
    }
    if data.starts_with(b"\0<\0?") {
        return utf16(data, false);
    }
    match declared_encoding(data).map(|label| label.to_ascii_lowercase()).as_deref() {
        None | Some("utf-8") | Some("utf8") => utf8(data),
        Some("iso-8859-1") | Some("iso8859-1") | Some("iso_8859-1") | Some("latin1")
        | Some("latin-1") | Some("l1") => Ok(data.iter().map(|&b| b as char).collect()),
        Some("us-ascii") | Some("ascii") => match data.iter().position(|&b| b > 0x7f) {
            Some(at) => Err(format!("byte {:#x} at {at} is not US-ASCII", data[at])),
            None => utf8(data),
        },
        Some(other) => Err(format!("unsupported encoding {other:?}")),
    }
}

/// The encoding pseudo-attribute of an XML declaration at the start of `data`.
fn declared_encoding(data: &[u8]) -> Option<String> {
    let space = |b: &u8| matches!(b, b' ' | b'\t' | b'\r' | b'\n');
    let mut rest = data.strip_prefix(b"<?xml")?;
    if !rest.first().is_some_and(space) {
        return None;
    }
    loop {
        rest = &rest[rest.iter().position(|b| !space(b))?..];
        if rest.starts_with(b"?>") {
            return None;
        }
        let name_end = rest.iter().position(|b| !b.is_ascii_alphabetic())?;
        let name = &rest[..name_end];
        rest = &rest[name_end..];
        rest = &rest[rest.iter().position(|b| !space(b))?..];
        rest = rest.strip_prefix(b"=")?;
        rest = &rest[rest.iter().position(|b| !space(b))?..];
        let quote = *rest.first()?;
        if quote != b'"' && quote != b'\'' {
            return None;
        }
        let value_end = rest[1..].iter().position(|&b| b == quote)?;
        if name == b"encoding" {
            return Some(String::from_utf8_lossy(&rest[1..1 + value_end]).into_owned());
        }
        rest = &rest[value_end + 2..];
    }
}

/// The byte range of the document type declaration, if any: from `<!DOCTYPE` to its closing
/// `>`, past quoted literals, comments, processing instructions and the internal subset.
fn doctype_span(text: &str) -> Option<std::ops::Range<usize>> {
    let start = text.find("<!DOCTYPE")?;
    let bytes = text.as_bytes();
    let (mut at, mut depth, mut quote) = (start + 9, 0usize, 0u8);
    while at < bytes.len() {
        let b = bytes[at];
        if quote != 0 {
            if b == quote {
                quote = 0;
            }
        } else if text[at..].starts_with("<!--") {
            at = text[at + 4..].find("-->").map(|end| at + 4 + end + 2)?;
        } else if text[at..].starts_with("<?") {
            at = text[at + 2..].find("?>").map(|end| at + 2 + end + 1)?;
        } else if b == b'"' || b == b'\'' {
            quote = b;
        } else if b == b'[' {
            depth += 1;
        } else if b == b']' {
            depth = depth.saturating_sub(1);
        } else if b == b'>' && depth == 0 {
            return Some(start..at + 1);
        }
        at += 1;
    }
    None
}

/// xml-rs (the `xml` crate), with the options that keep every node (comments, whitespace,
/// CDATA as character data) and reject several root elements, which its default allows.
fn xml_rs(data: &[u8]) -> Decoded {
    use xml::reader::{ParserConfig, XmlEvent};
    let mut config = ParserConfig::new();
    config.trim_whitespace = false;
    config.whitespace_to_characters = true;
    config.cdata_to_characters = true;
    config.ignore_comments = false;
    config.coalesce_characters = true;
    config.ignore_root_level_whitespace = true;
    config.allow_multiple_root_elements = false;
    let reader = xml::reader::EventReader::new_with_config(data, config);
    let mut builder = Builder::new();
    for event in reader {
        match event.map_err(|e| e.to_string())? {
            XmlEvent::StartElement { name, attributes, .. } => {
                let attributes = attributes
                    .iter()
                    .map(|a| json!([text(a.name.namespace.as_deref().unwrap_or("")),
                                    text(&a.name.local_name), text(&a.value)]))
                    .collect();
                builder.start(name.namespace.as_deref().unwrap_or(""), &name.local_name,
                              attributes);
            }
            XmlEvent::EndElement { .. } => builder.end()?,
            XmlEvent::Characters(s) | XmlEvent::Whitespace(s) | XmlEvent::CData(s) => {
                builder.text(&s)
            }
            XmlEvent::Comment(s) => builder.add(json!({"m": text(&s)})),
            XmlEvent::ProcessingInstruction { name, data } => {
                builder.add(json!({"p": [text(&name), text(data.as_deref().unwrap_or(""))]}))
            }
            XmlEvent::StartDocument { .. } | XmlEvent::EndDocument | XmlEvent::Doctype { .. } => {}
        }
    }
    builder.finish()
}

fn decoder(name: &str) -> Option<fn(&[u8]) -> Decoded> {
    Some(match name {
        "quick-xml" => quick_xml,
        "roxmltree" => roxmltree,
        "xml-rs" => xml_rs,
        _ => return None,
    })
}

fn clean(text: &str) -> String {
    text.replace(['\t', '\n'], " ").chars().take(300).collect()
}

/// As in drivers/rust: a fatal signal writes the marker of drivers/crash.h and exits with
/// 128 + N instead of raising a macOS crash report.
extern "C" fn fatal_signal(signum: libc::c_int) {
    let mut message = *b"diff-driver: fatal signal 00\n";
    let n = message.len();
    message[n - 3] = b'0' + (signum / 10 % 10) as u8;
    message[n - 2] = b'0' + (signum % 10) as u8;
    unsafe {
        libc::write(2, message.as_ptr().cast(), n);
        libc::_exit(128 + signum);
    }
}

fn install_crash_handlers() {
    for signum in [libc::SIGSEGV, libc::SIGBUS, libc::SIGABRT, libc::SIGFPE, libc::SIGILL] {
        unsafe {
            let mut action: libc::sigaction = std::mem::zeroed();
            action.sa_sigaction = fatal_signal as extern "C" fn(libc::c_int) as usize;
            action.sa_flags = libc::SA_ONSTACK;
            libc::sigemptyset(&mut action.sa_mask);
            libc::sigaction(signum, &action, std::ptr::null_mut());
        }
    }
}

fn main() {
    install_crash_handlers();
    let args: Vec<String> = std::env::args().collect();
    let decode = decoder(&args[1]).unwrap_or_else(|| {
        eprintln!("unknown implementation {}", args[1]);
        std::process::exit(2)
    });
    std::panic::set_hook(Box::new(|_| {}));
    let stdout = std::io::stdout();
    for (index, path) in args[2..].iter().enumerate() {
        let line = match std::fs::read(path) {
            Err(_) => format!("{index}\treject\tcannot read file"),
            Ok(data) => match std::panic::catch_unwind(|| decode(&data)) {
                Ok(Ok(value)) => format!("{index}\tok\t{value}"),
                Ok(Err(message)) => format!("{index}\treject\t{}", clean(&message)),
                Err(panic) => {
                    let message = panic
                        .downcast_ref::<String>()
                        .cloned()
                        .or_else(|| panic.downcast_ref::<&str>().map(|s| s.to_string()))
                        .unwrap_or_default();
                    format!("{index}\tcrash\trust panic: {}", clean(&message))
                }
            },
        };
        let mut out = stdout.lock();
        writeln!(out, "{line}").ok();
        out.flush().ok();
    }
}
