/* Instrumented dr_wav (v0.14.5) WAVE decoder harness. Returns nonzero if any input fails.
 *
 * Each file named on argv is read into memory and opened with drwav_init_memory (the RIFF chunk
 * walk, fmt parsing incl. WAVE_FORMAT_EXTENSIBLE, data-chunk location). Every PCM frame is then
 * decoded three times, through the s16, f32 and s32 conversion APIs (seeking back to frame 0 in
 * between): that is where the sample-width islands map to different converter code
 * (u8 / s16 / s24 / s32 paths). An input FAILS if it does not open, declares no channels or no
 * frames, or any of the three reads returns fewer frames than totalPCMFrameCount.
 *
 * Build (see scripts/build_parsers.sh):
 *   clang -fprofile-instr-generate -fcoverage-mapping -O0 -g harness.c -lm -o wave_harness
 */
#define DR_WAV_IMPLEMENTATION
#define DR_WAV_NO_STDIO
#include "dr_wav.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static int decode_all(const unsigned char *data, size_t size) {
    drwav wav;
    if (!drwav_init_memory(&wav, data, size, NULL)) return 0;
    int ok = 0;
    drwav_uint64 frames = wav.totalPCMFrameCount;
    if (wav.channels > 0 && frames > 0 && frames <= (drwav_uint64)(SIZE_MAX / 8 / wav.channels)) {
        size_t samples = (size_t)frames * wav.channels;
        drwav_int16 *s16 = malloc(samples * sizeof *s16);
        float *f32 = malloc(samples * sizeof *f32);
        drwav_int32 *s32 = malloc(samples * sizeof *s32);
        ok = s16 && f32 && s32
            && drwav_read_pcm_frames_s16(&wav, frames, s16) == frames
            && drwav_seek_to_pcm_frame(&wav, 0)
            && drwav_read_pcm_frames_f32(&wav, frames, f32) == frames
            && drwav_seek_to_pcm_frame(&wav, 0)
            && drwav_read_pcm_frames_s32(&wav, frames, s32) == frames;
        free(s16);
        free(f32);
        free(s32);
    }
    drwav_uninit(&wav);
    return ok;
}

int main(int argc, char **argv) {
    int failures = 0;
    for (int i = 1; i < argc; i++) {
        FILE *f = fopen(argv[i], "rb");
        if (!f) { failures++; continue; }
        if (fseek(f, 0, SEEK_END)) { fclose(f); failures++; continue; }
        long n = ftell(f);
        if (n <= 0 || fseek(f, 0, SEEK_SET)) { fclose(f); failures++; continue; }
        unsigned char *b = malloc((size_t)n);
        if (!b) { fclose(f); failures++; continue; }
        size_t g = fread(b, 1, (size_t)n, f);
        fclose(f);
        if (g != (size_t)n || !decode_all(b, g)) failures++;
        free(b);
    }
    return failures ? 1 : 0;
}
