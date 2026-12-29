/* Coverage harness for libarchive's tar (ustar/pax/GNU) reader.
 *
 * Reads each tar archive named on argv and iterates EVERY entry so the per-typeflag header code
 * runs (regular '0', dir '5', symlink '2', hardlink '1', char/block dev '3'/'4', fifo '6', pax
 * 'x'/'g', GNU long name/link 'L'/'K', ...) — that is where the tar typeflag ISLANDS map to disjoint
 * decoder code. Only the tar format and the raw (uncompressed) filter are enabled, so a bad checksum
 * / non-ustar input is genuinely REJECTED (this is what makes the header-CHECKSUM construction
 * load-bearing). Malformed input yields a non-OK status; we continue. Build (after configuring
 * libarchive instrumented, all external codecs disabled):
 *
 *   clang -fprofile-instr-generate -fcoverage-mapping -O0 -g harness.c \
 *         -I libarchive-3.8.7/libarchive libarchive-3.8.7/.libs/libarchive.a -o tar_harness
 */
#include <stdio.h>
#include <stdlib.h>
#include <archive.h>
#include <archive_entry.h>

static void read_one(const void *buf, size_t len) {
    struct archive *a = archive_read_new();
    if (!a) return;
    archive_read_support_format_tar(a);        /* tar only — bad checksum/non-tar is rejected */
    archive_read_support_filter_none(a);       /* no codecs -> no zlib/lzma/openssl symbols */

    if (archive_read_open_memory(a, buf, len) != ARCHIVE_OK) {
        archive_read_free(a);
        return;
    }
    struct archive_entry *entry;
    while (archive_read_next_header(a, &entry) == ARCHIVE_OK) {
        (void)archive_entry_pathname(entry);
        (void)archive_entry_size(entry);
        (void)archive_entry_filetype(entry);   /* AE_IFREG/IFDIR/IFLNK/IFCHR/... per typeflag */
        (void)archive_entry_mode(entry);
        (void)archive_entry_uid(entry);
        (void)archive_entry_gid(entry);
        if (archive_entry_hardlink(entry)) (void)archive_entry_hardlink(entry);
        if (archive_entry_symlink(entry))  (void)archive_entry_symlink(entry);
        const void *block;
        size_t bsize;
        la_int64_t offset;
        while (archive_read_data_block(a, &block, &bsize, &offset) == ARCHIVE_OK)
            ;                                  /* drain data: size/padding/sparse paths run */
    }
    archive_read_free(a);
}

int main(int argc, char **argv) {
    for (int i = 1; i < argc; i++) {
        FILE *f = fopen(argv[i], "rb");
        if (!f) continue;
        fseek(f, 0, SEEK_END);
        long n = ftell(f);
        fseek(f, 0, SEEK_SET);
        if (n > 0) {
            unsigned char *buf = malloc((size_t)n);
            if (buf) {
                size_t got = fread(buf, 1, (size_t)n, f);
                read_one(buf, got);
                free(buf);
            }
        }
        fclose(f);
    }
    return 0;
}
