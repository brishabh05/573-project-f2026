/* Real memory references for a small mixed random-hot + streaming benchmark.
 * Compile with -DTRACE for CSV replay. Compile without TRACE for gem5 baseline.
 * Both versions execute the same explicitly instrumented volatile loads.
 */
#include <stdio.h>
#include <stdint.h>
#include <inttypes.h>
#include <stdlib.h>
static volatile unsigned char hot[32*64] __attribute__((aligned(4096)));
static volatile unsigned char scan[100*96*64] __attribute__((aligned(4096)));
#ifdef TRACE
static FILE *trace;
#endif
static unsigned char read_byte(const char *site, volatile unsigned char *addr) {
#ifdef TRACE
    fprintf(trace,"%s,0x%" PRIxPTR "\n", site,(uintptr_t)addr);
#else
    (void)site;
#endif
    return *addr;
}
int main(int argc,char **argv) {
#ifdef TRACE
    if(argc!=2 || !(trace=fopen(argv[1],"w"))) { perror("trace output"); return 1; }
    fputs("stream,address\n",trace);
#else
    (void)argc; (void)argv;
#endif
    uint32_t rng=1; unsigned long long total=0;
    for(unsigned epoch=0;epoch<100;epoch++){
        unsigned order[32];
        for(unsigned i=0;i<32;i++)order[i]=i;
        for(unsigned i=31;i>0;i--){
            rng=rng*1664525u+1013904223u;
            unsigned j=(rng>>8)%(i+1), tmp=order[i];order[i]=order[j];order[j]=tmp;
        }
        for(unsigned i=0;i<32;i++)total+=read_byte("hot",&hot[order[i]*64]);
        for(unsigned i=0;i<96;i++)total+=read_byte("scan",&scan[(epoch*96+i)*64]);
    }
#ifdef TRACE
    if(fclose(trace)!=0)return 1;
#endif
    printf("checksum=%llu\n",total);
    return 0;
}
