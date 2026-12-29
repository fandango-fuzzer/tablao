//! Rust implementations of WAVE for the differential harness, behind the driver line protocol
//! (harness/differential/core.py):
//!
//!     rsmedia <implementation> <file>...
//!
//! prints `<index> TAB ok TAB <json>` or `<index> TAB reject TAB <message>` per file, and
//! `crash` when the decoder panicked (caught per input with catch_unwind). The value shape is
//! that of drivers/media.h.
use serde_json::{json, Value};
use std::io::{Cursor, Write};

type Decoded = Result<Value, String>;

fn s32_hex(samples: &[i32]) -> String {
    let mut bytes = Vec::with_capacity(samples.len() * 4);
    for sample in samples {
        bytes.extend_from_slice(&sample.to_le_bytes());
    }
    hex::encode(bytes)
}

fn f64_hex(samples: &[f64]) -> String {
    let mut bytes = Vec::with_capacity(samples.len() * 8);
    for sample in samples {
        bytes.extend_from_slice(&sample.to_le_bytes());
    }
    hex::encode(bytes)
}

/// hound 3.5.1. Integer samples come at the header's bits per sample (for
/// WAVE_FORMAT_EXTENSIBLE, the valid bits) and are left-justified in int32 here; hound returns
/// 8-bit samples signed already. Float samples are widened to double. The bits reported are
/// hound's bits per sample.
fn hound_wav(data: &[u8]) -> Decoded {
    let mut reader = hound::WavReader::new(Cursor::new(data)).map_err(|e| e.to_string())?;
    let spec = reader.spec();
    let channels = u64::from(spec.channels);
    if u64::from(reader.len()) > (1 << 26) {
        return Err("too many samples".into());
    }
    let bits = u32::from(spec.bits_per_sample);
    let mut value = json!({"channels": spec.channels, "rate": spec.sample_rate, "bits": bits});
    let count = match spec.sample_format {
        hound::SampleFormat::Int => {
            if bits == 0 || bits > 32 {
                return Err("integer samples wider than 32 bits".into());
            }
            let samples: Vec<i32> = reader
                .samples::<i32>()
                .map(|s| s.map(|v| ((v as i64) << (32 - bits)) as i32))
                .collect::<Result<_, _>>()
                .map_err(|e| e.to_string())?;
            value["format"] = json!("pcm");
            value["s32"] = json!(s32_hex(&samples));
            samples.len() as u64
        }
        hound::SampleFormat::Float => {
            let samples: Vec<f64> = reader
                .samples::<f32>()
                .map(|s| s.map(f64::from))
                .collect::<Result<_, _>>()
                .map_err(|e| e.to_string())?;
            value["format"] = json!("float");
            value["f64"] = json!(f64_hex(&samples));
            samples.len() as u64
        }
    };
    if count % channels != 0 {
        return Err("sample count is not a whole number of frames".into());
    }
    value["frames"] = json!(count / channels);
    Ok(value)
}

/// Symphonia 0.6.1 with only its WAVE reader (symphonia-format-riff) and the PCM and ADPCM
/// decoders enabled, so the probe can find nothing but WAVE. Integer samples are copied out
/// through symphonia's own conversion to i32 (left-justified, 8-bit offset removed), float
/// samples to f64. The bits reported are the codec's bits per coded sample.
fn symphonia_wav(data: &[u8]) -> Decoded {
    use symphonia::core::audio::GenericAudioBufferRef as B;
    use symphonia::core::codecs::audio::well_known::*;
    use symphonia::core::codecs::audio::AudioDecoderOptions;
    use symphonia::core::errors::Error;
    use symphonia::core::formats::probe::Hint;
    use symphonia::core::formats::{FormatOptions, TrackType};
    use symphonia::core::io::MediaSourceStream;
    use symphonia::core::meta::MetadataOptions;

    let source = MediaSourceStream::new(Box::new(Cursor::new(data.to_vec())), Default::default());
    let mut format = symphonia::default::get_probe()
        .probe(&Hint::new(), source, FormatOptions::default(), MetadataOptions::default())
        .map_err(|e| e.to_string())?;
    let track = format.default_track(TrackType::Audio).ok_or("no audio track")?;
    let track_id = track.id;
    let params = track
        .codec_params
        .as_ref()
        .and_then(|p| p.audio())
        .ok_or("no audio codec parameters")?
        .clone();
    let mut decoder = symphonia::default::get_codecs()
        .make_audio_decoder(&params, &AudioDecoderOptions::default())
        .map_err(|e| e.to_string())?;
    let codec = params.codec;
    let name = match codec {
        CODEC_ID_PCM_F32LE | CODEC_ID_PCM_F32BE | CODEC_ID_PCM_F64LE | CODEC_ID_PCM_F64BE => {
            "float"
        }
        CODEC_ID_PCM_ALAW => "alaw",
        CODEC_ID_PCM_MULAW => "mulaw",
        CODEC_ID_ADPCM_IMA_WAV => "ima-adpcm",
        CODEC_ID_ADPCM_MS => "ms-adpcm",
        _ => "pcm",
    };
    let channels = params.channels.as_ref().map(|c| c.count()).ok_or("no channel count")?;
    let rate = params.sample_rate.ok_or("no sample rate")?;
    let bits = params.bits_per_coded_sample.or(params.bits_per_sample).filter(|&b| b > 0);
    let mut ints: Vec<i32> = Vec::new();
    let mut floats: Vec<f64> = Vec::new();
    loop {
        let packet = match format.next_packet() {
            Ok(Some(packet)) => packet,
            Ok(None) => break,
            Err(Error::IoError(e)) if e.kind() == std::io::ErrorKind::UnexpectedEof => break,
            Err(e) => return Err(e.to_string()),
        };
        if packet.track_id != track_id {
            continue;
        }
        let buffer = decoder.decode(&packet).map_err(|e| e.to_string())?;
        let start = if name == "float" { floats.len() } else { ints.len() };
        let added = buffer.samples_interleaved();
        if start + added > (1 << 26) {
            return Err("too many samples".into());
        }
        match (&buffer, name) {
            (B::F32(_) | B::F64(_), _) | (_, "float") => {
                floats.resize(start + added, 0.0);
                buffer.copy_to_slice_interleaved(&mut floats[start..]);
            }
            _ => {
                ints.resize(start + added, 0);
                buffer.copy_to_slice_interleaved(&mut ints[start..]);
            }
        }
    }
    let mut value = json!({"channels": channels, "rate": rate, "bits": bits, "format": name});
    let count = if floats.is_empty() {
        value["s32"] = json!(s32_hex(&ints));
        ints.len()
    } else {
        if !ints.is_empty() {
            return Err("mixed sample types".into());
        }
        value["f64"] = json!(f64_hex(&floats));
        floats.len()
    };
    if channels == 0 || count % channels != 0 {
        return Err("sample count is not a whole number of frames".into());
    }
    value["frames"] = json!(count / channels);
    Ok(value)
}

fn decoder(name: &str) -> Option<fn(&[u8]) -> Decoded> {
    Some(match name {
        "hound" => hound_wav,
        "symphonia" => symphonia_wav,
        _ => return None,
    })
}

fn clean(text: &str) -> String {
    text.replace(['\t', '\n'], " ").chars().take(300).collect()
}

/// A fatal signal must not raise a macOS crash report: the handler writes the marker of
/// drivers/crash.h and exits with 128 + N (as drivers/rust does).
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
