/* libsndfile 1.2.2, built here from its release without external codecs, opened on memory
 * through sf_open_virtual. Only WAV, WAVEX and RF64 files count as WAVE (libsndfile detects
 * many other formats). Integer and companded data are read with sf_readf_int, which returns
 * left-justified int32 (8-bit samples without their offset of 128); float data with
 * sf_readf_double. libsndfile reports a subtype, not the header's bits per sample: the bits
 * given here are the subtype's sample size. The frame count is the number of frames read. */
#include <sndfile.h>
#include "media.h"

struct memory {
    const unsigned char *data;
    sf_count_t length, position;
};

static sf_count_t file_length(void *user) { return ((struct memory *)user)->length; }

static sf_count_t file_seek(sf_count_t offset, int whence, void *user) {
    struct memory *memory = user;
    sf_count_t target = whence == SEEK_SET ? offset
                        : whence == SEEK_CUR ? memory->position + offset
                                             : memory->length + offset;
    if (target < 0 || target > memory->length) return -1;
    memory->position = target;
    return target;
}

static sf_count_t file_read(void *out, sf_count_t count, void *user) {
    struct memory *memory = user;
    sf_count_t left = memory->length - memory->position;
    if (count > left) count = left;
    if (count > 0) memcpy(out, memory->data + memory->position, (size_t)count);
    memory->position += count;
    return count;
}

static sf_count_t file_write(const void *in, sf_count_t count, void *user) {
    (void)in, (void)count, (void)user;
    return 0;
}

static sf_count_t file_tell(void *user) { return ((struct memory *)user)->position; }

static void describe(int subtype, const char **format, unsigned *bits) {
    switch (subtype) {
    case SF_FORMAT_PCM_S8: case SF_FORMAT_PCM_U8: *format = "pcm"; *bits = 8; return;
    case SF_FORMAT_PCM_16: *format = "pcm"; *bits = 16; return;
    case SF_FORMAT_PCM_24: *format = "pcm"; *bits = 24; return;
    case SF_FORMAT_PCM_32: *format = "pcm"; *bits = 32; return;
    case SF_FORMAT_FLOAT: *format = "float"; *bits = 32; return;
    case SF_FORMAT_DOUBLE: *format = "float"; *bits = 64; return;
    case SF_FORMAT_ULAW: *format = "mulaw"; *bits = 8; return;
    case SF_FORMAT_ALAW: *format = "alaw"; *bits = 8; return;
    case SF_FORMAT_IMA_ADPCM: *format = "ima-adpcm"; *bits = 4; return;
    case SF_FORMAT_MS_ADPCM: *format = "ms-adpcm"; *bits = 4; return;
    case SF_FORMAT_GSM610: *format = "gsm610"; *bits = 0; return;
    default: *format = "other"; *bits = 0; return;
    }
}

static void decode_one(int index, unsigned char *data, size_t length) {
    struct memory memory = {data, (sf_count_t)length, 0};
    SF_VIRTUAL_IO io = {file_length, file_seek, file_read, file_write, file_tell};
    SF_INFO info;
    memset(&info, 0, sizeof info);
    SNDFILE *file = sf_open_virtual(&io, SFM_READ, &info, &memory);
    if (!file) {
        diff_reject(index, sf_strerror(NULL));
        return;
    }
    int major = info.format & SF_FORMAT_TYPEMASK;
    if (major != SF_FORMAT_WAV && major != SF_FORMAT_WAVEX && major != SF_FORMAT_RF64) {
        diff_reject(index, "not a WAVE file");
        sf_close(file);
        return;
    }
    if (info.channels <= 0 || info.frames < 0 ||
        info.frames > ((sf_count_t)1 << 26) / info.channels) {
        diff_reject(index, "too many samples");
        sf_close(file);
        return;
    }
    const char *format;
    unsigned bits;
    describe(info.format & SF_FORMAT_SUBMASK, &format, &bits);
    size_t samples = (size_t)info.frames * (size_t)info.channels;
    if (!strcmp(format, "float")) {
        double *values = malloc(samples * sizeof(double) + 1);
        sf_count_t got = sf_readf_double(file, values, info.frames);
        media_wave_f64(index, (unsigned)info.channels, (unsigned long)info.samplerate, bits,
                       format, (unsigned long long)got, values);
        free(values);
    } else {
        int32_t *values = malloc(samples * sizeof(int32_t) + 1);
        sf_count_t got = sf_readf_int(file, values, info.frames);
        media_wave_s32(index, (unsigned)info.channels, (unsigned long)info.samplerate, bits,
                       format, (unsigned long long)got, values);
        free(values);
    }
    sf_close(file);
}

DIFF_MAIN(decode_one)
