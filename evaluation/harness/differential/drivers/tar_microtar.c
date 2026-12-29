/* microtar (rxi/microtar) over an in-memory stream: mtar_read_header, mtar_read_data and
 * mtar_next until the null record. microtar reads the 100-byte name field only (no ustar
 * prefix) and returns the typeflag as stored. */
#include "microtar.h"
#include "tree.h"

struct source {
    const unsigned char *data;
    size_t length, offset;
};

static int stream_read(mtar_t *tar, void *out, unsigned size) {
    struct source *source = tar->stream;
    if (size > source->length - source->offset) return MTAR_EREADFAIL;
    memcpy(out, source->data + source->offset, size);
    source->offset += size;
    return MTAR_ESUCCESS;
}

static int stream_seek(mtar_t *tar, unsigned position) {
    struct source *source = tar->stream;
    if (position > source->length) return MTAR_ESEEKFAIL;
    source->offset = position;
    return MTAR_ESUCCESS;
}

static int stream_close(mtar_t *tar) {
    (void)tar;
    return MTAR_ESUCCESS;
}

/* microtar returns the typeflag as stored. NUL is the regular file of v7 archives (a
 * directory when the name ends in '/'), and '7' a contiguous file, read as regular, as the
 * Go and Python drivers' libraries do. */
static const char *type_name(unsigned type, const char *name) {
    size_t length = strnlen(name, 100);
    switch (type) {
    case 0: return length && name[length - 1] == '/' ? "dir" : "file";
    case '7':
    case MTAR_TREG: return "file";
    case MTAR_TLNK: return "hardlink";
    case MTAR_TSYM: return "symlink";
    case MTAR_TCHR: return "char";
    case MTAR_TBLK: return "block";
    case MTAR_TDIR: return "dir";
    case MTAR_TFIFO: return "fifo";
    }
    return "other";
}

static void decode_one(int index, unsigned char *data, size_t length) {
    struct source source = {data, length, 0};
    mtar_t tar;
    memset(&tar, 0, sizeof tar);
    tar.read = stream_read;
    tar.seek = stream_seek;
    tar.close = stream_close;
    tar.stream = &source;
    tree_reset();
    tree_puts("{\"entries\":[");
    mtar_header_t header;
    int error, count = 0;
    while ((error = mtar_read_header(&tar, &header)) == MTAR_ESUCCESS) {
        tree_puts(count++ ? ",{\"name\":\"" : "{\"name\":\"");
        tree_hex(header.name, strnlen(header.name, sizeof header.name));
        tree_printf("\",\"type\":\"%s\",\"size\":%u,\"link\":\"", type_name(header.type, header.name), header.size);
        tree_hex(header.linkname, strnlen(header.linkname, sizeof header.linkname));
        tree_puts("\",\"data\":\"");
        if (header.size) {
            unsigned char *content = malloc(header.size);
            error = mtar_read_data(&tar, content, header.size);
            if (error == MTAR_ESUCCESS) tree_hex(content, header.size);
            free(content);
            if (error != MTAR_ESUCCESS) break;
        }
        tree_puts("\"}");
        error = mtar_next(&tar);
        if (error != MTAR_ESUCCESS) break;
    }
    if (error != MTAR_ENULLRECORD) diff_reject(index, mtar_strerror(error));
    else {
        tree_puts("]}");
        tree_emit(index);
    }
}

DIFF_MAIN(decode_one)
