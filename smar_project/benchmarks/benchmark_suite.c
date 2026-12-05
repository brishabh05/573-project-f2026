/* Controlled locality workloads plus a 3-point numerical stencil.
 * Compile at -O2 -fno-unroll-loops -fno-tree-vectorize, no TRACE.
 * Original mixed benchmark is kept separately for exact baseline comparison.
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
static volatile unsigned char array[65536] __attribute__((aligned(4096)));
static volatile uint32_t x[8192] __attribute__((aligned(4096)));
static volatile uint32_t y[8192] __attribute__((aligned(4096)));
int main(int argc, char **argv)
{
    if (argc != 2) return 2;
    const char *mode = argv[1];
    uint64_t sum = 0;
    if (!strcmp(mode, "scan")) {
        for (unsigned i = 0; i < 1024; i++) sum += array[i*64];
    } else if (!strcmp(mode, "loop")) {
        for (unsigned e = 0; e < 80; e++)
            for (unsigned i = 0; i < 80; i++) sum += array[i*64];
    } else if (!strcmp(mode, "random")) {
        uint32_t state = 1;
        for (unsigned i = 0; i < 8192; i++) {
            state = state*1664525u+1013904223u;
            sum += array[((state>>16)&255)*64];
        }
    } else if (!strcmp(mode, "reverse")) {
        // One load instruction executes both directions.
        for (unsigned i = 0; i < 7680; i++) {
            unsigned j = i%190;
            unsigned block = j < 96 ? j : 190-j;
            sum += array[block*64];
        }
    } else if (!strcmp(mode, "stencil")) {
        // 1D diffusion-style stencil; read neighbors and write output.
        for (unsigned i = 0; i < 8192; i++) x[i] = i & 255;
        for (unsigned e = 0; e < 8; e++) {
            volatile uint32_t *in = e%2 ? y : x;
            volatile uint32_t *out = e%2 ? x : y;
            for (unsigned i = 1; i < 8191; i++)
                out[i] = (in[i-1] + 2*in[i] + in[i+1])/4;
        }
        for (unsigned i = 0; i < 8192; i++) sum += x[i];
    } else return 2;
    printf("checksum=%llu\n", (unsigned long long)sum);
    return 0;
}
