/* libarchive 3.8.7 (csubjects/tar/libarchive.tar.gz) tar reader with no filters: every entry
 * with its path, type, size, link target and data. ARCHIVE_WARN counts as success, as
 * bsdtar treats it; ARCHIVE_FAILED or ARCHIVE_FATAL rejects the input.
 *
 *   {"entries":[{"name":"<hex>","type":"file","size":n,"link":"<hex>","data":"<hex>"}]} */
#include <archive.h>
#include <archive_entry.h>
#include "tree.h"

static const char *type_name(struct archive_entry *entry) {
    if (archive_entry_hardlink(entry)) return "hardlink";
    switch (archive_entry_filetype(entry)) {
    case AE_IFREG: return "file";
    case AE_IFDIR: return "dir";
    case AE_IFLNK: return "symlink";
    case AE_IFCHR: return "char";
    case AE_IFBLK: return "block";
    case AE_IFIFO: return "fifo";
    }
    return "other";
}

static void decode_one(int index, unsigned char *data, size_t length) {
    struct archive *archive = archive_read_new();
    archive_read_support_format_tar(archive);
    archive_read_support_filter_none(archive);
    tree_reset();
    if (archive_read_open_memory(archive, data, length) != ARCHIVE_OK) {
        diff_reject(index, archive_error_string(archive));
        archive_read_free(archive);
        return;
    }
    tree_puts("{\"entries\":[");
    struct archive_entry *entry;
    int status, count = 0;
    while ((status = archive_read_next_header(archive, &entry)) == ARCHIVE_OK || status == ARCHIVE_WARN) {
        const char *name = archive_entry_pathname(entry);
        const char *link = archive_entry_hardlink(entry);
        if (!link) link = archive_entry_symlink(entry);
        tree_puts(count++ ? ",{\"name\":\"" : "{\"name\":\"");
        if (name) tree_hex(name, strlen(name));
        tree_printf("\",\"type\":\"%s\",\"size\":%lld,\"link\":\"", type_name(entry),
                    (long long)archive_entry_size(entry));
        if (link) tree_hex(link, strlen(link));
        tree_puts("\",\"data\":\"");
        const void *block;
        size_t size;
        la_int64_t offset;
        int read;
        while ((read = archive_read_data_block(archive, &block, &size, &offset)) == ARCHIVE_OK || read == ARCHIVE_WARN)
            tree_hex(block, size);
        if (read != ARCHIVE_EOF) {
            status = read;
            break;
        }
        tree_puts("\"}");
    }
    if (status != ARCHIVE_EOF) diff_reject(index, archive_error_string(archive));
    else {
        tree_puts("]}");
        tree_emit(index);
    }
    archive_read_free(archive);
}

DIFF_MAIN(decode_one)
