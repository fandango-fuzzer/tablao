/* dr_wav 0.14.5 (csubjects/wave/dr_wav.h). drwav_init_memory parses the RIFF chunks; integer
 * PCM of up to 32 bits, A-law, mu-law and ADPCM are read through dr_wav's own conversion to
 * left-justified int32 (drwav_read_pcm_frames_s32: 8-bit samples lose their offset of 128,
 * 24-bit samples are unpacked). Where that conversion would round, the samples are read in
 * dr_wav's native-endian raw form (drwav_read_pcm_frames) instead: IEEE float data, widened to
 * double, and integer PCM wider than 32 bits, sign-extended to int64. Format tags dr_wav
 * cannot decode (dr_wav opens such files but delivers no samples) are rejected. RIFF, RIFX
 * and RF64 files are WAVE; dr_wav's W64 and AIFF readers are not used. The frame count is the
 * number of frames dr_wav delivered. */
#define DR_WAV_IMPLEMENTATION
#define DR_WAV_NO_STDIO
#include "dr_wav.h"
#include "media.h"

static const char *format_name(drwav_uint16 tag) {
    switch (tag) {
    case DR_WAVE_FORMAT_PCM: return "pcm";
    case DR_WAVE_FORMAT_IEEE_FLOAT: return "float";
    case DR_WAVE_FORMAT_ALAW: return "alaw";
    case DR_WAVE_FORMAT_MULAW: return "mulaw";
    case DR_WAVE_FORMAT_ADPCM: return "ms-adpcm";
    case DR_WAVE_FORMAT_DVI_ADPCM: return "ima-adpcm";
    default: return "other";
    }
}

static void decode_one(int index, unsigned char *data, size_t length) {
    drwav wav;
    if (!drwav_init_memory(&wav, data, length, NULL)) {
        diff_reject(index, "drwav_init_memory failed");
        return;
    }
    if (wav.container != drwav_container_riff && wav.container != drwav_container_rifx &&
        wav.container != drwav_container_rf64) {
        diff_reject(index, "not a WAVE file (W64 or AIFF)");
        drwav_uninit(&wav);
        return;
    }
    drwav_uint64 frames = wav.totalPCMFrameCount;
    if (wav.channels == 0 || frames > ((drwav_uint64)1 << 26) / wav.channels) {
        diff_reject(index, wav.channels ? "too many samples" : "no channels");
        drwav_uninit(&wav);
        return;
    }
    size_t samples = (size_t)frames * wav.channels;
    const char *format = format_name(wav.translatedFormatTag);
    if (!strcmp(format, "other")) {
        char message[80];
        snprintf(message, sizeof message, "dr_wav cannot decode format tag %#x",
                 wav.translatedFormatTag);
        diff_reject(index, message);
        drwav_uninit(&wav);
        return;
    }
    if (wav.translatedFormatTag == DR_WAVE_FORMAT_PCM && wav.bitsPerSample > 32) {
        unsigned bytes = (wav.bitsPerSample + 7) / 8;
        if (bytes > 8 || drwav_get_bytes_per_pcm_frame(&wav) != bytes * wav.channels) {
            diff_reject(index, "integer samples wider than 64 bits");
            drwav_uninit(&wav);
            return;
        }
        unsigned char *raw = malloc(samples * bytes + 1);
        int64_t *values = malloc(samples * sizeof(int64_t) + 1);
        drwav_uint64 got = drwav_read_pcm_frames(&wav, frames, raw);
        for (size_t i = 0; i < (size_t)got * wav.channels; i++) {
            uint64_t v = 0;
            for (unsigned b = 0; b < bytes; b++) v |= (uint64_t)raw[i * bytes + b] << (8 * b);
            values[i] = (int64_t)(v << (64 - 8 * bytes));
        }
        media_wave_s64(index, wav.channels, wav.sampleRate, wav.bitsPerSample, format, got,
                       values);
        free(values);
        free(raw);
        drwav_uninit(&wav);
        return;
    }
    if (wav.translatedFormatTag == DR_WAVE_FORMAT_IEEE_FLOAT) {
        unsigned bytes = wav.bitsPerSample / 8;
        if (bytes != 4 && bytes != 8) {
            diff_reject(index, "float samples of neither 32 nor 64 bits");
            drwav_uninit(&wav);
            return;
        }
        unsigned char *raw = malloc(samples * bytes + 1);
        double *values = malloc(samples * sizeof(double) + 1);
        drwav_uint64 got = drwav_read_pcm_frames(&wav, frames, raw);
        for (size_t i = 0; i < (size_t)got * wav.channels; i++) {
            const unsigned char *p = raw + i * bytes;
            if (bytes == 4) {
                uint32_t bits = (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 |
                                (uint32_t)p[3] << 24;
                float f;
                memcpy(&f, &bits, 4);
                values[i] = f;
            } else {
                uint64_t bits = 0;
                for (int b = 7; b >= 0; b--) bits = bits << 8 | p[b];
                memcpy(&values[i], &bits, 8);
            }
        }
        media_wave_f64(index, wav.channels, wav.sampleRate, wav.bitsPerSample, format, got,
                       values);
        free(values);
        free(raw);
    } else {
        drwav_int32 *values = malloc(samples * sizeof(drwav_int32) + 1);
        drwav_uint64 got = drwav_read_pcm_frames_s32(&wav, frames, values);
        media_wave_s32(index, wav.channels, wav.sampleRate, wav.bitsPerSample, format, got,
                       values);
        free(values);
    }
    drwav_uninit(&wav);
}

DIFF_MAIN(decode_one)
