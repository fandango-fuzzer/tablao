//! Rust implementations of the differential harness, behind the driver line protocol
//! (harness/differential/core.py):
//!
//!     rsdiff <implementation> <file>...
//!
//! prints `<index> TAB ok TAB <json>` or `<index> TAB reject TAB <message>` per file, and
//! `crash` when the decoder panicked (caught per input with catch_unwind). The JSON shapes are
//! those of the C drivers (drivers/common.h, tree.h, tar_libarchive.c).
use serde_json::{json, Value};
use std::io::{Read, Write};

type Decoded = Result<Value, String>;

fn image(data: &[u8], format: image::ImageFormat) -> Decoded {
    let picture = image::load_from_memory_with_format(data, format).map_err(|e| e.to_string())?;
    let rgba = picture.to_rgba16();
    let mut samples = Vec::with_capacity(rgba.as_raw().len() * 2);
    for value in rgba.as_raw() {
        samples.extend_from_slice(&value.to_be_bytes());
    }
    Ok(json!({"w": rgba.width(), "h": rgba.height(), "c": 4, "bits": 16,
              "data": hex::encode(samples)}))
}

fn float(value: f64) -> Value {
    json!({"float": format!("{:016x}", value.to_bits())})
}

fn cbor_tree(value: &ciborium::value::Value) -> Decoded {
    use ciborium::value::Value as V;
    Ok(match value {
        V::Integer(i) => json!({"int": i128::from(*i).to_string()}),
        V::Bytes(b) => json!({"bytes": hex::encode(b)}),
        V::Float(f) => float(*f),
        V::Text(t) => json!({"text": hex::encode(t.as_bytes())}),
        V::Bool(b) => json!({"bool": b}),
        V::Null => json!({"null": true}),
        V::Tag(tag, inner) => json!({"tag": tag.to_string(), "item": cbor_tree(inner)?}),
        V::Array(items) => {
            json!({"array": items.iter().map(cbor_tree).collect::<Result<Vec<_>, _>>()?})
        }
        V::Map(pairs) => {
            let mut out = Vec::new();
            for (k, v) in pairs {
                out.push(json!([cbor_tree(k)?, cbor_tree(v)?]));
            }
            json!({"map": out})
        }
        other => return Err(format!("driver: unhandled ciborium value {other:?}")),
    })
}

fn cbor(data: &[u8]) -> Decoded {
    let mut reader = data;
    let value: ciborium::value::Value =
        ciborium::de::from_reader(&mut reader).map_err(|e| e.to_string())?;
    if !reader.is_empty() {
        return Err("bytes after the item".into());
    }
    cbor_tree(&value)
}

fn tar(data: &[u8]) -> Decoded {
    let mut archive = tar::Archive::new(data);
    let mut entries = Vec::new();
    for entry in archive.entries().map_err(|e| e.to_string())? {
        let mut entry = entry.map_err(|e| e.to_string())?;
        // Archive::entries yields a pax global header ('g') as an entry; its records apply
        // to the following members, it is not one (POSIX pax). The crate's unpack skips it.
        if entry.header().entry_type().is_pax_global_extensions() {
            continue;
        }
        let kind = match entry.header().entry_type() {
            tar::EntryType::Regular | tar::EntryType::Continuous => "file",
            tar::EntryType::Directory => "dir",
            tar::EntryType::Symlink => "symlink",
            tar::EntryType::Link => "hardlink",
            tar::EntryType::Char => "char",
            tar::EntryType::Block => "block",
            tar::EntryType::Fifo => "fifo",
            _ => "other",
        };
        let name = entry.path_bytes().into_owned();
        let link = entry.link_name_bytes().map(|l| l.into_owned()).unwrap_or_default();
        let size = entry.header().size().map_err(|e| e.to_string())?;
        let mut content = Vec::new();
        entry.read_to_end(&mut content).map_err(|e| e.to_string())?;
        entries.push(json!({"name": hex::encode(name), "type": kind, "size": size,
                            "link": hex::encode(link), "data": hex::encode(content)}));
    }
    Ok(json!({"entries": entries}))
}

fn json_tree(value: &Value) -> Value {
    match value {
        Value::Null => json!({"null": true}),
        Value::Bool(b) => json!({"bool": b}),
        Value::Number(n) => json!({"number": n.to_string()}),
        Value::String(s) => json!({"string": hex::encode(s.as_bytes())}),
        Value::Array(items) => json!({"array": items.iter().map(json_tree).collect::<Vec<_>>()}),
        Value::Object(members) => json!({"object": members.iter()
            .map(|(k, v)| json!([hex::encode(k.as_bytes()), json_tree(v)]))
            .collect::<Vec<_>>()}),
    }
}

/// serde_json with `arbitrary_precision` (numbers keep their text) and `preserve_order`
/// (members keep their order; a duplicated key keeps its first position and last value).
fn json_value(data: &[u8]) -> Decoded {
    let value: Value = serde_json::from_slice(data).map_err(|e| e.to_string())?;
    Ok(json_tree(&value))
}

fn decoder(name: &str) -> Option<fn(&[u8]) -> Decoded> {
    use image::ImageFormat as F;
    Some(match name {
        "image-png" => |d| image(d, F::Png),
        "image-bmp" => |d| image(d, F::Bmp),
        "image-tga" => |d| image(d, F::Tga),
        "ciborium" => cbor,
        "tar" => tar,
        "serde_json" => json_value,
        _ => return None,
    })
}

fn clean(text: &str) -> String {
    text.replace(['\t', '\n'], " ").chars().take(300).collect()
}

/// A fatal signal (a stack overflow ends in SIGSEGV and then abort()) must not raise a macOS
/// crash report. The handler writes the marker of drivers/crash.h and exits with 128 + N; it
/// runs on the alternate stack the Rust runtime sets up for the main thread.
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
