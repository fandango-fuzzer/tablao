/* Coverage harness for stb_image (real C image loader), driven on BMP inputs.
 *
 * Reads each file on argv and runs stbi_load_from_memory, which auto-detects BMP and calls
 * stbi__bmp_load. The bit-count "island" (1/4/8 palette-indexed vs 24/32 direct) drives disjoint
 * decode code there. Malformed input returns NULL; we continue. Build instrumented:
 *
 *   clang -fprofile-instr-generate -fcoverage-mapping -O0 -g harness.c -o bmp_harness
 */
#define STB_IMAGE_IMPLEMENTATION
#define STBI_NO_STDIO
#include "stb_image.h"
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
    for (int i = 1; i < argc; i++) {
        FILE *f = fopen(argv[i], "rb");
        if (!f) continue;
        fseek(f, 0, SEEK_END);
        long n = ftell(f);
        fseek(f, 0, SEEK_SET);
        if (n > 0) {
            unsigned char *b = malloc((size_t)n);
            if (b) {
                size_t g = fread(b, 1, (size_t)n, f);
                int x, y, c;
                unsigned char *img = stbi_load_from_memory(b, (int)g, &x, &y, &c, 0);
                if (img) stbi_image_free(img);
                free(b);
            }
        }
        fclose(f);
    }
    return 0;
}
